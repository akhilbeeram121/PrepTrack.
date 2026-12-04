"""Smart scheduler.

Rules it guarantees:

* A day's scheduled study time never exceeds its budget. The budget is your daily
  limit (default and maximum 180 minutes) unless you explicitly change *today's*
  budget, which is stored as a ``DayCapacity`` row.
* Tasks left unfinished on a past day are marked missed and moved forward
  automatically, most important work first.
* Tasks never move earlier than their planned day on their own; you can pull
  future work into today ("study more today"), and those pulled tasks are pinned.
* The final deadline is fixed. If everything cannot fit before it, the least
  important (then latest) tasks are flagged as "doesn't fit before deadline"
  instead of silently pushing the deadline.
"""

from __future__ import annotations

import bisect
import threading
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from django.db import transaction
from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce

from ..models import (
    MAX_EXTENDED_DAY_MINUTES,
    DayCapacity,
    DaySnapshot,
    PlanSettings,
    Task,
    TaskEvent,
)
from .clock import daterange
from .clock import now as clock_now

# The lock keeps a process from running two reschedules at once; sync() also locks the
# plan row so separate processes (and SQLite's serialized writes) stay consistent.
_LOCK = threading.RLock()
MIN_USEFUL_SLOT = 5

# Task history (TaskEvent) records what the learner did and what the scheduler did to each
# task. The scheduler writes one row per miss (with the day the task landed on), one per
# return of a pulled task, and one per overflow/restore; a task that merely shifts because
# another task moved only has its reschedule_count bumped. Automatic rows are kept for
# EVENT_RETENTION_DAYS (the daily close prunes older ones); the learner's own actions stay.
USER_MOVE_NOTE = "Moved by you"
AUTOMATIC_TYPES = (TaskEvent.Type.MISSED, TaskEvent.Type.RETURNED, TaskEvent.Type.OVERFLOW, TaskEvent.Type.RESTORED)
EVENT_RETENTION_DAYS = 90


def automatic_events(queryset):
    """History rows written by the scheduler, not by the learner (including legacy knock-on
    RESCHEDULED rows from before the scheduler stopped logging them)."""
    return queryset.filter(Q(type__in=AUTOMATIC_TYPES) | (Q(type=TaskEvent.Type.RESCHEDULED) & ~Q(note=USER_MOVE_NOTE)))


def expired_events(queryset, today: date):
    """Automatic history rows past the retention window."""
    return automatic_events(queryset).filter(occurred_on__lt=today - timedelta(days=EVENT_RETENTION_DAYS))


class SchedulerError(Exception):
    status_code = 400

    def __init__(self, message: str, **extra):
        super().__init__(message)
        self.message = message
        self.extra = extra


class NeedsMoreTime(SchedulerError):
    status_code = 409


@dataclass
class ReplanResult:
    moved: int = 0
    overflow: int = 0
    restored: int = 0
    # Where each task whose day changed ended up (None = doesn't fit before the deadline).
    moved_to: dict[int, date | None] = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {"moved": self.moved, "overflow": self.overflow, "restored": self.restored}


@dataclass
class SyncResult:
    ran: bool
    missed: int = 0
    returned: int = 0
    snapshots: int = 0
    replan: ReplanResult | None = None

    def as_dict(self) -> dict:
        return {
            "ran": self.ran,
            "missed": self.missed,
            "returned": self.returned,
            "snapshots": self.snapshots,
            "replan": self.replan.as_dict() if self.replan else None,
        }


def get_settings() -> PlanSettings:
    settings = PlanSettings.load()
    if settings is None:
        raise SchedulerError("No study plan exists yet.")
    return settings


# --------------------------------------------------------------------------- capacity


def overrides_between(start: date, end: date) -> dict[date, int]:
    return dict(DayCapacity.objects.filter(date__range=(start, end)).values_list("date", "minutes"))


def capacity_for(settings: PlanSettings, day: date) -> int:
    override = DayCapacity.objects.filter(date=day).values_list("minutes", flat=True).first()
    return override if override is not None else settings.daily_limit_minutes


def used_minutes(day: date) -> int:
    """Planned minutes of tasks already completed on ``day`` (counts against its budget)."""
    total = Task.objects.filter(status=Task.Status.COMPLETED, completed_on=day).aggregate(
        total=Sum("estimated_minutes")
    )["total"]
    return total or 0


def scheduled_minutes(day: date, exclude_id: int | None = None) -> int:
    qs = Task.objects.filter(status=Task.Status.PENDING, scheduled_date=day)
    if exclude_id is not None:
        qs = qs.exclude(id=exclude_id)
    return qs.aggregate(total=Sum("estimated_minutes"))["total"] or 0


def free_minutes(settings: PlanSettings, day: date, today: date, exclude_id: int | None = None) -> int:
    used = used_minutes(day) if day == today else 0
    return capacity_for(settings, day) - used - scheduled_minutes(day, exclude_id)


def _set_capacity(settings: PlanSettings, day: date, minutes: int, note: str = "") -> int:
    minutes = max(0, min(int(minutes), MAX_EXTENDED_DAY_MINUTES))
    if minutes == settings.daily_limit_minutes:
        DayCapacity.objects.filter(date=day).delete()
    else:
        DayCapacity.objects.update_or_create(date=day, defaults={"minutes": minutes, "note": note[:120]})
    return minutes


# --------------------------------------------------------------------------- replanning


def _release(task: Task, today: date) -> date:
    """Earliest day the scheduler may place ``task`` on its own."""
    base = task.planned_date
    if task.scheduled_date is not None and task.scheduled_date < base:
        base = task.scheduled_date
    if task.not_before is not None and task.not_before > base:
        base = task.not_before
    return max(base, today)


def replan(today: date, settings: PlanSettings | None = None, *, note: str = "") -> ReplanResult:
    """Re-place every pending task from ``today`` up to the deadline."""
    settings = settings or get_settings()
    result = ReplanResult()
    pending = list(Task.objects.filter(status=Task.Status.PENDING).order_by("sequence", "id"))
    if not pending:
        return result

    by_id = {t.id: t for t in pending}
    days = list(daterange(today, settings.deadline)) if today <= settings.deadline else []
    overrides = overrides_between(today, settings.deadline) if days else {}
    remaining = {d: overrides.get(d, settings.daily_limit_minutes) for d in days}
    if days:
        remaining[today] = max(0, remaining[today] - used_minutes(today))

    placement: dict[int, date] = {}
    unpin: set[int] = set()

    # 1. Pinned tasks (pulled forward by you) keep their day while it has room.
    flexible: list[Task] = []
    for task in pending:
        day = task.scheduled_date
        if task.pinned and day in remaining and task.estimated_minutes <= remaining[day]:
            placement[task.id] = day
            remaining[day] -= task.estimated_minutes
            continue
        if task.pinned:
            unpin.add(task.id)
        flexible.append(task)

    # 2. Deadline guard: if all remaining work cannot fit, leave out the least
    #    important (and latest) tasks instead of pushing past the deadline.
    free_total = sum(remaining.values())
    need = sum(t.estimated_minutes for t in flexible)
    dropped: set[int] = set()
    if need > free_total:
        for task in sorted(flexible, key=lambda t: (-t.priority, -t.sequence, -t.id)):
            if need <= free_total:
                break
            dropped.add(task.id)
            need -= task.estimated_minutes
    selected = [t for t in flexible if t.id not in dropped]

    # 3. Day-by-day: among released tasks, most important first, plan order as tie-break.
    releases = {t.id: _release(t, today) for t in selected}
    queue = sorted(selected, key=lambda t: (releases[t.id], t.priority, t.sequence, t.id))
    pool: list[tuple[int, int, int]] = []
    index = 0
    for day in days:
        while index < len(queue) and releases[queue[index].id] <= day:
            task = queue[index]
            bisect.insort(pool, (task.priority, task.sequence, task.id))
            index += 1
        free = remaining[day]
        if free < MIN_USEFUL_SLOT or not pool:
            continue
        kept: list[tuple[int, int, int]] = []
        for entry in pool:
            task = by_id[entry[2]]
            if task.estimated_minutes <= free:
                placement[task.id] = day
                free -= task.estimated_minutes
            else:
                kept.append(entry)
        pool = kept
        remaining[day] = free
    leftovers = [by_id[e[2]] for e in pool] + queue[index:]

    # 4. Tasks released too late to fit: use the latest free gaps before the deadline.
    for task in sorted(leftovers, key=lambda t: (t.priority, t.sequence, t.id)):
        for day in reversed(days):
            if remaining[day] >= task.estimated_minutes:
                placement[task.id] = day
                remaining[day] -= task.estimated_minutes
                break
        else:
            dropped.add(task.id)

    # 5. Persist only what changed and record why. Overflow and restores get a history row;
    #    a task that shifts between two days only has its reschedule_count bumped (the miss or
    #    the learner's own change that caused the shift has its own row).
    stamp = clock_now()
    changed: list[Task] = []
    events: list[TaskEvent] = []
    for task in pending:
        new_day = placement.get(task.id)
        old_day = task.scheduled_date
        new_pin = task.pinned and task.id not in unpin
        if new_day == old_day and new_pin == task.pinned:
            continue
        if new_day != old_day:
            result.moved_to[task.id] = new_day
            if new_day is None:
                events.append(TaskEvent(task=task, type=TaskEvent.Type.OVERFLOW, from_date=old_day, occurred_on=today, note=note))
                result.overflow += 1
            elif old_day is None:
                events.append(TaskEvent(task=task, type=TaskEvent.Type.RESTORED, to_date=new_day, occurred_on=today, note=note))
                result.restored += 1
            else:
                task.reschedule_count += 1
                result.moved += 1
        task.scheduled_date = new_day
        task.pinned = new_pin
        task.updated_at = stamp
        changed.append(task)
    if changed:
        Task.objects.bulk_update(changed, ["scheduled_date", "pinned", "reschedule_count", "updated_at"], batch_size=200)
    if events:
        TaskEvent.objects.bulk_create(events, batch_size=200)
    return result


# --------------------------------------------------------------------------- daily sync


def _snapshot_closed_days(settings: PlanSettings, today: date) -> int:
    # The day of the previous sync was still "today" back then, so it closes now too.
    first = max(settings.last_synced_on or settings.start_date, settings.start_date)
    last = min(today - timedelta(days=1), settings.deadline)
    if first > last:
        return 0
    overrides = overrides_between(first, last)
    planned: dict[date, list[int]] = {}
    rows = (
        Task.objects.filter(scheduled_date__range=(first, last))
        .exclude(status=Task.Status.SKIPPED)
        .values("scheduled_date", "status")
        .annotate(minutes=Sum("estimated_minutes"), count=Count("id"))
    )
    for row in rows:
        bucket = planned.setdefault(row["scheduled_date"], [0, 0, 0, 0])
        bucket[0] += row["minutes"] or 0
        bucket[1] += row["count"]
        if row["status"] == Task.Status.PENDING:
            bucket[2] += row["minutes"] or 0
            bucket[3] += row["count"]
    done = {
        row["completed_on"]: (row["minutes"] or 0, row["count"])
        for row in Task.objects.filter(status=Task.Status.COMPLETED, completed_on__range=(first, last))
        .values("completed_on")
        .annotate(minutes=Sum(Coalesce("actual_minutes", "estimated_minutes")), count=Count("id"))
    }
    created = 0
    for day in daterange(first, last):
        p_min, p_cnt, m_min, m_cnt = planned.get(day, [0, 0, 0, 0])
        c_min, c_cnt = done.get(day, (0, 0))
        DaySnapshot.objects.update_or_create(
            date=day,
            defaults={
                "capacity_minutes": overrides.get(day, settings.daily_limit_minutes),
                "planned_minutes": p_min,
                "planned_count": p_cnt,
                "completed_minutes": c_min,
                "completed_count": c_cnt,
                "missed_minutes": m_min,
                "missed_count": m_cnt,
            },
        )
        created += 1
    return created


def sync(today: date, *, force: bool = False, settings: PlanSettings | None = None) -> SyncResult:
    """Close finished days, reschedule missed work and refresh the plan (idempotent per day).

    Pass the plan row the request already loaded: when it shows today's close has run, this
    returns at once without a transaction or row lock, which is every request but the first
    of the day. The lock below still re-checks the row, so two servers never close twice.
    """
    if settings is not None and not force and settings.last_synced_on == today:
        return SyncResult(ran=False)
    with _LOCK, transaction.atomic():
        pk = settings.pk if settings is not None else get_settings().pk
        # Several app servers may serve one learner: the row lock makes the daily close run once.
        settings = PlanSettings.unscoped.select_for_update().get(pk=pk)
        if not force and settings.last_synced_on == today:
            return SyncResult(ran=False)
        result = SyncResult(ran=True)
        if settings.last_synced_on is None or settings.last_synced_on < today:
            result.snapshots = _snapshot_closed_days(settings, today)

        overdue = list(Task.objects.filter(status=Task.Status.PENDING, scheduled_date__lt=today))
        events: list[TaskEvent] = []
        missed: list[TaskEvent] = []
        for task in overdue:
            if task.pinned and task.planned_date >= today:
                # You pulled it forward but didn't get to it: send it back, no penalty.
                events.append(
                    TaskEvent(
                        task=task,
                        type=TaskEvent.Type.RETURNED,
                        from_date=task.scheduled_date,
                        to_date=task.planned_date,
                        occurred_on=today,
                        note="Pulled earlier but not done, returned to its planned day",
                    )
                )
                task.scheduled_date = task.planned_date
                result.returned += 1
            else:
                missed.append(TaskEvent(task=task, type=TaskEvent.Type.MISSED, from_date=task.scheduled_date, occurred_on=today))
                task.missed_count += 1
                result.missed += 1
            task.pinned = False
        if overdue:
            Task.objects.bulk_update(overdue, ["scheduled_date", "pinned", "missed_count"], batch_size=200)
            TaskEvent.objects.bulk_create([*events, *missed], batch_size=200)

        result.replan = replan(today, settings, note="Daily auto-reschedule")
        if missed:
            # The one row per miss also says where the task landed (None: it overflowed, and
            # the replan's own OVERFLOW row, written after it, is the newer entry in the log).
            for event in missed:
                event.to_date = result.replan.moved_to.get(event.task_id)
            TaskEvent.objects.bulk_update(missed, ["to_date"], batch_size=200)
        # Once a day: automatic history past the retention window goes (this plan's rows only).
        expired_events(TaskEvent.objects, today).delete()
        settings.last_synced_on = today
        settings.save(update_fields=["last_synced_on", "updated_at"])
        return result


# --------------------------------------------------------------------------- task actions


def _event(task: Task, kind: str, today: date, *, from_date=None, to_date=None, note: str = "") -> None:
    TaskEvent.objects.create(task=task, type=kind, from_date=from_date, to_date=to_date, occurred_on=today, note=note[:200])


def complete_task(today: date, task: Task, *, actual_minutes: int | None = None, when: datetime | None = None) -> Task:
    with _LOCK, transaction.atomic():
        task.refresh_from_db()
        if task.status == Task.Status.COMPLETED:
            return task
        if task.status == Task.Status.SKIPPED:
            raise SchedulerError("Restore this task before completing it.")
        moved_day = task.scheduled_date != today
        task.status = Task.Status.COMPLETED
        task.completed_at = when or clock_now()
        task.completed_on = today
        task.actual_minutes = max(1, min(int(actual_minutes or task.estimated_minutes), 600))
        task.scheduled_date = today
        task.pinned = False
        task.not_before = None
        task.save()
        _event(task, TaskEvent.Type.COMPLETED, today, to_date=today)
        if moved_day:
            replan(today, note="Completed ahead of schedule")
        return task


def reopen_task(today: date, task: Task) -> Task:
    with _LOCK, transaction.atomic():
        task.refresh_from_db()
        if task.status != Task.Status.COMPLETED:
            return task
        settings = get_settings()
        task.status = Task.Status.PENDING
        task.completed_at = None
        task.completed_on = None
        task.actual_minutes = None
        if task.scheduled_date is None or task.scheduled_date < today:
            task.scheduled_date = today
        task.pinned = task.scheduled_date == today
        task.save()
        _event(task, TaskEvent.Type.REOPENED, today, to_date=task.scheduled_date)
        replan(today, settings, note="Task reopened")
        task.refresh_from_db()
        return task


def skip_task(today: date, task: Task) -> Task:
    with _LOCK, transaction.atomic():
        task.refresh_from_db()
        if task.status != Task.Status.PENDING:
            raise SchedulerError("Only pending tasks can be skipped.")
        task.status = Task.Status.SKIPPED
        task.pinned = False
        task.save()
        _event(task, TaskEvent.Type.SKIPPED, today, from_date=task.scheduled_date)
        replan(today, note="Task skipped")
        return task


def unskip_task(today: date, task: Task) -> Task:
    with _LOCK, transaction.atomic():
        task.refresh_from_db()
        if task.status != Task.Status.SKIPPED:
            return task
        task.status = Task.Status.PENDING
        task.scheduled_date = max(task.planned_date, today)
        task.pinned = False
        task.save()
        _event(task, TaskEvent.Type.UNSKIPPED, today, to_date=task.scheduled_date)
        replan(today, note="Task restored")
        task.refresh_from_db()
        return task


def move_task(today: date, task: Task, target: date, *, extend: bool = False) -> Task:
    """Move a pending task. Earlier = pinned to that day (today may be extended on request).
    Later = postponed: it will not be scheduled before ``target``."""
    with _LOCK, transaction.atomic():
        settings = get_settings()
        task.refresh_from_db()
        if task.status != Task.Status.PENDING:
            raise SchedulerError("Only pending tasks can be moved.")
        if target < today:
            raise SchedulerError("You can't move a task into the past.")
        if target > settings.deadline:
            raise SchedulerError("That date is after your preparation deadline.")
        current = task.scheduled_date
        if current == target:
            return task
        if current is None or target < current:
            free = free_minutes(settings, target, today, exclude_id=task.id)
            if task.estimated_minutes > free:
                needed = task.estimated_minutes - max(free, 0)
                if target != today:
                    raise NeedsMoreTime(
                        "That day is already full. Only today's budget can be extended.",
                        needed_minutes=needed,
                        can_extend=False,
                    )
                cap = capacity_for(settings, today)
                if not extend:
                    raise NeedsMoreTime(
                        f"Today needs {needed} more minutes for this task.",
                        needed_minutes=needed,
                        capacity=cap,
                        new_capacity=cap + needed,
                        can_extend=cap + needed <= MAX_EXTENDED_DAY_MINUTES,
                    )
                if cap + needed > MAX_EXTENDED_DAY_MINUTES:
                    raise SchedulerError(f"A single day can't exceed {MAX_EXTENDED_DAY_MINUTES} minutes.")
                _set_capacity(settings, today, cap + needed, note=f"Extended for: {task.title}")
            task.scheduled_date = target
            task.pinned = True
            task.not_before = None
            task.save()
            kind = TaskEvent.Type.PULLED if target == today else TaskEvent.Type.RESCHEDULED
            _event(task, kind, today, from_date=current, to_date=target, note=USER_MOVE_NOTE)
        else:
            task.not_before = target
            task.pinned = False
            task.save()
            _event(task, TaskEvent.Type.POSTPONED, today, from_date=current, to_date=target, note="Postponed by you")
        replan(today, settings, note="After your change")
        task.refresh_from_db()
        return task


def pull_forward(today: date, settings: PlanSettings | None = None) -> list[Task]:
    """Fill today's free budget with the next upcoming tasks, in plan order."""
    settings = settings or get_settings()
    free = free_minutes(settings, today, today)
    if free < MIN_USEFUL_SLOT:
        return []
    candidates = (
        Task.objects.filter(status=Task.Status.PENDING, scheduled_date__gt=today)
        .exclude(kind__in=[Task.Kind.ASSESSMENT, Task.Kind.REVIEW])
        .order_by("scheduled_date", "sequence", "id")[:60]
    )
    pulled: list[Task] = []
    blocked_topics: set[int] = set()
    horizon: date | None = None
    for task in candidates:
        horizon = horizon or task.scheduled_date + timedelta(days=7)
        if task.scheduled_date > horizon:
            break
        if task.topic_id is not None and task.topic_id in blocked_topics:
            continue
        if task.estimated_minutes <= free:
            old = task.scheduled_date
            task.scheduled_date = today
            task.pinned = True
            task.not_before = None
            task.save(update_fields=["scheduled_date", "pinned", "not_before", "updated_at"])
            _event(task, TaskEvent.Type.PULLED, today, from_date=old, to_date=today, note="Study-more session")
            pulled.append(task)
            free -= task.estimated_minutes
            if free < MIN_USEFUL_SLOT:
                break
        elif task.topic_id is not None:
            # Keep topic order intact: never pull a later task of a topic ahead of an earlier one.
            blocked_topics.add(task.topic_id)
    if pulled:
        replan(today, settings, note="After study-more session")
    return pulled


def set_today_budget(today: date, minutes: int) -> int:
    """Set today's budget explicitly (above the limit only because you asked)."""
    with _LOCK, transaction.atomic():
        settings = get_settings()
        floor = used_minutes(today)
        if minutes < floor:
            raise SchedulerError(f"You've already completed {floor} minutes today.")
        if minutes > MAX_EXTENDED_DAY_MINUTES:
            raise SchedulerError(f"A single day can't exceed {MAX_EXTENDED_DAY_MINUTES} minutes.")
        note = "Lighter day requested" if minutes < settings.daily_limit_minutes else "Extended by you"
        value = _set_capacity(settings, today, minutes, note=note)
        replan(today, settings, note="Today's budget changed")
        return value


def _pending_ids_on(day: date) -> set[int]:
    return set(Task.objects.filter(status=Task.Status.PENDING, scheduled_date=day).values_list("id", flat=True))


def extend_today(today: date, extra_minutes: int, *, pull: bool = True) -> tuple[int, list[Task]]:
    """Add study time to today; overdue work fills it first, then upcoming tasks are pulled in.

    Returns the new budget and every task that moved into today as a result."""
    with _LOCK, transaction.atomic():
        settings = get_settings()
        extra = int(extra_minutes)
        if extra < 5:
            raise SchedulerError("Add at least 5 minutes.")
        cap = capacity_for(settings, today)
        if cap + extra > MAX_EXTENDED_DAY_MINUTES:
            raise SchedulerError(f"A single day can't exceed {MAX_EXTENDED_DAY_MINUTES} minutes.")
        before = _pending_ids_on(today)
        value = _set_capacity(settings, today, cap + extra, note=f"+{extra} min requested by you")
        replan(today, settings, note="Today's budget extended")
        if pull:
            pull_forward(today, settings)
        moved_ids = _pending_ids_on(today) - before
        moved = list(Task.objects.filter(id__in=moved_ids).select_related("topic", "track").order_by("priority", "sequence"))
        return value, moved


def reset_today_budget(today: date) -> int:
    with _LOCK, transaction.atomic():
        settings = get_settings()
        floor = used_minutes(today)
        target = max(settings.daily_limit_minutes, 0)
        if floor > target:
            target = floor
        value = _set_capacity(settings, today, target)
        replan(today, settings, note="Today's budget reset")
        return value


def create_task(
    today: date,
    *,
    title: str,
    estimated_minutes: int,
    priority: int,
    planned_date: date,
    track=None,
    topic=None,
    description: str = "",
    kind: str = Task.Kind.CUSTOM,
    links: list | None = None,
    source_attempt=None,
    is_custom: bool = True,
    run_replan: bool = True,
) -> Task:
    settings = get_settings()
    planned = max(planned_date, today)
    if planned > settings.deadline:
        raise SchedulerError("That date is after your preparation deadline.")
    sequence = (
        Task.objects.filter(planned_date__lte=planned).order_by("-sequence").values_list("sequence", flat=True).first() or 0
    )
    task = Task.objects.create(
        title=title[:200],
        description=description,
        estimated_minutes=estimated_minutes,
        priority=priority,
        planned_date=planned,
        scheduled_date=planned,
        track=track or (topic.track if topic else None),
        topic=topic,
        kind=kind,
        links=links or [],
        sequence=sequence,
        source_attempt=source_attempt,
        is_custom=is_custom,
    )
    _event(task, TaskEvent.Type.CREATED, today, to_date=planned)
    if run_replan:
        with _LOCK:
            replan(today, settings, note="New task added")
        task.refresh_from_db()
    return task


def lock():
    """Expose the scheduler lock for multi-step operations in other services."""
    return _LOCK

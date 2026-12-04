"""Read models for the dashboard, planner, schedule, progress tracker and roadmap."""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta

from django.db.models import Q

from ..data.curriculum import STACK_MONTHS, STACK_WEEK_THEMES, month_of_week
from ..data.topic_reading import BY_TOPIC, reading
from ..data.videos import for_topic as videos_for
from ..models import PLAN_WEEKS, AssessmentAttempt, DayCapacity, DaySnapshot, PlanSettings, Task, TaskEvent, Topic, Track
from ..serializers import TOPIC_TEXT_ON_TASK, event_dict, hydrate, task_dict, task_dicts, topic_brief, track_dict
from . import assessments
from .clock import daterange
from .scheduler import capacity_for, overrides_between, used_minutes

DONE = Task.Status.COMPLETED
PENDING = Task.Status.PENDING
SKIPPED = Task.Status.SKIPPED
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
FULL_WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
# Newest history rows scanned for the Schedule page's 40-entry log (latest change per task per day).
EVENT_LOG_WINDOW = 120

# The task columns the read models below use. Everything else (description, links, notes,
# the topic's text and JSON) is fetched only for the few tasks a page lists in full, through
# ``serializers.hydrate``. Reading another attribute on a light row costs one query per row;
# the SQL budgets in tests/test_snapshots.py catch that.
LIGHT_FIELDS = (
    "id", "status", "kind", "title", "priority", "sequence", "estimated_minutes", "actual_minutes",
    "planned_date", "scheduled_date", "completed_on", "not_before", "missed_count", "reschedule_count",
    "assessment_week", "topic", "track", "source_attempt",
)


def _light(qs):
    return qs.select_related("track").only(*LIGHT_FIELDS, "track__slug")


def _tasks() -> list[Task]:
    """Every required task of the plan as a light row, in plan order."""
    return list(_light(Task.objects).order_by("sequence", "id"))


def _attempts(kind: str) -> list[AssessmentAttempt]:
    """One quiz kind's attempts with the fields the pages read (never the answers)."""
    return list(
        AssessmentAttempt.objects.filter(assessment__kind=kind).select_related("assessment")
        .only("id", "assessment", "score_percent", "submitted_at", "submitted_on", "topic_breakdown", "assessment__week")
    )


@dataclass
class PlanData:
    """Everything a page reads about the plan, loaded once per request and shared by the
    building blocks below (which otherwise each query their own slice)."""

    tasks: list[Task]
    snapshots: dict[date, DaySnapshot]
    overrides: dict[date, int]
    attempts: list[AssessmentAttempt] = field(default_factory=list)
    accuracy: dict[int, dict] = field(default_factory=dict)

    def used(self, day: date) -> int:
        """Planned minutes of required tasks completed on ``day`` (same as scheduler.used_minutes)."""
        return sum(t.estimated_minutes for t in self.tasks if t.status == DONE and t.completed_on == day)

    def capacity(self, settings: PlanSettings, day: date) -> int:
        return self.overrides.get(day, settings.daily_limit_minutes)


def load_plan(*, attempts: bool = True) -> PlanData:
    data = PlanData(
        tasks=_tasks(),
        snapshots={s.date: s for s in DaySnapshot.objects.only(*SNAPSHOT_FIELDS)},
        overrides=dict(DayCapacity.objects.values_list("date", "minutes")),
    )
    if attempts:
        data.attempts = _attempts(assessments.MAIN)
        data.accuracy = assessments.topic_accuracy(assessments.MAIN, attempts=data.attempts)
    return data


SNAPSHOT_FIELDS = ("date", "planned_minutes", "planned_count", "completed_minutes", "completed_count", "missed_minutes", "missed_count")


def topic_catalog(*fields: str):
    """The shared topics with their track, in curriculum order, without the reading list,
    practice links and summary (about 550 bytes per topic) unless named in ``fields``."""
    heavy = {"summary", "resources", "practice_links"} - set(fields)
    return Topic.objects.select_related("track").defer(*heavy).order_by("order")


def _active(tasks: list[Task]) -> list[Task]:
    return [t for t in tasks if t.status != SKIPPED]


def _spent(task: Task) -> int:
    return task.actual_minutes or task.estimated_minutes


def clamp_week(settings: PlanSettings, day: date) -> int:
    return min(max(settings.week_of(day), 1), PLAN_WEEKS)


# --------------------------------------------------------------------------- building blocks


def plan_info(settings: PlanSettings, today: date) -> dict:
    total = settings.total_days
    day_number = min(max((today - settings.start_date).days + 1, 0), total)
    week = clamp_week(settings, today)
    return {
        "display_name": settings.display_name,
        "start_date": settings.start_date,
        "deadline": settings.deadline,
        "daily_limit": settings.daily_limit_minutes,
        "day_number": day_number,
        "total_days": total,
        "current_week": week,
        "total_weeks": PLAN_WEEKS,
        "current_month": month_of_week(week),
        "month_title": STACK_MONTHS[settings.stack][month_of_week(week)][0],
        "week_theme": STACK_WEEK_THEMES[settings.stack].get(week, ""),
        "stack": settings.stack,
        "optional_stack": settings.optional_stack,
        "days_left": max((settings.deadline - today).days, 0),
        "time_elapsed_percent": round(100 * day_number / total, 1) if total else 0,
        "is_demo": settings.is_demo,
        "plan_over": today > settings.deadline,
        "not_started": today < settings.start_date,
    }


def completion(tasks: list[Task]) -> dict:
    active = _active(tasks)
    total_minutes = sum(t.estimated_minutes for t in active)
    done = [t for t in active if t.status == DONE]
    done_minutes = sum(t.estimated_minutes for t in done)
    return {
        "percent": round(100 * done_minutes / total_minutes, 1) if total_minutes else 0.0,
        "completed_minutes": done_minutes,
        "total_minutes": total_minutes,
        "completed_tasks": len(done),
        "total_tasks": len(active),
    }


def status_counts(tasks: list[Task], today: date) -> dict:
    pending = [t for t in tasks if t.status == PENDING]
    return {
        "completed": sum(1 for t in tasks if t.status == DONE),
        "pending": len(pending),
        "skipped": sum(1 for t in tasks if t.status == SKIPPED),
        "missed": sum(1 for t in tasks if t.missed_count > 0),
        "missed_open": sum(1 for t in pending if t.missed_count > 0),
        "missed_events": sum(t.missed_count for t in tasks),
        "overdue": sum(1 for t in pending if t.scheduled_date and t.scheduled_date < today),
        "postponed": sum(1 for t in pending if t.scheduled_date is None),
        "postponed_minutes": sum(t.estimated_minutes for t in pending if t.scheduled_date is None),
        "postponed_by_you": sum(1 for t in pending if t.not_before and t.not_before > today),
        "rescheduled": sum(1 for t in tasks if t.reschedule_count > 0),
    }


def streaks(tasks: list[Task], today: date) -> tuple[int, int]:
    return streaks_from_dates((t.completed_on for t in tasks if t.status == DONE and t.completed_on), today)


def streaks_from_dates(study_days, today: date) -> tuple[int, int]:
    """(current, best) run of consecutive days with at least one completed task."""
    days = sorted(set(study_days))
    dayset = set(days)
    current = 0
    cursor = today if today in dayset else today - timedelta(days=1)
    while cursor in dayset:
        current += 1
        cursor -= timedelta(days=1)
    best = run = 0
    previous = None
    for day in days:
        run = run + 1 if previous and day == previous + timedelta(days=1) else 1
        best = max(best, run)
        previous = day
    return current, best


def summarize_today(settings: PlanSettings, today: date, todays: list[Task], capacity: int) -> dict:
    """Today's budget line: what's done, what's still scheduled and what's free.

    ``todays`` are the required tasks completed today or still scheduled for today. The same
    numbers appear on the dashboard and in the app's top bar (``today_summary``)."""
    done = [t for t in todays if t.status == DONE and t.completed_on == today]
    pending = [t for t in todays if t.status == PENDING and t.scheduled_date == today]
    done_est = sum(t.estimated_minutes for t in done)
    scheduled = sum(t.estimated_minutes for t in pending)
    return {
        "capacity": capacity,
        "default_limit": settings.daily_limit_minutes,
        "is_extended": capacity > settings.daily_limit_minutes,
        "planned_minutes": done_est + scheduled,
        "completed_minutes": sum(_spent(t) for t in done),
        "completed_planned_minutes": done_est,
        "scheduled_minutes": scheduled,
        "completed_tasks": len(done),
        "pending_tasks": len(pending),
        "free_minutes": max(capacity - done_est - scheduled, 0),
    }


def day_series(settings: PlanSettings, start: date, end: date, today: date, tasks: list[Task], *,
               snapshots: dict[date, DaySnapshot] | None = None, overrides: dict[date, int] | None = None) -> list[dict]:
    snaps = snapshots if snapshots is not None else {s.date: s for s in DaySnapshot.objects.filter(date__range=(start, end))}
    overrides = overrides if overrides is not None else overrides_between(start, end)
    spent = defaultdict(int)
    done_est = defaultdict(int)
    done_count = defaultdict(int)
    scheduled = defaultdict(int)
    scheduled_count = defaultdict(int)
    by_track: dict[date, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for task in tasks:
        key = task.track.slug if task.track else "weekly"
        if task.status == DONE and task.completed_on and start <= task.completed_on <= end:
            spent[task.completed_on] += _spent(task)
            done_est[task.completed_on] += task.estimated_minutes
            done_count[task.completed_on] += 1
            by_track[task.completed_on][key] += task.estimated_minutes
        elif task.status == PENDING and task.scheduled_date and start <= task.scheduled_date <= end:
            scheduled[task.scheduled_date] += task.estimated_minutes
            scheduled_count[task.scheduled_date] += 1
            by_track[task.scheduled_date][key] += task.estimated_minutes
    series = []
    for day in daterange(start, end):
        capacity = overrides.get(day, settings.daily_limit_minutes)
        snap = snaps.get(day)
        if day < today:
            planned = snap.planned_minutes if snap else done_est[day]
            missed = snap.missed_minutes if snap else 0
            missed_count = snap.missed_count if snap else 0
        else:
            planned = done_est[day] + scheduled[day]
            missed = missed_count = 0
        series.append(
            {
                "date": day,
                "weekday": WEEKDAYS[day.weekday()],
                "capacity": capacity,
                "planned": planned,
                "completed": spent[day],
                "completed_planned": done_est[day],
                "completed_count": done_count[day],
                "scheduled": scheduled[day],
                "scheduled_count": scheduled_count[day],
                "missed": missed,
                "missed_count": missed_count,
                "by_track": dict(by_track[day]),
                "is_today": day == today,
                "is_future": day > today,
                "is_extended": capacity > settings.daily_limit_minutes,
            }
        )
    return series


def projection(settings: PlanSettings, today: date, tasks: list[Task], *, data: PlanData | None = None) -> dict:
    pending = [t for t in tasks if t.status == PENDING]
    remaining = sum(t.estimated_minutes for t in pending)
    days_left = max((settings.deadline - today).days + 1, 0)
    available = 0
    if days_left:
        overrides = data.overrides if data is not None else overrides_between(today, settings.deadline)
        available = sum(overrides.get(d, settings.daily_limit_minutes) for d in daterange(today, settings.deadline))
        available -= data.used(today) if data is not None else used_minutes(today)
    window_start = max(settings.start_date, today - timedelta(days=13))
    window_days = max((today - window_start).days + 1, 1)
    recent = sum(
        t.estimated_minutes for t in tasks if t.status == DONE and t.completed_on and window_start <= t.completed_on <= today
    )
    pace = recent / window_days
    projected_finish = today + timedelta(days=max(math.ceil(remaining / pace) - 1, 0)) if pace > 0 and remaining else None
    scheduled_days = [t.scheduled_date for t in pending if t.scheduled_date]
    overflow = [t for t in pending if t.scheduled_date is None]
    buffer_minutes = available - remaining
    if overflow or buffer_minutes < 0:
        status = "at_risk"
    elif (projected_finish and projected_finish > settings.deadline) or buffer_minutes < 0.1 * remaining:
        status = "tight"
    else:
        status = "on_track"
    return {
        "status": status,
        "remaining_minutes": remaining,
        "available_minutes": max(available, 0),
        "buffer_minutes": buffer_minutes,
        "days_left": days_left,
        "required_daily_minutes": round(remaining / days_left) if days_left else remaining,
        "pace_daily_minutes": round(pace),
        "projected_finish": projected_finish,
        "scheduled_finish": max(scheduled_days) if scheduled_days else None,
        "overflow_count": len(overflow),
        "overflow_minutes": sum(t.estimated_minutes for t in overflow),
        "deadline": settings.deadline,
    }


def track_progress(settings: PlanSettings, tasks: list[Task], today: date, accuracy: dict[int, dict]) -> list[dict]:
    rows = []
    for track in Track.objects.exclude(slug=settings.optional_stack):
        mine = [t for t in _active(tasks) if t.track_id == track.id]
        total = sum(t.estimated_minutes for t in mine)
        done = sum(t.estimated_minutes for t in mine if t.status == DONE)
        expected = sum(t.estimated_minutes for t in mine if t.planned_date <= today)
        done_expected = sum(t.estimated_minutes for t in mine if t.status == DONE and t.planned_date <= today)
        topic_ids = {t.topic_id for t in mine if t.topic_id}
        correct = sum(accuracy[tid]["correct"] for tid in topic_ids if tid in accuracy)
        asked = sum(accuracy[tid]["total"] for tid in topic_ids if tid in accuracy)
        rows.append(
            {
                **track_dict(track),
                "total_minutes": total,
                "completed_minutes": done,
                "expected_minutes": expected,
                "percent": round(100 * done / total, 1) if total else 0.0,
                "expected_percent": round(100 * expected / total, 1) if total else 0.0,
                "lag_minutes": max(expected - done_expected, 0),
                "ahead_minutes": sum(t.estimated_minutes for t in mine if t.status == DONE and t.planned_date > today),
                "total_tasks": len(mine),
                "completed_tasks": sum(1 for t in mine if t.status == DONE),
                "missed_events": sum(t.missed_count for t in mine),
                "overflow_minutes": sum(t.estimated_minutes for t in mine if t.status == PENDING and t.scheduled_date is None),
                "quiz_accuracy": round(100 * correct / asked) if asked else None,
            }
        )
    return rows


def topic_progress(tasks: list[Task], today: date, accuracy: dict[int, dict]) -> list[dict]:
    grouped: dict[int, list[Task]] = defaultdict(list)
    for task in _active(tasks):
        if task.topic_id:
            grouped[task.topic_id].append(task)
    rows = []
    for topic in topic_catalog():
        mine = grouped.get(topic.id, [])
        if not mine:
            continue
        total = sum(t.estimated_minutes for t in mine)
        done = sum(t.estimated_minutes for t in mine if t.status == DONE)
        expected = sum(t.estimated_minutes for t in mine if t.planned_date <= today)
        done_expected = sum(t.estimated_minutes for t in mine if t.status == DONE and t.planned_date <= today)
        lag = max(expected - done_expected, 0)
        pending = [t for t in mine if t.status == PENDING]
        first_planned = min(t.planned_date for t in mine)
        if not pending:
            state = "done"
        elif lag > 0:
            state = "behind"
        elif done > 0:
            state = "in_progress"
        elif first_planned > today:
            state = "upcoming"
        else:
            state = "in_progress"
        acc = accuracy.get(topic.id)
        rows.append(
            {
                "id": topic.id,
                "slug": topic.slug,
                "name": topic.name,
                "week": topic.week,
                "month": topic.month,
                "track": track_dict(topic.track),
                "total_tasks": len(mine),
                "completed_tasks": sum(1 for t in mine if t.status == DONE),
                "pending_tasks": len(pending),
                "total_minutes": total,
                "completed_minutes": done,
                "percent": round(100 * done / total, 1) if total else 0.0,
                "lag_minutes": lag,
                "missed_events": sum(t.missed_count for t in mine),
                "open_missed": sum(1 for t in pending if t.missed_count > 0),
                "postponed_by_you": sum(1 for t in pending if t.not_before and t.not_before > today),
                "overflow_minutes": sum(t.estimated_minutes for t in pending if t.scheduled_date is None),
                "quiz_accuracy": acc["percent"] if acc else None,
                "quiz_questions": acc["total"] if acc else 0,
                "status": state,
                "first_planned": first_planned,
                "next_scheduled": min((t.scheduled_date for t in pending if t.scheduled_date), default=None),
            }
        )
    return rows


def focus_areas(topics: list[dict], tasks: list[Task], today: date) -> list[dict]:
    revision_by_topic: dict[int, Task] = {}
    for task in tasks:
        if task.status == PENDING and task.source_attempt_id and task.topic_id:
            current = revision_by_topic.get(task.topic_id)
            if current is None or (task.scheduled_date or date.max) < (current.scheduled_date or date.max):
                revision_by_topic[task.topic_id] = task
    areas = []
    for row in topics:
        accuracy = row["quiz_accuracy"]
        quiz_gap = (70 - accuracy) / 10 if accuracy is not None and accuracy < 70 else 0
        score = (
            row["lag_minutes"] / 30
            + 1.5 * row["open_missed"]
            + row["overflow_minutes"] / 30
            + quiz_gap
            + 0.5 * row["postponed_by_you"]
        )
        if score <= 0.5:
            continue
        reasons = []
        if row["lag_minutes"] >= 15:
            reasons.append(f"{row['lag_minutes']} min behind plan")
        if row["open_missed"]:
            reasons.append(f"{row['open_missed']} missed task{'s' if row['open_missed'] > 1 else ''} still open")
        if accuracy is not None and accuracy < 70:
            reasons.append(f"quiz accuracy {accuracy}%")
        if row["overflow_minutes"]:
            reasons.append(f"{row['overflow_minutes']} min won't fit before the deadline")
        if row["postponed_by_you"]:
            reasons.append(f"postponed {row['postponed_by_you']}×")
        revision = revision_by_topic.get(row["id"])
        if revision and revision.scheduled_date:
            suggestion = f"Do “{revision.title}” on {revision.scheduled_date:%a, %b %d}."
        elif row["lag_minutes"] or row["open_missed"]:
            extra = max(30, int(math.ceil(row["lag_minutes"] / 30.0)) * 30)
            if extra > 60:
                sessions = math.ceil(extra / 60)
                suggestion = f"Add +60 min on {sessions} days (Planner → Study more) to catch up."
            else:
                suggestion = f"Add a +{extra} min session today (Planner → Study more) to catch up."
        elif accuracy is not None and accuracy < 70:
            suggestion = f"Re-read your notes and retake the Week {row['week']} quiz."
        else:
            suggestion = "Keep this topic on your radar during weekly reviews."
        areas.append(
            {
                "topic_id": row["id"],
                "topic": row["name"],
                "track": row["track"],
                "week": row["week"],
                "score": round(score, 2),
                "reasons": reasons,
                "suggestion": suggestion,
            }
        )
    areas.sort(key=lambda a: -a["score"])
    top = max((a["score"] for a in areas), default=1) or 1
    for area in areas:
        area["severity"] = round(100 * area["score"] / top)
    return areas[:6]


def weekly_stats(settings: PlanSettings, tasks: list[Task], today: date, attempts: list[AssessmentAttempt], *,
                 snapshots: dict[date, DaySnapshot] | None = None) -> list[dict]:
    current = clamp_week(settings, today)
    snaps = snapshots if snapshots is not None else {s.date: s for s in DaySnapshot.objects.all()}
    best_quiz: dict[int, float] = {}
    for attempt in attempts:
        week = attempt.assessment.week
        best_quiz[week] = max(best_quiz.get(week, 0), attempt.score_percent)
    rows = []
    for week in range(1, current + 1):
        start, end = settings.week_range(week)
        baseline = [t for t in _active(tasks) if start <= t.planned_date <= end]
        baseline_minutes = sum(t.estimated_minutes for t in baseline)
        covered = sum(t.estimated_minutes for t in baseline if t.status == DONE)
        studied = sum(_spent(t) for t in tasks if t.status == DONE and t.completed_on and start <= t.completed_on <= end)
        by_track: dict[str, int] = defaultdict(int)
        for t in tasks:
            if t.status == DONE and t.completed_on and start <= t.completed_on <= end:
                by_track[t.track.slug if t.track else "weekly"] += _spent(t)
        past = [snaps[d] for d in daterange(start, min(end, today - timedelta(days=1))) if d in snaps]
        scheduled = sum(s.planned_minutes for s in past)
        missed = sum(s.missed_minutes for s in past)
        rows.append(
            {
                "week": week,
                "label": f"W{week}",
                "start": start,
                "end": end,
                "theme": STACK_WEEK_THEMES[settings.stack].get(week, ""),
                "baseline_minutes": baseline_minutes,
                "covered_minutes": covered,
                "coverage_percent": round(100 * covered / baseline_minutes) if baseline_minutes else 0,
                "studied_minutes": studied,
                "missed_minutes": missed,
                "missed_count": sum(s.missed_count for s in past),
                "adherence_percent": round(100 * (scheduled - missed) / scheduled) if scheduled else None,
                "quiz_score": best_quiz.get(week),
                "by_track": dict(by_track),
                "is_current": week == current,
            }
        )
    return rows


def monthly_stats(weeks: list[dict], stack: str = "python") -> list[dict]:
    months: dict[int, dict] = {}
    for row in weeks:
        month = month_of_week(row["week"])
        entry = months.setdefault(
            month,
            {
                "month": month,
                "label": f"M{month}",
                "title": STACK_MONTHS[stack][month][0],
                "baseline_minutes": 0,
                "covered_minutes": 0,
                "studied_minutes": 0,
                "missed_minutes": 0,
                "quiz_scores": [],
                "by_track": defaultdict(int),
                "weeks": 0,
            },
        )
        entry["weeks"] += 1
        for key in ("baseline_minutes", "covered_minutes", "studied_minutes", "missed_minutes"):
            entry[key] += row[key]
        if row["quiz_score"] is not None:
            entry["quiz_scores"].append(row["quiz_score"])
        for track, minutes in row["by_track"].items():
            entry["by_track"][track] += minutes
    result = []
    for entry in months.values():
        scores = entry.pop("quiz_scores")
        entry["by_track"] = dict(entry["by_track"])
        entry["coverage_percent"] = round(100 * entry["covered_minutes"] / entry["baseline_minutes"]) if entry["baseline_minutes"] else 0
        entry["avg_quiz_score"] = round(sum(scores) / len(scores), 1) if scores else None
        result.append(entry)
    return sorted(result, key=lambda e: e["month"])


def heatmap(settings: PlanSettings, today: date, tasks: list[Task], *, data: PlanData | None = None) -> list[dict]:
    series = day_series(settings, settings.start_date, settings.deadline, today, tasks,
                        snapshots=data.snapshots if data else None, overrides=data.overrides if data else None)
    cells = []
    for day in series:
        minutes = day["completed"]
        if day["is_future"]:
            level = -1
        elif minutes == 0:
            level = 0
        elif minutes < 45:
            level = 1
        elif minutes < 90:
            level = 2
        elif minutes < 150:
            level = 3
        else:
            level = 4
        cells.append(
            {
                "date": day["date"],
                "minutes": minutes,
                "planned": day["planned"],
                "missed_count": day["missed_count"],
                "is_extended": day["is_extended"],
                "level": level,
            }
        )
    return cells


def weekday_pattern(today: date, *, snapshots: dict[date, DaySnapshot] | None = None) -> list[dict]:
    buckets = {i: {"planned": 0, "missed": 0, "days": 0, "missed_count": 0} for i in range(7)}
    past = [s for d, s in snapshots.items() if d < today] if snapshots is not None else DaySnapshot.objects.filter(date__lt=today)
    for snap in past:
        bucket = buckets[snap.date.weekday()]
        bucket["planned"] += snap.planned_minutes
        bucket["missed"] += snap.missed_minutes
        bucket["missed_count"] += snap.missed_count
        bucket["days"] += 1
    rows = []
    for index, bucket in buckets.items():
        planned = bucket["planned"]
        rows.append(
            {
                "weekday": WEEKDAYS[index],
                "days": bucket["days"],
                "planned_minutes": planned,
                "missed_minutes": bucket["missed"],
                "missed_count": bucket["missed_count"],
                "adherence_percent": round(100 * (planned - bucket["missed"]) / planned) if planned else None,
            }
        )
    return rows


def burndown(settings: PlanSettings, today: date, tasks: list[Task], pace: float) -> list[dict]:
    active = _active(tasks)
    total = sum(t.estimated_minutes for t in active)
    done_by_day: dict[date, int] = defaultdict(int)
    for task in active:
        if task.status == DONE and task.completed_on:
            done_by_day[task.completed_on] += task.estimated_minutes
    days = list(daterange(settings.start_date, settings.deadline))
    points = []
    remaining = total
    remaining_today = None
    for index, day in enumerate(days):
        ideal = round(total * (1 - (index + 1) / len(days)))
        point = {"date": day, "ideal": max(ideal, 0), "actual": None, "projected": None}
        if day <= today:
            remaining -= done_by_day.get(day, 0)
            point["actual"] = max(remaining, 0)
            if day == today:
                remaining_today = remaining
                point["projected"] = max(remaining, 0)
        elif remaining_today is not None and pace > 0:
            point["projected"] = max(round(remaining_today - pace * (day - today).days), 0)
        points.append(point)
    return points


def insights(settings: PlanSettings, today: date, tasks: list[Task], proj: dict, tracks: list[dict], topics: list[dict], weekdays: list[dict]) -> list[dict]:
    items: list[dict] = []
    if proj["status"] == "at_risk":
        items.append(
            {
                "id": "deadline-risk",
                "tone": "critical",
                "title": f"{proj['overflow_count']} task(s) won't fit before your deadline",
                "detail": f"{proj['overflow_minutes']} minutes of low-priority work is postponed past {settings.deadline:%b %d}. Add study time today or skip optional tasks.",
                "action": {"label": "Open schedule", "to": "/schedule"},
            }
        )
    elif proj["status"] == "tight":
        finish = proj["projected_finish"]
        if finish and finish > settings.deadline:
            late = (finish - settings.deadline).days
            items.append(
                {
                    "id": "deadline-pace",
                    "tone": "warning",
                    "title": f"Pick up the pace: aim for {proj['required_daily_minutes']} min/day",
                    "detail": (
                        f"At your 14-day pace of {proj['pace_daily_minutes']} min/day you'd finish around {finish:%b %d}, "
                        f"{late} days after your {settings.deadline:%b %d} deadline. Following the daily plan keeps you on time."
                    ),
                    "action": {"label": "See projection", "to": "/progress"},
                }
            )
        else:
            items.append(
                {
                    "id": "deadline-tight",
                    "tone": "warning",
                    "title": "Your buffer before the deadline is thin",
                    "detail": f"{proj['remaining_minutes']} minutes left and only {max(proj['buffer_minutes'], 0)} minutes of slack until {settings.deadline:%b %d}.",
                    "action": {"label": "Open schedule", "to": "/schedule"},
                }
            )
    else:
        finish = proj["projected_finish"]
        detail = f"At {proj['pace_daily_minutes']} min/day you'd finish around {finish:%b %d}." if finish else "Complete a few tasks to unlock your projected finish date."
        items.append(
            {
                "id": "deadline-ok",
                "tone": "positive",
                "title": "On track for your deadline",
                "detail": f"{detail} Deadline: {settings.deadline:%b %d}.",
                "action": None,
            }
        )
    behind = sorted((t for t in tracks if t["lag_minutes"] >= 30), key=lambda t: -t["lag_minutes"])
    if behind:
        worst = behind[0]
        items.append(
            {
                "id": f"lag-{worst['slug']}",
                "tone": "warning",
                "title": f"{worst['short_name']} is {worst['lag_minutes']} min behind plan",
                "detail": f"Completed {worst['percent']}% vs {worst['expected_percent']}% expected by today. Overdue tasks are already rescheduled; a +30 min session would close the gap faster.",
                "action": {"label": "Plan extra time", "to": "/planner"},
            }
        )
    weak = sorted((t for t in topics if t["quiz_accuracy"] is not None and t["quiz_accuracy"] < 70), key=lambda t: t["quiz_accuracy"])
    if weak:
        topic = weak[0]
        items.append(
            {
                "id": f"weak-{topic['id']}",
                "tone": "warning",
                "title": f"Weak quiz topic: {topic['name']} ({topic['quiz_accuracy']}%)",
                "detail": "Revision tasks were added to your schedule automatically. Retake the quiz after revising.",
                "action": {"label": "Review quiz", "to": f"/assessments/{topic['week']}"},
            }
        )
    rated = [w for w in weekdays if w["adherence_percent"] is not None and w["days"] >= 2]
    if rated:
        low = min(rated, key=lambda w: w["adherence_percent"])
        if low["adherence_percent"] < 75:
            name = FULL_WEEKDAYS[WEEKDAYS.index(low["weekday"])]
            items.append(
                {
                    "id": "weekday",
                    "tone": "info",
                    "title": f"{name}s are your hardest day ({low['adherence_percent']}% done on time)",
                    "detail": f"You've missed {low['missed_count']} task(s) on {name}s. Consider setting a lighter budget on {name}s.",
                    "action": None,
                }
            )
    current, best = streaks(tasks, today)
    if current >= 3:
        items.append(
            {
                "id": "streak",
                "tone": "positive",
                "title": f"{current}-day study streak",
                "detail": f"Your best streak is {best} days. Keep it going today.",
                "action": None,
            }
        )
    return items


# --------------------------------------------------------------------------- page payloads


def today_summary(settings: PlanSettings, today: date) -> dict:
    """The app's top bar: today's budget line and the current streak, in three small queries
    (today's tasks, the days with completed work, today's budget override)."""
    todays = list(
        Task.objects.filter(Q(status=PENDING, scheduled_date=today) | Q(status=DONE, completed_on=today))
        .only("id", "status", "estimated_minutes", "actual_minutes", "scheduled_date", "completed_on")
    )
    study_days = Task.objects.filter(status=DONE, completed_on__isnull=False).values_list("completed_on", flat=True).distinct()
    current, _ = streaks_from_dates(study_days, today)
    return {**summarize_today(settings, today, todays, capacity_for(settings, today)), "streak_days": current}


def dashboard(settings: PlanSettings, today: date) -> dict:
    data = load_plan()
    tasks, attempts, accuracy = data.tasks, data.attempts, data.accuracy
    series = dict(snapshots=data.snapshots, overrides=data.overrides)
    week = clamp_week(settings, today)
    week_start, week_end = settings.week_range(week)
    this_week = day_series(settings, week_start, week_end, today, tasks, **series)
    last7 = day_series(settings, max(settings.start_date, today - timedelta(days=6)), today, today, tasks, **series)
    today_row = next((d for d in this_week if d["is_today"]), None) or day_series(settings, today, today, today, tasks, **series)[0]
    current_streak, best_streak = streaks(tasks, today)
    proj = projection(settings, today, tasks, data=data)
    tracks = track_progress(settings, tasks, today, accuracy)
    topics = topic_progress(tasks, today, accuracy)
    weeks = weekly_stats(settings, tasks, today, attempts, snapshots=data.snapshots)
    today_tasks = [t for t in tasks if (t.status == PENDING and t.scheduled_date == today) or (t.status == DONE and t.completed_on == today)]
    upcoming = (
        day_series(settings, today + timedelta(days=1), min(today + timedelta(days=6), settings.deadline), today, tasks, **series)
        if today < settings.deadline else []
    )
    week_topics = [
        {"id": t["id"], "name": t["name"], "track": t["track"], "percent": t["percent"], "status": t["status"]}
        for t in topics
        if t["week"] == week
    ]
    week_attempts = [a for a in attempts if a.assessment.week == week]
    assessment_task = next((t for t in tasks if t.kind == Task.Kind.ASSESSMENT and t.assessment_week == week), None)
    capacity = data.capacity(settings, today)
    studied_total = sum(_spent(t) for t in tasks if t.status == DONE)
    days_active = len({t.completed_on for t in tasks if t.status == DONE and t.completed_on})
    return {
        "today": today,
        "plan": plan_info(settings, today),
        "completion": completion(tasks),
        "counts": status_counts(tasks, today),
        "today_summary": summarize_today(settings, today, today_tasks, capacity),
        "study": {
            "today_minutes": today_row["completed"],
            "avg_7d": round(sum(d["completed"] for d in last7) / max(len(last7), 1)),
            "total_minutes": studied_total,
            "active_days": days_active,
            "streak_days": current_streak,
            "best_streak": best_streak,
        },
        "this_week": this_week,
        "last_7_days": last7,
        "weekly_trend": weeks[-8:],
        "tracks": tracks,
        "week_topics": week_topics,
        "today_tasks": task_dicts(sorted(today_tasks, key=lambda t: (t.status == DONE, t.priority, t.sequence))),
        "upcoming": upcoming,
        "assessment": {
            "week": week,
            "status": assessments.week_status(settings, week, today, bool(week_attempts)),
            "best_score": max((a.score_percent for a in week_attempts), default=None),
            "due_date": assessment_task.scheduled_date if assessment_task else week_end,
        },
        "projection": proj,
        "focus": focus_areas(topics, tasks, today)[:3],
        "insights": insights(settings, today, tasks, proj, tracks, topics, weekday_pattern(today, snapshots=data.snapshots))[:4],
    }


def progress(settings: PlanSettings, today: date) -> dict:
    data = load_plan()
    tasks, attempts, accuracy = data.tasks, data.attempts, data.accuracy
    proj = projection(settings, today, tasks, data=data)
    tracks = track_progress(settings, tasks, today, accuracy)
    topics = topic_progress(tasks, today, accuracy)
    weeks = weekly_stats(settings, tasks, today, attempts, snapshots=data.snapshots)
    weekdays = weekday_pattern(today, snapshots=data.snapshots)
    pending = [t for t in tasks if t.status == PENDING]
    postponed = sorted(
        [t for t in pending if t.scheduled_date is None or (t.not_before and t.not_before > today) or t.missed_count > 0],
        key=lambda t: (t.scheduled_date is not None, t.scheduled_date or date.max, t.priority),
    )
    return {
        "today": today,
        "plan": plan_info(settings, today),
        "completion": completion(tasks),
        "counts": status_counts(tasks, today),
        "projection": proj,
        "weekly": weeks,
        "monthly": monthly_stats(weeks, settings.stack),
        "heatmap": heatmap(settings, today, tasks, data=data),
        "tracks": tracks,
        "topics": topics,
        "weekday": weekdays,
        "burndown": burndown(settings, today, tasks, proj["pace_daily_minutes"]),
        "focus": focus_areas(topics, tasks, today),
        "insights": insights(settings, today, tasks, proj, tracks, topics, weekdays),
        "leftover_tasks": task_dicts(postponed[:40]),
        "quiz_history": [
            {
                "week": a.assessment.week,
                "score_percent": a.score_percent,
                "submitted_on": a.submitted_on,
                "attempt_id": a.id,
            }
            for a in sorted(attempts, key=lambda a: a.submitted_at)
        ],
    }


def schedule_overview(settings: PlanSettings, today: date, horizon: int = 21) -> dict:
    data = load_plan(attempts=False)
    tasks = data.tasks
    end = min(today + timedelta(days=horizon - 1), settings.deadline)
    days = (
        day_series(settings, today, end, today, tasks, snapshots=data.snapshots, overrides=data.overrides)
        if today <= settings.deadline else []
    )
    pending = [t for t in tasks if t.status == PENDING]
    # Rescheduling log: only schedule changes, and only the latest change per task per day.
    # Each row carries just what event_dict shows (the task's title, size, priority and track).
    raw = (
        TaskEvent.objects.filter(task__is_optional=False)
        .exclude(type__in=[TaskEvent.Type.CREATED, TaskEvent.Type.COMPLETED, TaskEvent.Type.REOPENED])
        .select_related("task__track")
        .only(
            "id", "type", "from_date", "to_date", "occurred_on", "created_at", "note", "task",
            "task__title", "task__estimated_minutes", "task__priority", "task__track",
            "task__track__slug", "task__track__name", "task__track__short_name", "task__track__color",
            "task__track__icon", "task__track__description",
        )[:EVENT_LOG_WINDOW]
    )
    events, seen = [], set()
    for event in raw:
        key = (event.task_id, event.occurred_on)
        if key in seen:
            continue
        seen.add(key)
        events.append(event)
        if len(events) >= 40:
            break
    capacity = data.capacity(settings, today)
    used = data.used(today)
    scheduled_today = sum(t.estimated_minutes for t in pending if t.scheduled_date == today)
    overflow = [t for t in pending if t.scheduled_date is None]
    backlog = sorted((t for t in pending if t.missed_count > 0), key=lambda t: (t.scheduled_date or date.max, t.priority))
    postponed = [t for t in pending if t.not_before and t.not_before > today]
    full = hydrate([*overflow, *backlog, *postponed])
    return {
        "today": today,
        "plan": plan_info(settings, today),
        "budget": {
            "capacity": capacity,
            "default_limit": settings.daily_limit_minutes,
            "used_minutes": used,
            "scheduled_minutes": scheduled_today,
            "free_minutes": max(capacity - used - scheduled_today, 0),
            "is_extended": capacity > settings.daily_limit_minutes,
        },
        "days": days,
        "health": projection(settings, today, tasks, data=data),
        "overflow": [full[t.id] for t in overflow],
        "backlog": [full[t.id] for t in backlog],
        "postponed": [full[t.id] for t in postponed],
        "events": [event_dict(e) for e in events],
    }


def day_detail(settings: PlanSettings, day: date, today: date) -> dict:
    # Listed tasks are shown in full; their topic's text and links are not (topic_brief).
    tasks = Task.objects.select_related("topic", "track").defer(*TOPIC_TEXT_ON_TASK)
    if day <= today:
        listed = list(
            tasks.filter(status=PENDING, scheduled_date=day) | tasks.filter(status=DONE, completed_on=day)
        )
    else:
        listed = list(tasks.filter(status=PENDING, scheduled_date=day))
    listed.sort(key=lambda t: (t.status == DONE, t.priority, t.sequence))
    week = clamp_week(settings, day)
    week_start, week_end = settings.week_range(week)
    # One read of the snapshots and budget overrides covers the day, its strip and the summary.
    span = (min(week_start, day), max(week_end, day))
    snapshots = {s.date: s for s in DaySnapshot.objects.filter(date__range=span).only(*SNAPSHOT_FIELDS)}
    overrides = overrides_between(*span)
    capacity = overrides.get(day, settings.daily_limit_minutes)
    used = sum(t.estimated_minutes for t in listed if t.status == DONE) if day == today else 0
    scheduled = sum(t.estimated_minutes for t in listed if t.status == PENDING)
    missed_events = (
        TaskEvent.objects.filter(type=TaskEvent.Type.MISSED, from_date=day, task__is_optional=False)
        .select_related("task__track", "task__topic")
        .defer(*(f"task__{f}" for f in TOPIC_TEXT_ON_TASK))
        if day < today
        else []
    )
    # The 7-day strip only sums minutes per day: light rows, not the full task list.
    strip = day_series(settings, week_start, week_end, today, list(_light(Task.objects.filter(status__in=[PENDING, DONE]))),
                       snapshots=snapshots, overrides=overrides)
    snapshot = snapshots.get(day)
    from .practice import day_work
    extras = day_work(settings, day, [*listed, *(e.task for e in missed_events)])
    next_up = []
    if day == today:
        next_up = [
            task_dict(t)
            for t in tasks.filter(status=PENDING, scheduled_date__gt=today).order_by("scheduled_date", "sequence", "id")[:6]
        ]
    return {
        "date": day,
        "today": today,
        "weekday": WEEKDAYS[day.weekday()],
        "week": week,
        "week_theme": STACK_WEEK_THEMES[settings.stack].get(week, ""),
        "is_today": day == today,
        "is_past": day < today,
        "is_future": day > today,
        "in_plan": settings.start_date <= day <= settings.deadline,
        "capacity": capacity,
        "default_limit": settings.daily_limit_minutes,
        "is_extended": capacity > settings.daily_limit_minutes,
        "used_minutes": used,
        "scheduled_minutes": scheduled,
        "free_minutes": max(capacity - used - scheduled, 0) if day >= today else 0,
        "tasks": [task_dict(t) for t in listed],
        "missed": [
            {**task_dict(e.task), "missed_on": e.from_date} for e in missed_events
        ],
        "snapshot": (
            {
                "planned_minutes": snapshot.planned_minutes,
                "completed_minutes": snapshot.completed_minutes,
                "missed_minutes": snapshot.missed_minutes,
                "planned_count": snapshot.planned_count,
                "completed_count": snapshot.completed_count,
                "missed_count": snapshot.missed_count,
            }
            if snapshot
            else None
        ),
        **extras,
        "week_strip": strip,
        "next_up": next_up,
        "plan_start": settings.start_date,
        "deadline": settings.deadline,
    }


def roadmap(settings: PlanSettings, today: date) -> dict:
    tasks = _tasks()
    accuracy = assessments.topic_accuracy(assessments.MAIN, attempts=_attempts(assessments.MAIN))
    topics = {row["id"]: row for row in topic_progress(tasks, today, accuracy)}
    by_week: dict[int, list[dict]] = defaultdict(list)
    for topic in Topic.objects.only("id", "week", "summary").order_by("order"):
        row = topics.get(topic.id)
        if row is None:
            continue
        by_week[topic.week].append({**row, "summary": topic.summary})
    current = clamp_week(settings, today)
    weekly_tasks = defaultdict(list)
    for task in _active(tasks):
        weekly_tasks[min(max(settings.week_of(task.planned_date), 1), PLAN_WEEKS)].append(task)
    optional_by_week = optional_topics(settings, today)
    months = []
    for month, (title, subtitle) in STACK_MONTHS[settings.stack].items():
        weeks = []
        for week in range(1, PLAN_WEEKS + 1):
            if month_of_week(week) != month:
                continue
            start, end = settings.week_range(week)
            mine = weekly_tasks[week]
            total = sum(t.estimated_minutes for t in mine)
            done = sum(t.estimated_minutes for t in mine if t.status == DONE)
            percent = round(100 * done / total) if total else 0
            if percent >= 100:
                state = "done"
            elif week == current:
                state = "current"
            elif week < current:
                state = "behind" if percent < 100 else "done"
            else:
                state = "upcoming"
            weeks.append(
                {
                    "week": week,
                    "theme": STACK_WEEK_THEMES[settings.stack].get(week, ""),
                    "start": start,
                    "end": end,
                    "status": state,
                    "percent": percent,
                    "total_minutes": total,
                    "completed_minutes": done,
                    "topics": by_week.get(week, []),
                    "optional_topics": optional_by_week.get(week, []),
                }
            )
        total = sum(w["total_minutes"] for w in weeks)
        done = sum(w["completed_minutes"] for w in weeks)
        months.append(
            {
                "month": month,
                "title": title,
                "subtitle": subtitle,
                "start": weeks[0]["start"],
                "end": weeks[-1]["end"],
                "percent": round(100 * done / total) if total else 0,
                "is_current": month_of_week(current) == month,
                "weeks": weeks,
            }
        )
    tracks = list(Track.objects.all())
    return {
        "today": today,
        "plan": plan_info(settings, today),
        "tracks": [track_dict(t) for t in tracks if t.slug != settings.optional_stack],
        "optional_tracks": [track_dict(t) for t in tracks if t.slug == settings.optional_stack],
        "months": months,
    }


def optional_topics(settings: PlanSettings, today: date) -> dict[int, list[dict]]:
    """The other stack's lessons by week. They never count toward plan progress."""
    grouped: dict[int, list[dict]] = defaultdict(list)
    lessons = Task.all_objects.filter(is_optional=True, topic__isnull=False).exclude(status=SKIPPED)
    for task in lessons.values("topic_id", "estimated_minutes", "status", "planned_date"):
        grouped[task["topic_id"]].append(task)
    accuracy = assessments.topic_accuracy(assessments.OPTIONAL, attempts=_attempts(assessments.OPTIONAL))
    by_week: dict[int, list[dict]] = defaultdict(list)
    for topic in topic_catalog("summary").filter(track__slug=settings.optional_stack):
        mine = grouped.get(topic.id)
        if not mine:
            continue
        total = sum(t["estimated_minutes"] for t in mine)
        done = sum(t["estimated_minutes"] for t in mine if t["status"] == DONE)
        first = min(t["planned_date"] for t in mine)
        by_week[topic.week].append({
            "id": topic.id, "slug": topic.slug, "name": topic.name, "week": topic.week, "month": topic.month,
            "track": track_dict(topic.track), "summary": topic.summary, "optional": True,
            "total_tasks": len(mine), "completed_tasks": sum(1 for t in mine if t["status"] == DONE),
            "pending_tasks": sum(1 for t in mine if t["status"] != DONE), "total_minutes": total, "completed_minutes": done,
            "percent": round(100 * done / total, 1) if total else 0.0, "lag_minutes": 0, "missed_events": 0,
            "open_missed": 0, "postponed_by_you": 0, "overflow_minutes": 0,
            "quiz_accuracy": accuracy.get(topic.id, {}).get("percent"), "quiz_questions": accuracy.get(topic.id, {}).get("total", 0),
            "status": "done" if done >= total else "in_progress" if done or first <= today else "upcoming",
            "first_planned": first, "next_scheduled": None,
        })
    return by_week


def topic_detail(settings: PlanSettings, topic: Topic, today: date) -> dict:
    # The other stack's topics hold optional lessons, which the default manager hides.
    optional = topic.track.slug == settings.optional_stack
    source = Task.all_objects.filter(is_optional=True) if optional else Task.objects
    related = source.filter(topic=topic).select_related("topic", "track")
    tasks = list(related.exclude(status=SKIPPED).order_by("sequence", "id"))
    skipped = list(related.filter(status=SKIPPED))
    acc = assessments.topic_accuracy(assessments.OPTIONAL if optional else assessments.MAIN).get(topic.id)
    total = sum(t.estimated_minutes for t in tasks)
    done = sum(t.estimated_minutes for t in tasks if t.status == DONE)
    resources = list(topic.resources or [])
    if topic.slug in BY_TOPIC:
        guide = reading(topic.slug, topic.name)
        resources = [guide, *(r for r in resources if r.get("url") != guide["url"])]
    return {
        **topic_brief(topic),
        "summary": topic.summary,
        "track": track_dict(topic.track),
        "importance": topic.importance,
        "optional": optional,
        "resources": resources,
        "videos": videos_for(topic.slug),
        "practice_links": topic.practice_links,
        "percent": round(100 * done / total, 1) if total else 0.0,
        "total_minutes": total,
        "completed_minutes": done,
        "quiz_accuracy": acc["percent"] if acc else None,
        "question_count": topic.questions.count(),
        "tasks": [task_dict(t) for t in tasks + skipped],
        "today": today,
    }

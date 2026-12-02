"""Builds a learner's 26-week plan for their chosen stack and creates realistic demo progress."""

from __future__ import annotations

import getpass
import random
from collections import deque
from dataclasses import dataclass, field
from datetime import date, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings as django_settings
from django.contrib.auth import get_user_model
from django.db import transaction

from .. import tenancy
from ..data.curriculum import COMPANIONS, STACK_MONTHS, STACK_TOPICS, STACK_WEEK_THEMES, TRACK_ORDER, stack_of, stack_slug
from ..models import DEFAULT_DAILY_LIMIT, PLAN_WEEKS, PlanSettings, Question, Task, Track
from . import curriculum_sync, scheduler
from .clock import at_local

STUDY_DAYS_PER_WEEK = 6
REVIEW_MINUTES = 60
ASSESSMENT_MINUTES = 45
LOCAL_USERNAME = "local"


class OnboardingRequired(scheduler.SchedulerError):
    status_code = 409

    def __init__(self):
        super().__init__("Choose your full-stack track to start your 6-month plan.", code="onboarding_required")


@dataclass
class _Spec:
    track: str | None
    topic_slug: str | None
    kind: str
    title: str
    minutes: int
    priority: int
    links: list = field(default_factory=list)
    description: str = ""
    assessment_week: int | None = None


def default_display_name() -> str:
    if django_settings.PREPTRACK_AUTH != "local":
        return "Future FAANG Engineer"
    try:
        name = getpass.getuser().strip()
    except Exception:  # noqa: BLE001
        name = ""
    return name.capitalize()[:60] if name else "Future FAANG Engineer"


def valid_timezone(name: str | None) -> str | None:
    if not name or len(name) > 64:
        return None
    try:
        ZoneInfo(name)
    except Exception:  # noqa: BLE001
        return None
    return name


def local_user():
    user, created = get_user_model().objects.get_or_create(username=LOCAL_USERNAME)
    if created:
        user.set_unusable_password()
        user.save(update_fields=["password"])
    return user


def _owner(user):
    if user is not None:
        return user
    current = tenancy.user_id()
    if current is not None:
        return get_user_model().objects.get(pk=current)
    return local_user()


def current_plan() -> PlanSettings:
    plan = PlanSettings.load()
    if plan is None:
        raise OnboardingRequired()
    curriculum_sync.ensure_current()
    if not tenancy.has_plan() or tenancy.plan_id() != plan.id:
        tenancy.use_plan(plan)
    return plan


def _week_specs(week: int, stack: str) -> dict[str, deque[_Spec]]:
    queues: dict[str, deque[_Spec]] = {}
    for spec in STACK_TOPICS[stack]:
        if spec["week"] != week:
            continue
        queue = queues.setdefault(spec["track"], deque())
        for kind, title, minutes, priority, links in spec["tasks"]:
            description = ""
            problems = [l for l in links if l.get("difficulty")]
            if problems:
                description = "Solve: " + "; ".join(f"{p['title']} ({p['difficulty']})" for p in problems)
            queue.append(_Spec(spec["track"], spec["slug"], kind, title, minutes, priority, list(links), description))
    return dict(sorted(queues.items(), key=lambda kv: TRACK_ORDER[kv[0]]))


def _fill_days(queues: dict[str, deque[_Spec]], n_days: int, limit: int) -> list[list[_Spec]]:
    """Spread a week's tasks over study days, balancing tracks and keeping each track's order."""
    totals = {k: sum(s.minutes for s in q) or 1 for k, q in queues.items()}
    days: list[list[_Spec]] = []
    for day_index in range(n_days):
        remaining_total = sum(s.minutes for q in queues.values() for s in q)
        target = remaining_total / max(1, n_days - day_index)
        free, used, day = limit, 0, []
        while used < target:
            best_key, best_score = None, -1.0
            for key, queue in queues.items():
                if not queue or queue[0].minutes > free:
                    continue
                score = sum(s.minutes for s in queue) / totals[key]
                if score > best_score + 1e-9:
                    best_key, best_score = key, score
            if best_key is None:
                break
            spec = queues[best_key].popleft()
            day.append(spec)
            free -= spec.minutes
            used += spec.minutes
        days.append(day)
    return days


def _weekly_specs(week: int) -> list[_Spec]:
    final = week == PLAN_WEEKS
    return [
        _Spec(
            None, None, Task.Kind.REVIEW,
            f"Weekly review · Week {week}: error log, notes & flashcards",
            REVIEW_MINUTES, Task.Priority.HIGH,
            description="Re-read this week's notes, re-solve two problems you struggled with and update your error log.",
        ),
        _Spec(
            None, None, Task.Kind.ASSESSMENT,
            f"{'Final' if final else 'Weekly'} assessment · Week {week} quiz + free mock test",
            ASSESSMENT_MINUTES, Task.Priority.CRITICAL,
            description="Take this week's generated quiz on the Assessments page, then try one of the free mock tests listed there.",
            assessment_week=week,
        ),
    ]


@transaction.atomic
def build_plan(
    start_date: date,
    *,
    user=None,
    stack: str = "python",
    daily_limit: int = DEFAULT_DAILY_LIMIT,
    display_name: str | None = None,
    is_demo: bool = False,
    timezone: str | None = None,
) -> PlanSettings:
    """Replace the learner's plan with a fresh 26-week plan starting on ``start_date``."""
    owner = _owner(user)
    stack = stack_of(stack)
    topics = curriculum_sync.ensure_catalog()
    PlanSettings.unscoped.filter(user=owner).delete()
    deadline = start_date + timedelta(days=PLAN_WEEKS * 7 - 1)
    plan = PlanSettings.unscoped.create(
        user=owner,
        stack=stack,
        timezone=valid_timezone(timezone) or django_settings.TIME_ZONE,
        display_name=display_name or default_display_name(),
        start_date=start_date,
        deadline=deadline,
        daily_limit_minutes=daily_limit,
        is_demo=is_demo,
    )
    tenancy.use_plan(plan)
    tracks = {t.slug: t for t in Track.objects.all()}
    rows: list[tuple[Task, str | None]] = []
    carry: dict[str, deque[_Spec]] = {}

    def add(spec: _Spec, day: date) -> None:
        topic = topics.get(spec.topic_slug) if spec.topic_slug else None
        task = Task(
            plan=plan,
            topic=topic,
            track=tracks.get(spec.track) if spec.track else None,
            title=spec.title,
            description=spec.description,
            kind=spec.kind,
            estimated_minutes=spec.minutes,
            priority=spec.priority,
            planned_date=day,
            scheduled_date=day,
            links=spec.links,
            assessment_week=spec.assessment_week,
            sequence=len(rows) + 1,
        )
        rows.append((task, spec.topic_slug))

    for week in range(1, PLAN_WEEKS + 1):
        week_start = start_date + timedelta(days=7 * (week - 1))
        queues = _week_specs(week, stack)
        for key, leftover in carry.items():
            queues.setdefault(key, deque()).extendleft(reversed(leftover))
        carry = {}
        for offset, day_specs in enumerate(_fill_days(queues, STUDY_DAYS_PER_WEEK, daily_limit)):
            for spec in day_specs:
                add(spec, week_start + timedelta(days=offset))
        last_day = week_start + timedelta(days=STUDY_DAYS_PER_WEEK)
        free = daily_limit - REVIEW_MINUTES - ASSESSMENT_MINUTES
        for key, queue in queues.items():
            while queue and queue[0].minutes <= free:
                spec = queue.popleft()
                add(spec, last_day)
                free -= spec.minutes
            if queue:
                carry[key] = queue
        for spec in _weekly_specs(week):
            add(spec, last_day)
    # Anything that could not be laid out in its week is placed by the scheduler.
    for queue in carry.values():
        for spec in queue:
            add(spec, deadline)
    # The other stack's matching lesson is an optional companion on the same day.
    companions = COMPANIONS[stack]
    optional_track = tracks[plan.optional_stack]
    optional = []
    for row, slug in rows:
        match = companions.get((slug, row.title))
        if match:
            target, (kind, title, minutes, priority, links) = match
            optional.append(Task(plan=plan, topic=topics[target], track=optional_track, is_optional=True, kind=kind,
                                 title=title, estimated_minutes=minutes, priority=priority, links=links,
                                 sequence=row.sequence, planned_date=row.planned_date, scheduled_date=row.planned_date))
    Task.unscoped.bulk_create([row for row, _ in rows] + optional, batch_size=200)
    return plan


def start_fresh(
    today: date,
    *,
    user=None,
    stack: str | None = None,
    daily_limit: int | None = None,
    display_name: str | None = None,
    timezone: str | None = None,
) -> PlanSettings:
    owner = _owner(user)
    previous = PlanSettings.unscoped.filter(user=owner).first()
    plan = build_plan(
        today,
        user=owner,
        stack=stack or (previous.stack if previous else "python"),
        daily_limit=daily_limit or (previous.daily_limit_minutes if previous else DEFAULT_DAILY_LIMIT),
        display_name=display_name or (previous.display_name if previous else None),
        timezone=timezone or (previous.timezone if previous else None),
    )
    scheduler.sync(today, force=True)
    return plan


# --------------------------------------------------------------------------- demo data

# Day offset -> behaviour. Anything not listed is a normal "full" day.
_DEMO_BEHAVIOUR = {
    3: "extra60",
    5: "partial",
    8: "partial",
    9: "skip",
    12: "extra30",
    16: "partial",
    18: "skip",
    19: "partial",
    22: "partial",
}
# Per-week quiz accuracy profile: (base accuracy, {topic_slug: accuracy}).
_DEMO_QUIZ = {
    1: (0.85, {}),
    2: (0.8, {"oops-solid": 0.25}),
    3: (0.8, {"python-iteration": 0.3}),
}


def _demo_minutes(rng: random.Random, estimate: int) -> int:
    return max(10, estimate + rng.choice([-15, -10, -5, 0, 0, 5, 10, 15, 20]))


def seed_demo(today: date, *, days_in: int = 21, seed: int = 7, user=None, stack: str = "python",
              timezone: str | None = None, display_name: str | None = None) -> PlanSettings:
    """A plan that started on a Monday about three weeks ago, with realistic history up to today."""
    from . import assessments  # local import avoids a cycle

    rng = random.Random(seed)
    start = today - timedelta(days=days_in + today.weekday())
    days_in = (today - start).days
    settings = build_plan(start, is_demo=True, user=user, stack=stack, timezone=timezone, display_name=display_name)
    for offset in range(days_in):
        day = start + timedelta(days=offset)
        scheduler.sync(day, force=True)
        behaviour = _DEMO_BEHAVIOUR.get(offset, "full")
        if behaviour == "skip":
            continue
        if behaviour.startswith("extra"):
            scheduler.extend_today(day, int(behaviour[5:]))
        todays = list(
            Task.objects.filter(status=Task.Status.PENDING, scheduled_date=day)
            .exclude(kind=Task.Kind.ASSESSMENT)
            .order_by("sequence", "id")
        )
        if behaviour == "partial" and len(todays) > 1:
            todays = todays[:-1]
        clock_minutes = rng.choice([0, 15, 30, 45])
        for task in todays:
            spent = _demo_minutes(rng, task.estimated_minutes)
            clock_minutes += spent + rng.choice([5, 10, 15])
            scheduler.complete_task(day, task, actual_minutes=spent, when=at_local(day, 18, 0) + timedelta(minutes=clock_minutes))
        week = settings.week_of(day)
        _, week_end = settings.week_range(week)
        if day == week_end and week in _DEMO_QUIZ:
            base, profile = _DEMO_QUIZ[week]
            profile = {stack_slug(slug, settings.stack): accuracy for slug, accuracy in profile.items()}
            assessment = assessments.get_or_generate(settings, week)
            questions = {q.id: q for q in Question.objects.filter(id__in=assessment.question_ids).select_related("topic")}
            answers = {}
            for qid in assessment.question_ids:
                question = questions[qid]
                accuracy = profile.get(question.topic.slug, base)
                if rng.random() < accuracy:
                    answers[str(qid)] = question.answer_index
                else:
                    wrong = [i for i in range(len(question.options)) if i != question.answer_index]
                    answers[str(qid)] = rng.choice(wrong)
            assessments.submit(
                settings,
                week,
                answers,
                duration_seconds=rng.randint(14, 24) * 60,
                today=day,
                when=at_local(day, 21, rng.choice([0, 10, 20, 30])),
            )
    scheduler.sync(today, force=True)
    # A realistic "in progress" today: the first task is already done.
    first = Task.objects.filter(status=Task.Status.PENDING, scheduled_date=today).order_by("sequence", "id").first()
    if first is not None:
        from .clock import now as clock_now

        scheduler.complete_task(today, first, actual_minutes=_demo_minutes(rng, first.estimated_minutes), when=clock_now() - timedelta(minutes=40))
    return PlanSettings.load()


def month_titles(stack: str = "python") -> dict[int, tuple[str, str]]:
    return STACK_MONTHS[stack_of(stack)]


def week_theme(week: int, stack: str = "python") -> str:
    return STACK_WEEK_THEMES[stack_of(stack)].get(week, "")

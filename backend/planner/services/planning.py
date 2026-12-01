"""Builds the 26-week plan from the curriculum and creates realistic demo progress."""

from __future__ import annotations

import getpass
import random
from collections import deque
from dataclasses import dataclass, field
from datetime import date, timedelta

from django.db import transaction

from ..data.curriculum import JAVA_COMPANIONS, JAVA_TRACK, MONTHS, OPTIONAL_JAVA, TOPICS, TRACKS, WEEK_THEMES, month_of_week
from ..data.questions import QUESTIONS
from ..models import (
    DEFAULT_DAILY_LIMIT,
    PLAN_WEEKS,
    Assessment,
    AssessmentAttempt,
    DayCapacity,
    DaySnapshot,
    PlanSettings,
    Question,
    Task,
    TaskEvent,
    Topic,
    Track,
)
from . import scheduler
from .clock import at_local

STUDY_DAYS_PER_WEEK = 6
REVIEW_MINUTES = 60
ASSESSMENT_MINUTES = 45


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
    try:
        name = getpass.getuser().strip()
    except Exception:  # noqa: BLE001
        name = ""
    return name.capitalize()[:60] if name else "Future FAANG Engineer"


def _wipe() -> None:
    TaskEvent.objects.all().delete()
    Task.all_objects.all().delete()
    AssessmentAttempt.objects.all().delete()
    Assessment.objects.all().delete()
    DaySnapshot.objects.all().delete()
    DayCapacity.objects.all().delete()
    Question.objects.all().delete()
    Topic.objects.all().delete()
    Track.objects.all().delete()
    PlanSettings.objects.all().delete()


def _load_catalog() -> dict[str, Topic]:
    tracks = {}
    for order, spec in enumerate([*TRACKS, JAVA_TRACK]):
        tracks[spec["slug"]] = Track.objects.create(order=order, **spec)
    topics: dict[str, Topic] = {}
    for order, spec in enumerate([*TOPICS, *OPTIONAL_JAVA]):
        topic = Topic.objects.create(
            track=tracks[spec["track"]],
            slug=spec["slug"],
            name=spec["name"],
            summary=spec["summary"],
            week=spec["week"],
            month=month_of_week(spec["week"]),
            order=order,
            importance=spec["importance"],
            resources=spec["resources"],
            practice_links=spec["practice"],
        )
        topics[topic.slug] = topic
    questions = []
    for slug, items in QUESTIONS.items():
        topic = topics.get(slug)
        if topic is None:
            continue
        for prompt, options, answer, explanation in items:
            difficulty = Question.Difficulty.EASY if topic.week <= 4 else Question.Difficulty.MEDIUM
            questions.append(
                Question(topic=topic, prompt=prompt, options=options, answer_index=answer, explanation=explanation, difficulty=difficulty)
            )
    Question.objects.bulk_create(questions)
    return topics


def _week_specs(week: int) -> dict[str, deque[_Spec]]:
    queues: dict[str, deque[_Spec]] = {}
    for spec in TOPICS:
        if spec["week"] != week:
            continue
        queue = queues.setdefault(spec["track"], deque())
        for kind, title, minutes, priority, links in spec["tasks"]:
            description = ""
            problems = [l for l in links if l.get("difficulty")]
            if problems:
                description = "Solve: " + "; ".join(f"{p['title']} ({p['difficulty']})" for p in problems)
            queue.append(_Spec(spec["track"], spec["slug"], kind, title, minutes, priority, list(links), description))
    order = {t["slug"]: i for i, t in enumerate(TRACKS)}
    return dict(sorted(queues.items(), key=lambda kv: order[kv[0]]))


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
def build_plan(start_date: date, *, daily_limit: int = DEFAULT_DAILY_LIMIT, display_name: str | None = None, is_demo: bool = False) -> PlanSettings:
    """Erase everything and lay out a fresh 26-week plan starting on ``start_date``."""
    _wipe()
    topics = _load_catalog()
    deadline = start_date + timedelta(days=PLAN_WEEKS * 7 - 1)
    settings = PlanSettings.objects.create(
        display_name=display_name or default_display_name(),
        start_date=start_date,
        deadline=deadline,
        daily_limit_minutes=daily_limit,
        is_demo=is_demo,
    )
    tracks = {t.slug: t for t in Track.objects.all()}
    rows: list[Task] = []
    carry: dict[str, deque[_Spec]] = {}

    def add(spec: _Spec, day: date) -> None:
        topic = topics.get(spec.topic_slug) if spec.topic_slug else None
        rows.append(
            Task(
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
        )

    for week in range(1, PLAN_WEEKS + 1):
        week_start = start_date + timedelta(days=7 * (week - 1))
        queues = _week_specs(week)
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
    optional = []
    for row in rows:
        if row.title in JAVA_COMPANIONS:
            slug, (kind, title, minutes, priority, links) = JAVA_COMPANIONS[row.title]
            optional.append(Task(topic=topics[slug], track=tracks["java"], is_optional=True, kind=kind,
                                 title=title, estimated_minutes=minutes, priority=priority, links=links,
                                 sequence=row.sequence, planned_date=row.planned_date, scheduled_date=row.planned_date))
    Task.all_objects.bulk_create([*rows, *optional], batch_size=200)
    return settings


def ensure_plan(today: date) -> PlanSettings:
    settings = PlanSettings.load()
    if settings is None:
        settings = build_plan(today)
    return settings


def start_fresh(today: date, *, daily_limit: int | None = None, display_name: str | None = None) -> PlanSettings:
    previous = PlanSettings.load()
    settings = build_plan(
        today,
        daily_limit=daily_limit or (previous.daily_limit_minutes if previous else DEFAULT_DAILY_LIMIT),
        display_name=display_name or (previous.display_name if previous else None),
    )
    scheduler.sync(today, force=True)
    return settings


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


def seed_demo(today: date, *, days_in: int = 21, seed: int = 7) -> PlanSettings:
    """A plan that started on a Monday about three weeks ago, with realistic history up to today."""
    from . import assessments  # local import avoids a cycle

    rng = random.Random(seed)
    start = today - timedelta(days=days_in + today.weekday())
    days_in = (today - start).days
    settings = build_plan(start, is_demo=True)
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


def month_titles() -> dict[int, tuple[str, str]]:
    return MONTHS


def week_theme(week: int) -> str:
    return WEEK_THEMES.get(week, "")

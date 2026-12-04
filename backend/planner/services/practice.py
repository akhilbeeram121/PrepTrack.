"""Interview practice: the question bank, daily assignments, weekly interview sets and the
other stack's optional lessons. All of it shares one catalog and one solved/notes record per
learner, and none of it counts toward the required daily budget or plan progress."""
from collections import OrderedDict
from datetime import date

from django.db import transaction

from ..data.curriculum import OPTIONAL_TOPICS, STACK_TOPICS, canonical_slug, stack_slug
from ..data.interview_bank import TOPIC_INFO, TRACK_LABELS
from ..data.topic_reading import BY_TOPIC
from ..models import PLAN_WEEKS, PlanSettings, PracticeRecord, Task
from ..serializers import task_dicts
from . import clock
from . import question_catalog as catalog

BLANK = {"solved": False, "solution": ""}
MAIN = "main"
OPTIONAL = "optional"


def _records(plan, keys=None, *, with_solution: bool = True) -> dict:
    """The learner's solved flags (and saved solutions) per question key.

    Solutions can be long, so filters and summaries that only need the solved flag pass
    ``with_solution=False`` and the bank fetches the text for the page it shows."""
    qs = PracticeRecord.objects.filter(plan=plan)
    if keys is not None:
        qs = qs.filter(question_key__in=keys)
    if not with_solution:
        return {key: {"solved": solved} for key, solved in qs.values_list("question_key", "solved")}
    return {key: {"solved": solved, "solution": text} for key, solved, text in qs.values_list("question_key", "solved", "solution")}


def bank(plan: PlanSettings, params: dict) -> dict:
    params = dict(params)
    # Links from the other stack's lessons open the matching topic of this learner's stack.
    if params.get("topic"):
        params["topic"] = stack_slug(canonical_slug(params["topic"]), plan.stack)
    if params.get("category") == TRACK_LABELS[plan.optional_stack]:
        params["category"] = TRACK_LABELS[plan.stack]
    result = catalog.query(_records(plan, with_solution=False), stack=plan.stack, **params)
    # Solution text only for the page shown (the solved flags above covered filtering and sorting).
    shown = _records(plan, [item["key"] for item in result["items"]])
    for item in result["items"]:
        item["solution"] = shown.get(item["key"], BLANK)["solution"]
    return {**result, "applied": {"topic": params.get("topic", ""), "category": params.get("category", "")}}


def _groups(plan, picked) -> tuple[list[dict], dict]:
    records = _records(plan, [item["key"] for _, _, items in picked for _, item in items])
    groups = [{"topic_slug": slug, "topic_name": name, "gfg_url": BY_TOPIC.get(slug),
               "questions": [{**item, **records.get(item["key"], BLANK), "pick": pick, "primary": item["topic_slug"] == slug}
                             for pick, item in items]}
              for slug, name, items in picked if items]
    questions = [q for g in groups for q in g["questions"]]
    return groups, {"total": len(questions), "solved": sum(1 for q in questions if q["solved"])}


def _daily(chosen: list[tuple[str, str]], offset: int, stack: str, avoid: frozenset[str] = frozenset()) -> list:
    """``avoid`` holds questions another group shows today; reused only if nothing else fits."""
    picked, used = {}, set()
    # Scarce topics pick first so a shared question cannot leave them empty.
    for slug, name in sorted(chosen, key=lambda t: catalog.pool_size(t[0], stack)):
        items = catalog.daily_picks(slug, offset, used | avoid, stack) or catalog.daily_picks(slug, offset, used, stack)
        used.update(item["key"] for _, item in items)
        picked[slug] = (slug, name, items)
    return [picked[slug] for slug, _ in chosen]


def _optional_lessons(plan: PlanSettings, day: date, offset: int) -> tuple[list[Task], str]:
    """The day's optional lessons as light rows (the picks are hydrated by the caller)."""
    optional = list(Task.all_objects.filter(is_optional=True).exclude(status=Task.Status.SKIPPED)
                    .select_related("topic").only("id", "planned_date", "sequence", "source_attempt", "topic", "topic__slug", "topic__name")
                    .order_by("planned_date", "sequence", "id"))
    picks = [t for t in optional if t.planned_date == day]
    reason = f"{TRACK_LABELS[plan.optional_stack]} lessons that match this plan day"
    lessons = [t for t in optional if t.source_attempt_id is None]
    if not picks and lessons:
        introduced = [t for t in lessons if t.planned_date <= day]
        picks = [introduced[offset % len(introduced)] if introduced else lessons[0]]
        reason = "Optional revisit of an earlier lesson" if introduced else "Preview of an upcoming optional lesson"
    return picks, reason


def day_work(plan: PlanSettings, day: date, tasks) -> dict:
    """Recomputed from the day's actual topics (including missed work when viewing history).
    Selections depend on the plan day, never on solved state."""
    base = {"optional_stack": plan.optional_stack, "optional_label": TRACK_LABELS[plan.optional_stack]}
    if not plan.start_date <= day <= plan.deadline:
        return {**base, "assignments": [], "assignment_stats": {"total": 0, "solved": 0}, "assignment_review": False,
                "optional_lessons": [], "optional_reason": "", "optional_assignments": [],
                "optional_assignment_stats": {"total": 0, "solved": 0}}
    topics = OrderedDict((t.topic.slug, t.topic.name) for t in tasks if t.topic and t.topic.slug in TOPIC_INFO)
    review = not topics
    if review:
        start, _ = plan.week_range(plan.week_of(day))
        # Weekly review, assessment and buffer days revisit topics introduced this week.
        recent = (Task.objects.filter(planned_date__range=(start, day), topic__isnull=False).select_related("topic")
                  .only("id", "topic", "topic__slug", "topic__name").order_by("-planned_date", "sequence"))
        for t in recent:
            if t.topic.slug in TOPIC_INFO:
                topics.setdefault(t.topic.slug, t.topic.name)
            if len(topics) == 2:
                break
    offset = (day - plan.start_date).days
    groups, stats = _groups(plan, _daily(list(topics.items())[:3], offset, plan.stack))
    lessons, reason = _optional_lessons(plan, day, offset)
    optional_topics = OrderedDict((t.topic.slug, t.topic.name) for t in lessons if t.topic and t.topic.slug in TOPIC_INFO)
    # The optional group prefers questions the main assignment does not already show today.
    shown = frozenset(q["key"] for g in groups for q in g["questions"])
    optional_groups, optional_stats = _groups(plan, _daily(list(optional_topics.items())[:2], offset, plan.optional_stack, shown))
    return {**base, "assignments": groups, "assignment_stats": stats, "assignment_review": review,
            "optional_lessons": task_dicts(lessons), "optional_reason": reason,
            "optional_assignments": optional_groups, "optional_assignment_stats": optional_stats}


def week_topics(week: int, stack: str = "python") -> list[tuple[str, str]]:
    return [(t["slug"], t["name"]) for t in STACK_TOPICS[stack] if t["week"] == week]


def optional_week_topics(plan: PlanSettings, week: int) -> list[tuple[str, str]]:
    return [(t["slug"], t["name"]) for t in OPTIONAL_TOPICS[plan.stack] if t["week"] == week]


def _picks(plan: PlanSettings, week: int, kind: str):
    main = catalog.weekly_picks(week_topics(week, plan.stack), stack=plan.stack)
    if kind != OPTIONAL:
        return main
    shown = frozenset(item["key"] for _, _, items in main for _, item in items)
    return catalog.weekly_picks(optional_week_topics(plan, week), stack=plan.optional_stack, exclude=shown)


def week_set(plan: PlanSettings, week: int, kind: str = MAIN) -> dict:
    """Weekly assignment type 2: previously asked and highly expected questions for the week's topics.
    The optional set covers the other stack's lessons of that week."""
    groups, stats = _groups(plan, _picks(plan, week, kind))
    return {**stats, "groups": groups, "kind": kind}


def week_summaries(plan: PlanSettings, kind: str = MAIN) -> dict[int, dict]:
    records = _records(plan, with_solution=False)
    summary = {}
    for week in range(1, PLAN_WEEKS + 1):
        keys = [item["key"] for _, _, items in _picks(plan, week, kind) for _, item in items]
        summary[week] = {"total": len(keys), "solved": sum(1 for k in keys if records.get(k, BLANK)["solved"])}
    return summary


def save_solution(plan: PlanSettings, key: str, values: dict) -> dict:
    item = catalog.get(key, plan.stack)
    record, _ = PracticeRecord.objects.update_or_create(plan=plan, question_key=key, defaults=values)
    return {**item, "solved": record.solved, "solution": record.solution}


@transaction.atomic
def set_optional_done(task: Task, done: bool, *, actual_minutes: int | None = None) -> Task:
    """Optional work never touches the required budget, schedule or history events."""
    task = Task.all_objects.select_for_update().get(pk=task.pk, is_optional=True)
    if done:
        if task.status != Task.Status.COMPLETED:
            task.completed_on = clock.today()
            task.completed_at = clock.now()
        task.status = Task.Status.COMPLETED
        task.actual_minutes = actual_minutes or task.actual_minutes or task.estimated_minutes
    else:
        task.status = Task.Status.PENDING
        task.completed_on = task.completed_at = task.actual_minutes = None
    task.save(update_fields=["status", "completed_on", "completed_at", "actual_minutes", "updated_at"])
    return task

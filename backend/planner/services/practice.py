"""Interview practice: the question bank, daily assignments, weekly interview sets and
optional Java lessons. All of it shares one catalog and one local solved/notes record,
and none of it counts toward the required daily budget or plan progress."""
from collections import OrderedDict
from datetime import date

from ..data.curriculum import TOPICS
from ..data.interview_bank import TOPIC_INFO
from ..data.topic_reading import BY_TOPIC
from ..models import PLAN_WEEKS, PlanSettings, PracticeRecord, Task
from . import question_catalog as catalog

BLANK = {"solved": False, "solution": ""}


def _records(plan, keys=None) -> dict:
    qs = PracticeRecord.objects.filter(plan=plan)
    if keys is not None:
        qs = qs.filter(question_key__in=keys)
    return {key: {"solved": solved, "solution": text} for key, solved, text in qs.values_list("question_key", "solved", "solution")}


def bank(plan: PlanSettings, params: dict) -> dict:
    return catalog.query(_records(plan), **params)


def _groups(plan, picked) -> tuple[list[dict], dict]:
    records = _records(plan, [item["key"] for _, _, items in picked for _, item in items])
    groups = [{"topic_slug": slug, "topic_name": name, "gfg_url": BY_TOPIC.get(slug),
               "questions": [{**item, **records.get(item["key"], BLANK), "pick": pick, "primary": item["topic_slug"] == slug}
                             for pick, item in items]}
              for slug, name, items in picked if items]
    questions = [q for g in groups for q in g["questions"]]
    return groups, {"total": len(questions), "solved": sum(1 for q in questions if q["solved"])}


def _optional_java(plan: PlanSettings, day: date, offset: int) -> tuple[list[dict], str]:
    java = list(Task.all_objects.filter(is_optional=True).select_related("topic").order_by("planned_date", "sequence", "id"))
    picks = [t for t in java if t.planned_date == day]
    reason = "Original Java & Spring Boot lesson for this plan day"
    if not picks and java:
        introduced = [t for t in java if t.planned_date <= day]
        picks = [introduced[offset % len(introduced)] if introduced else java[0]]
        reason = "Optional revisit of an earlier lesson" if introduced else "Preview of an upcoming optional lesson"
    lessons = [{"id": t.id, "title": t.title, "topic": t.topic.name if t.topic else "Java & Spring Boot",
                "topic_id": t.topic_id, "minutes": t.estimated_minutes, "planned_date": t.planned_date,
                "done": t.status == Task.Status.COMPLETED, "notes": t.notes, "links": t.links,
                "gfg_url": BY_TOPIC.get(t.topic.slug if t.topic else "", BY_TOPIC["java-fundamentals"])} for t in picks]
    return lessons, reason


def day_work(plan: PlanSettings, day: date, tasks) -> dict:
    """Recomputed from the day's actual topics (including missed work when viewing history).
    Selections depend on the plan day, never on solved state."""
    if not plan.start_date <= day <= plan.deadline:
        return {"assignments": [], "assignment_stats": {"total": 0, "solved": 0}, "assignment_review": False,
                "optional_java": [], "java_reason": ""}
    topics = OrderedDict((t.topic.slug, t.topic.name) for t in tasks if t.topic and t.topic.slug in TOPIC_INFO)
    review = not topics
    if review:
        start, _ = plan.week_range(plan.week_of(day))
        # Weekly review, assessment and buffer days revisit topics introduced this week.
        recent = Task.objects.filter(planned_date__range=(start, day), topic__isnull=False).select_related("topic").order_by("-planned_date", "sequence")
        for t in recent:
            if t.topic.slug in TOPIC_INFO:
                topics.setdefault(t.topic.slug, t.topic.name)
            if len(topics) == 2:
                break
    offset = (day - plan.start_date).days
    chosen = list(topics.items())[:3]
    used: set[str] = set()
    picked = {}
    # Scarce topics pick first so a shared question cannot leave them empty.
    for slug, name in sorted(chosen, key=lambda t: catalog.pool_size(t[0])):
        items = catalog.daily_picks(slug, offset, used)
        used.update(item["key"] for _, item in items)
        picked[slug] = (slug, name, items)
    groups, stats = _groups(plan, [picked[slug] for slug, _ in chosen])
    lessons, reason = _optional_java(plan, day, offset)
    return {"assignments": groups, "assignment_stats": stats, "assignment_review": review,
            "optional_java": lessons, "java_reason": reason}


def week_topics(week: int) -> list[tuple[str, str]]:
    return [(t["slug"], t["name"]) for t in TOPICS if t["week"] == week]


def week_set(plan: PlanSettings, week: int) -> dict:
    """Weekly assignment type 2: previously asked and highly expected questions for the week's topics."""
    groups, stats = _groups(plan, catalog.weekly_picks(week_topics(week)))
    return {**stats, "groups": groups}


def week_summaries(plan: PlanSettings) -> dict[int, dict]:
    records = _records(plan)
    summary = {}
    for week in range(1, PLAN_WEEKS + 1):
        keys = [item["key"] for _, _, items in catalog.weekly_picks(week_topics(week)) for _, item in items]
        summary[week] = {"total": len(keys), "solved": sum(1 for k in keys if records.get(k, BLANK)["solved"])}
    return summary


def save_solution(plan: PlanSettings, key: str, values: dict) -> dict:
    item = catalog.get(key)
    record, _ = PracticeRecord.objects.update_or_create(plan=plan, question_key=key, defaults=values)
    return {**item, "solved": record.solved, "solution": record.solution}

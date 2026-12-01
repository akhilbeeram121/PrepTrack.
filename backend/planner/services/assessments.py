"""Weekly assessments built locally from the question bank (no paid AI APIs)."""

from __future__ import annotations

import random
from collections import defaultdict
from datetime import date, datetime, timedelta

from django.db import transaction

from ..data.curriculum import WEEKLY_MOCK_LINKS, WEEK_THEMES
from ..models import PLAN_WEEKS, Assessment, AssessmentAttempt, PlanSettings, Question, Task, Topic
from . import scheduler
from .clock import now as clock_now

QUIZ_SIZE = 10
WEAK_THRESHOLD = 60  # percent; below this a topic is "weak"
REVIEW_THRESHOLD = 80  # percent; below this a topic "needs review"


def week_status(settings: PlanSettings, week: int, today: date, attempted: bool) -> str:
    start, _ = settings.week_range(week)
    if start > today:
        return "locked"
    return "completed" if attempted else "open"


def covered_topics(settings: PlanSettings, week: int) -> list[Topic]:
    start, end = settings.week_range(week)
    planned = Task.objects.filter(planned_date__range=(start, end), topic__isnull=False).values_list("topic_id", flat=True)
    studied = Task.objects.filter(completed_on__range=(start, end), topic__isnull=False).values_list("topic_id", flat=True)
    ids = set(planned) | set(studied)
    return list(Topic.objects.filter(id__in=ids).exclude(track__slug="java").select_related("track").order_by("order"))


def generate(settings: PlanSettings, week: int) -> Assessment:
    """(Re)generate the quiz for ``week``: questions are spread across the week's topics,
    topped up with earlier topics of the same tracks for spaced repetition."""
    existing = Assessment.objects.filter(week=week).first()
    generation = existing.generation + 1 if existing else 1
    rng = random.Random(f"preptrack-week{week}-gen{generation}")
    topics = covered_topics(settings, week)
    topic_ids = [t.id for t in topics]

    bank: dict[int, list[Question]] = defaultdict(list)
    for question in Question.objects.filter(topic_id__in=topic_ids):
        bank[question.topic_id].append(question)
    for questions in bank.values():
        rng.shuffle(questions)

    picks: list[Question] = []
    active = [tid for tid in topic_ids if bank.get(tid)]
    rng.shuffle(active)
    while len(picks) < QUIZ_SIZE and active:
        for tid in list(active):
            if len(picks) >= QUIZ_SIZE:
                break
            picks.append(bank[tid].pop())
            if not bank[tid]:
                active.remove(tid)

    if len(picks) < QUIZ_SIZE:
        track_ids = {t.track_id for t in topics}
        max_order = max((t.order for t in topics), default=10**6)
        earlier = list(
            Question.objects.filter(topic__order__lt=max_order, **({"topic__track_id__in": track_ids} if track_ids else {}))
            .exclude(id__in=[q.id for q in picks])
            .select_related("topic")
        )
        recent_topics = sorted({q.topic.order for q in earlier}, reverse=True)[:8]
        earlier = [q for q in earlier if q.topic.order in recent_topics]
        rng.shuffle(earlier)
        picks.extend(earlier[: QUIZ_SIZE - len(picks)])
    if len(picks) < QUIZ_SIZE:
        rest = list(Question.objects.exclude(topic__track__slug="java").exclude(id__in=[q.id for q in picks]))
        rng.shuffle(rest)
        picks.extend(rest[: QUIZ_SIZE - len(picks)])
    rng.shuffle(picks)

    start, end = settings.week_range(week)
    assessment, _ = Assessment.objects.update_or_create(
        week=week,
        defaults={
            "title": f"Week {week}: {WEEK_THEMES.get(week, 'Weekly assessment')}",
            "start_date": start,
            "end_date": end,
            "question_ids": [q.id for q in picks],
            "generation": generation,
            "generated_at": clock_now(),
        },
    )
    assessment.topics.set(set(topic_ids) | {q.topic_id for q in picks})
    return assessment


def get_or_generate(settings: PlanSettings, week: int) -> Assessment:
    if not 1 <= week <= PLAN_WEEKS:
        raise scheduler.SchedulerError("There is no such week in your plan.")
    existing = Assessment.objects.filter(week=week).first()
    # A saved pre-upgrade quiz may still contain Java. Attempts retain their own question IDs.
    if existing and not Question.objects.filter(id__in=existing.question_ids, topic__track__slug="java").exists():
        return existing
    return generate(settings, week)


def mock_links(topics: list[Topic]) -> list[dict]:
    seen: set[str] = set()
    links: list[dict] = []
    for topic in topics:
        for item in list(topic.practice_links or []):
            url = item.get("url")
            if not url or url in seen:
                continue
            seen.add(url)
            links.append({**item, "topic": topic.name, "track": topic.track.slug})
    for item in WEEKLY_MOCK_LINKS:
        if item["url"] not in seen:
            seen.add(item["url"])
            links.append({**item, "topic": "All topics", "track": None})
    return links


def _revision_tasks(settings: PlanSettings, attempt: AssessmentAttempt, weak_ids: list[int], missed: dict[int, list[str]], today: date) -> list[Task]:
    created: list[Task] = []
    week = attempt.assessment.week
    planned = min(today + timedelta(days=1), settings.deadline)
    percent_by_topic = {b["topic_id"]: b["percent"] for b in attempt.topic_breakdown}
    for topic in Topic.objects.filter(id__in=weak_ids).exclude(track__slug="java").select_related("track").order_by("order"):
        already = Task.objects.filter(topic=topic, source_attempt__isnull=False, status=Task.Status.PENDING).exists()
        if already:
            continue
        concepts = "\n".join(f"• {prompt}" for prompt in missed.get(topic.id, [])[:4])
        description = (
            f"You scored {percent_by_topic.get(topic.id, 0)}% on {topic.name} in the Week {week} quiz. "
            f"Revisit these concepts, then explain each one out loud:\n{concepts}"
        )
        links = list(topic.resources or [])[:2] + list(topic.practice_links or [])[:2]
        created.append(
            scheduler.create_task(
                today,
                title=f"Revise {topic.name}: fix weak spots from the Week {week} quiz",
                estimated_minutes=45,
                priority=Task.Priority.HIGH,
                planned_date=planned,
                topic=topic,
                description=description,
                kind=Task.Kind.REVISE,
                links=links,
                source_attempt=attempt,
                is_custom=False,
                run_replan=False,
            )
        )
        if topic.track.slug == "dsa":
            problems = [
                link
                for task in topic.tasks.filter(kind=Task.Kind.PRACTICE).order_by("sequence")
                for link in task.links
                if link.get("difficulty")
            ][:2]
            if problems:
                created.append(
                    scheduler.create_task(
                        today,
                        title=f"Re-solve 2 {topic.name} problems without notes",
                        estimated_minutes=45,
                        priority=Task.Priority.MEDIUM,
                        planned_date=planned,
                        topic=topic,
                        description="Timed: 20 minutes each, then compare with your earlier solution.",
                        kind=Task.Kind.REVISE,
                        links=problems,
                        source_attempt=attempt,
                        is_custom=False,
                        run_replan=False,
                    )
                )
    if created:
        scheduler.replan(today, settings, note="Revision tasks from your quiz")
    return created


def submit(
    settings: PlanSettings,
    week: int,
    answers: dict,
    *,
    duration_seconds: int,
    today: date,
    when: datetime | None = None,
) -> AssessmentAttempt:
    with scheduler.lock(), transaction.atomic():
        start, _ = settings.week_range(week)
        if start > today:
            raise scheduler.SchedulerError(f"This assessment unlocks on {start:%b %d}.")
        assessment = get_or_generate(settings, week)
        questions = {
            q.id: q for q in Question.objects.filter(id__in=assessment.question_ids).select_related("topic__track")
        }
        breakdown: dict[int, dict] = {}
        missed: dict[int, list[str]] = defaultdict(list)
        clean: dict[str, int | None] = {}
        correct = total = 0
        for qid in assessment.question_ids:
            question = questions.get(qid)
            if question is None:
                continue
            raw = answers.get(str(qid), answers.get(qid))
            chosen = raw if isinstance(raw, int) and not isinstance(raw, bool) and 0 <= raw < len(question.options) else None
            clean[str(qid)] = chosen
            is_correct = chosen == question.answer_index
            total += 1
            correct += int(is_correct)
            entry = breakdown.setdefault(
                question.topic_id,
                {
                    "topic_id": question.topic_id,
                    "topic_name": question.topic.name,
                    "track": question.topic.track.slug,
                    "correct": 0,
                    "total": 0,
                },
            )
            entry["total"] += 1
            entry["correct"] += int(is_correct)
            if not is_correct:
                missed[question.topic_id].append(question.prompt)
        for entry in breakdown.values():
            entry["percent"] = round(100 * entry["correct"] / entry["total"])
        weak = [tid for tid, entry in breakdown.items() if entry["percent"] < WEAK_THRESHOLD]
        attempt = AssessmentAttempt.objects.create(
            assessment=assessment,
            question_ids=list(assessment.question_ids),
            answers=clean,
            correct_count=correct,
            total_count=total,
            score_percent=round(100 * correct / total, 1) if total else 0.0,
            topic_breakdown=sorted(breakdown.values(), key=lambda e: e["percent"]),
            weak_topic_ids=weak,
            duration_seconds=max(0, int(duration_seconds)),
            submitted_at=when or clock_now(),
            submitted_on=today,
        )
        task = Task.objects.filter(kind=Task.Kind.ASSESSMENT, assessment_week=week, status=Task.Status.PENDING).first()
        if task is not None:
            minutes = round(duration_seconds / 60) if duration_seconds else None
            scheduler.complete_task(today, task, actual_minutes=max(5, minutes) if minutes else None, when=attempt.submitted_at)
        _revision_tasks(settings, attempt, weak, missed, today)
        return attempt


def attempt_results(attempt: AssessmentAttempt) -> list[dict]:
    questions = {
        q.id: q for q in Question.objects.filter(id__in=attempt.question_ids).select_related("topic__track")
    }
    results = []
    for qid in attempt.question_ids:
        question = questions.get(qid)
        if question is None:
            continue
        chosen = attempt.answers.get(str(qid))
        results.append(
            {
                "question_id": qid,
                "prompt": question.prompt,
                "options": question.options,
                "chosen_index": chosen,
                "correct_index": question.answer_index,
                "is_correct": chosen == question.answer_index,
                "explanation": question.explanation,
                "topic_id": question.topic_id,
                "topic_name": question.topic.name,
                "track": question.topic.track.slug,
            }
        )
    return results


def topic_accuracy() -> dict[int, dict]:
    """Accuracy per topic using the latest attempt of each weekly assessment."""
    latest: dict[int, AssessmentAttempt] = {}
    for attempt in AssessmentAttempt.objects.select_related("assessment").order_by("submitted_at", "id"):
        latest[attempt.assessment_id] = attempt
    totals: dict[int, list[int]] = defaultdict(lambda: [0, 0])
    for attempt in latest.values():
        for entry in attempt.topic_breakdown:
            totals[entry["topic_id"]][0] += entry["correct"]
            totals[entry["topic_id"]][1] += entry["total"]
    return {
        tid: {"correct": c, "total": t, "percent": round(100 * c / t) if t else None}
        for tid, (c, t) in totals.items()
    }

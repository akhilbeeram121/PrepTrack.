"""Keeps the shared catalog (tracks, topics and weekly quiz questions) in step with the code.

The catalog is shared by every learner, so it is upserted in place (stable IDs) and only
re-synced when the curriculum fingerprint changes.
"""
from __future__ import annotations

import hashlib
import json

from django.db import IntegrityError, transaction

from ..data.curriculum import ALL_TOPICS, ALL_TRACKS, TRACK_ORDER, month_of_week
from ..data.questions import QUESTIONS
from ..models import CatalogVersion, Question, Topic, Track

TRACK_FIELDS = ("name", "short_name", "description", "color", "icon")


def _fingerprint() -> str:
    topics = [(t["slug"], t["track"], t["name"], t["summary"], t["week"], t["importance"], t["resources"], t["practice"]) for t in ALL_TOPICS]
    payload = json.dumps([ALL_TRACKS, TRACK_ORDER, topics, QUESTIONS], sort_keys=True, default=str)
    return hashlib.sha256(payload.encode()).hexdigest()


VERSION = _fingerprint()
_checked = False  # this process already saw the catalog at VERSION


def _ensure_version() -> None:
    global _checked
    if not CatalogVersion.objects.filter(key="catalog", version=VERSION).exists():
        try:
            _sync()
        except IntegrityError:
            # Another process created the catalog at the same moment; use its result.
            if not CatalogVersion.objects.filter(key="catalog", version=VERSION).exists():
                raise
    _checked = True


def ensure_catalog() -> dict[str, Topic]:
    _ensure_version()
    return {t.slug: t for t in Topic.objects.select_related("track")}


def ensure_current() -> None:
    """Upgrade the catalog of existing plans after a curriculum change (one query per process)."""
    if not _checked:
        _ensure_version()


@transaction.atomic
def _sync() -> None:
    marker, _ = CatalogVersion.objects.select_for_update().get_or_create(key="catalog", defaults={"version": ""})
    if marker.version == VERSION:
        return
    tracks = {}
    for spec in ALL_TRACKS:
        tracks[spec["slug"]], _ = Track.objects.update_or_create(
            slug=spec["slug"], defaults={**{f: spec[f] for f in TRACK_FIELDS}, "order": TRACK_ORDER[spec["slug"]]}
        )
    topics = {}
    for order, spec in enumerate(ALL_TOPICS):
        topics[spec["slug"]], _ = Topic.objects.update_or_create(
            slug=spec["slug"],
            defaults={
                "track": tracks[spec["track"]],
                "name": spec["name"],
                "summary": spec["summary"],
                "week": spec["week"],
                "month": month_of_week(spec["week"]),
                "order": order,
                "importance": spec["importance"],
                "resources": spec["resources"],
                "practice_links": spec["practice"],
            },
        )
    existing = {(q.topic_id, q.prompt): q for q in Question.objects.all()}
    keep, create, update = set(), [], []
    for slug, items in QUESTIONS.items():
        topic = topics.get(slug)
        if topic is None:
            continue
        difficulty = Question.Difficulty.EASY if topic.week <= 4 else Question.Difficulty.MEDIUM
        for prompt, options, answer, explanation in items:
            key = (topic.id, prompt)
            keep.add(key)
            question = existing.get(key)
            if question is None:
                create.append(Question(topic=topic, prompt=prompt, options=options, answer_index=answer,
                                       explanation=explanation, difficulty=difficulty))
            elif (question.options, question.answer_index, question.explanation, question.difficulty) != (options, answer, explanation, difficulty):
                question.options, question.answer_index, question.explanation, question.difficulty = options, answer, explanation, difficulty
                update.append(question)
    Question.objects.bulk_create(create, batch_size=200)
    if update:
        Question.objects.bulk_update(update, ["options", "answer_index", "explanation", "difficulty"], batch_size=200)
    stale = [q.id for key, q in existing.items() if key not in keep]
    if stale:
        Question.objects.filter(id__in=stale).delete()
    marker.version = VERSION
    marker.save(update_fields=["version", "updated_at"])

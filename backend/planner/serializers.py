from __future__ import annotations

from rest_framework import serializers

from .models import (
    MAX_DAILY_LIMIT,
    MAX_EXTENDED_DAY_MINUTES,
    MIN_DAILY_LIMIT,
    AssessmentAttempt,
    PlanSettings,
    Task,
    TaskEvent,
    Topic,
    Track,
)

# ----------------------------------------------------------------------------- output


def track_dict(track: Track | None) -> dict | None:
    if track is None:
        return None
    return {
        "slug": track.slug,
        "name": track.name,
        "short_name": track.short_name,
        "color": track.color,
        "icon": track.icon,
        "description": track.description,
    }


def topic_brief(topic: Topic | None) -> dict | None:
    if topic is None:
        return None
    from .data.topic_reading import BY_TOPIC
    from .data.videos import for_topic
    return {"id": topic.id, "slug": topic.slug, "name": topic.name, "week": topic.week, "month": topic.month,
            "gfg_url": BY_TOPIC.get(topic.slug), "videos": for_topic(topic.slug)}


def task_dict(task: Task) -> dict:
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "kind": task.kind,
        "kind_label": task.get_kind_display(),
        "estimated_minutes": task.estimated_minutes,
        "actual_minutes": task.actual_minutes,
        "priority": task.priority,
        "priority_label": task.get_priority_display(),
        "status": task.status,
        "planned_date": task.planned_date,
        "scheduled_date": task.scheduled_date,
        "completed_on": task.completed_on,
        "completed_at": task.completed_at,
        "pinned": task.pinned,
        "not_before": task.not_before,
        "missed_count": task.missed_count,
        "reschedule_count": task.reschedule_count,
        "is_custom": task.is_custom,
        "optional": task.is_optional,
        "is_revision": task.source_attempt_id is not None,
        "assessment_week": task.assessment_week,
        "links": task.links or [],
        "notes": task.notes,
        "topic": topic_brief(task.topic),
        "track": track_dict(task.track),
    }


# The joined topic's text and JSON, which task_dict never shows (topic_brief has the rest).
TOPIC_TEXT_ON_TASK = ("topic__summary", "topic__resources", "topic__practice_links")


def hydrate(tasks) -> dict[int, dict]:
    """Full task dicts for a small subset of tasks, keyed by id, with one query.

    Analytics work on light task rows (a handful of scalar columns, see ``analytics.LIGHT_FIELDS``).
    The few tasks a page lists in full are loaded here with their topic and track instead of
    fetching every column of every task. Accepts task instances or ids.
    """
    ids = list(dict.fromkeys(t if isinstance(t, int) else t.id for t in tasks))
    if not ids:
        return {}
    rows = Task.all_objects.select_related("topic", "track").defer(*TOPIC_TEXT_ON_TASK).filter(id__in=ids)
    return {t.id: task_dict(t) for t in rows}


def task_dicts(tasks) -> list[dict]:
    """``task_dict`` for each task, in the given order, with one query (see ``hydrate``)."""
    full = hydrate(tasks)
    return [full[i] for i in (t if isinstance(t, int) else t.id for t in tasks) if i in full]


def event_dict(event: TaskEvent) -> dict:
    task = event.task
    return {
        "id": event.id,
        "type": event.type,
        "type_label": event.get_type_display(),
        "from_date": event.from_date,
        "to_date": event.to_date,
        "occurred_on": event.occurred_on,
        "created_at": event.created_at,
        "note": event.note,
        "task": {
            "id": task.id,
            "title": task.title,
            "estimated_minutes": task.estimated_minutes,
            "priority": task.priority,
            "track": track_dict(task.track),
        },
    }


def attempt_summary(attempt: AssessmentAttempt) -> dict:
    weak = [e for e in attempt.topic_breakdown if e["topic_id"] in set(attempt.weak_topic_ids)]
    return {
        "id": attempt.id,
        "week": attempt.assessment.week,
        "kind": attempt.assessment.kind,
        "score_percent": attempt.score_percent,
        "correct_count": attempt.correct_count,
        "total_count": attempt.total_count,
        "duration_seconds": attempt.duration_seconds,
        "submitted_at": attempt.submitted_at,
        "submitted_on": attempt.submitted_on,
        "topic_breakdown": attempt.topic_breakdown,
        "weak_topics": weak,
    }


# ----------------------------------------------------------------------------- input


class TaskCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, trim_whitespace=True)
    description = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")
    estimated_minutes = serializers.IntegerField(min_value=5, max_value=180)
    priority = serializers.ChoiceField(choices=Task.Priority.choices, default=Task.Priority.MEDIUM)
    planned_date = serializers.DateField(required=False)
    track = serializers.SlugRelatedField(slug_field="slug", queryset=Track.objects.all(), required=False, allow_null=True)
    topic = serializers.PrimaryKeyRelatedField(queryset=Topic.objects.all(), required=False, allow_null=True)

    def __init__(self, *args, optional_stack: str = "java", **kwargs):
        super().__init__(*args, **kwargs)
        # Custom tasks belong to the learner's own tracks; the other stack stays optional.
        self.fields["track"].queryset = Track.objects.exclude(slug=optional_stack)
        self.fields["topic"].queryset = Topic.objects.exclude(track__slug=optional_stack)


class TaskUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, required=False, trim_whitespace=True)
    description = serializers.CharField(max_length=2000, required=False, allow_blank=True)
    notes = serializers.CharField(max_length=4000, required=False, allow_blank=True)
    estimated_minutes = serializers.IntegerField(min_value=5, max_value=180, required=False)
    actual_minutes = serializers.IntegerField(min_value=1, max_value=600, required=False)
    priority = serializers.ChoiceField(choices=Task.Priority.choices, required=False)


class CompleteSerializer(serializers.Serializer):
    actual_minutes = serializers.IntegerField(min_value=1, max_value=600, required=False, allow_null=True)


class MoveSerializer(serializers.Serializer):
    date = serializers.DateField()
    extend = serializers.BooleanField(required=False, default=False)


class BudgetSerializer(serializers.Serializer):
    minutes = serializers.IntegerField(min_value=0, max_value=MAX_EXTENDED_DAY_MINUTES)


class ExtendSerializer(serializers.Serializer):
    extra_minutes = serializers.IntegerField(min_value=5, max_value=MAX_EXTENDED_DAY_MINUTES)
    pull = serializers.BooleanField(required=False, default=True)


class SettingsUpdateSerializer(serializers.Serializer):
    display_name = serializers.CharField(max_length=60, required=False, trim_whitespace=True)
    daily_limit_minutes = serializers.IntegerField(min_value=MIN_DAILY_LIMIT, max_value=MAX_DAILY_LIMIT, required=False)
    deadline = serializers.DateField(required=False)
    timezone = serializers.CharField(max_length=64, required=False)

    def validate_timezone(self, value: str) -> str:
        from .services.planning import valid_timezone

        if not valid_timezone(value):
            raise serializers.ValidationError("Pick a time zone from the list.")
        return value


class ResetSerializer(serializers.Serializer):
    mode = serializers.ChoiceField(choices=["fresh", "demo"])
    confirm = serializers.CharField()
    stack = serializers.ChoiceField(choices=PlanSettings.Stack.choices, required=False)

    def validate_confirm(self, value: str) -> str:
        if value.strip().upper() != "RESET":
            raise serializers.ValidationError('Type "RESET" to confirm.')
        return value


class OnboardingSerializer(serializers.Serializer):
    stack = serializers.ChoiceField(choices=PlanSettings.Stack.choices)
    daily_limit_minutes = serializers.IntegerField(min_value=MIN_DAILY_LIMIT, max_value=MAX_DAILY_LIMIT, required=False)
    display_name = serializers.CharField(max_length=60, required=False, trim_whitespace=True, allow_blank=True)
    timezone = serializers.CharField(max_length=64, required=False, allow_blank=True)
    demo = serializers.BooleanField(required=False, default=False)


class SubmitSerializer(serializers.Serializer):
    answers = serializers.DictField(child=serializers.IntegerField(min_value=0, max_value=9, allow_null=True), allow_empty=True)
    duration_seconds = serializers.IntegerField(min_value=0, max_value=6 * 3600, required=False, default=0)

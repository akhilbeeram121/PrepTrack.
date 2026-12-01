from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response

from .data.interview_bank import COMPANIES, TOPIC_INFO, TRACK_LABELS
from .models import Task
from .services import clock, planning, practice
from .services import question_catalog as catalog


class BankQuery(serializers.Serializer):
    company = serializers.ChoiceField(choices=COMPANIES, required=False, allow_blank=True, default="")
    topic = serializers.ChoiceField(choices=sorted(TOPIC_INFO), required=False, allow_blank=True, default="")
    category = serializers.ChoiceField(choices=list(TRACK_LABELS.values()), required=False, allow_blank=True, default="")
    difficulty = serializers.ChoiceField(choices=catalog.DIFFICULTIES, required=False, allow_blank=True, default="")
    status = serializers.ChoiceField(choices=("solved", "unsolved"), required=False, allow_blank=True, default="")
    origin = serializers.ChoiceField(choices=("report", "tagged"), required=False, allow_blank=True, default="")
    free = serializers.BooleanField(required=False, default=False)
    q = serializers.CharField(required=False, allow_blank=True, max_length=80, default="")
    sort = serializers.ChoiceField(choices=catalog.SORTS, required=False, default="company")
    page = serializers.IntegerField(required=False, min_value=1, max_value=10000, default=1)
    page_size = serializers.IntegerField(required=False, min_value=5, max_value=100, default=40)


class SolutionInput(serializers.Serializer):
    solved = serializers.BooleanField(required=False)
    solution = serializers.CharField(required=False, allow_blank=True, trim_whitespace=False, max_length=16000)


class OptionalInput(serializers.Serializer):
    done = serializers.BooleanField()


def _private(data):
    return Response(data, headers={"Cache-Control": "no-store"})


@api_view(['GET'])
def bank(request):
    params = BankQuery(data=request.query_params)
    params.is_valid(raise_exception=True)
    return _private(practice.bank(planning.ensure_plan(clock.today()), params.validated_data))


@api_view(['PATCH'])
def solution(request, key):
    if catalog.get(key) is None:
        raise NotFound('Unknown practice question.')
    payload = SolutionInput(data=request.data)
    payload.is_valid(raise_exception=True)
    if not payload.validated_data:
        raise ValidationError('Send a solution or a solved state.')
    plan = planning.ensure_plan(clock.today())
    return _private(practice.save_solution(plan, key, payload.validated_data))


@api_view(['PATCH'])
@transaction.atomic
def optional_lesson(request, task_id):
    payload = OptionalInput(data=request.data)
    payload.is_valid(raise_exception=True)
    task = get_object_or_404(Task.all_objects, id=task_id, is_optional=True)
    done = payload.validated_data['done']
    if done != (task.status == Task.Status.COMPLETED):
        # Never call the required-work scheduler or emit a required-work event here.
        task.status = Task.Status.COMPLETED if done else Task.Status.PENDING
        task.completed_on = clock.today() if done else None
        task.completed_at = clock.now() if done else None
        task.actual_minutes = task.estimated_minutes if done else None
        task.save(update_fields=['status', 'completed_on', 'completed_at', 'actual_minutes', 'updated_at'])
    return Response({'id': task.id, 'done': done})

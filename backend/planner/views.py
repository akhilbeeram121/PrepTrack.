from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings as django_settings
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from django.utils import timezone as dj_timezone
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import (
    MAX_DAILY_LIMIT,
    MAX_EXTENDED_DAY_MINUTES,
    MIN_DAILY_LIMIT,
    PLAN_WEEKS,
    Assessment,
    AssessmentAttempt,
    PlanSettings,
    Question,
    Task,
    Topic,
    Track,
)
from .serializers import (
    TOPIC_TEXT_ON_TASK,
    BudgetSerializer,
    CompleteSerializer,
    ExtendSerializer,
    MoveSerializer,
    OnboardingSerializer,
    ResetSerializer,
    SettingsUpdateSerializer,
    SubmitSerializer,
    TaskCreateSerializer,
    TaskUpdateSerializer,
    attempt_summary,
    task_dict,
    track_dict,
)
from . import access, tenancy
from .models import Account
from .services import analytics, assessments, clock, planning, practice, scheduler
from .throttles import OnboardingThrottle

MAIN = assessments.MAIN
OPTIONAL = assessments.OPTIONAL
STACKS = [{"id": value, "label": label} for value, label in PlanSettings.Stack.choices]
OPTIONAL_ONLY = "Optional lessons stay on their plan day and never change your schedule. Mark them done whenever you like."


def _context() -> tuple[PlanSettings, date]:
    """The learner's plan (409 until they choose a stack) with today's auto-reschedule done."""
    plan = planning.current_plan()
    today = clock.today()
    if scheduler.sync(today, settings=plan).ran:
        plan.last_synced_on = today  # the only plan field the daily close changes
    return plan, today


def _parse_day(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValidationError({"date": "Use the YYYY-MM-DD format."}) from exc


def _validated(serializer_class, data, **kwargs):
    serializer = serializer_class(data=data, **kwargs)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def _task(task_id: int, *, required: bool = False) -> Task:
    task = get_object_or_404(Task.all_objects.select_related("topic", "track"), id=task_id)
    if required and task.is_optional:
        raise scheduler.SchedulerError(OPTIONAL_ONLY, code="optional_task")
    return task


def _fresh(task: Task) -> dict:
    return task_dict(Task.all_objects.select_related("topic", "track").get(id=task.id))


# --------------------------------------------------------------------------- app shell


def spa_index(request):
    index = django_settings.FRONTEND_DIST / "index.html"
    if not index.exists():
        return HttpResponse(
            "<h1>PrepTrack frontend is not built yet</h1><p>Run <code>./start.sh</code> from the project folder.</p>",
            status=503,
        )
    response = HttpResponse(index.read_text(encoding="utf-8"), content_type="text/html; charset=utf-8")
    response["Cache-Control"] = "no-cache"
    return response


def _account(request) -> dict:
    user = request.user
    account = Account.objects.filter(user=user).only("username").first()
    return {
        "mode": django_settings.PREPTRACK_AUTH,
        "username": account.username if account else None,
        "email": None if account else (user.email or None),
        "access": access.status(user),
    }


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health(request):
    """Public liveness check for the hosting platform. Touches the database so a broken
    connection shows up here instead of on a learner's first page."""
    from django.db import connection

    try:
        with connection.cursor() as cursor:
            cursor.execute("select 1")
    except Exception:  # noqa: BLE001
        return Response({"status": "degraded", "database": "unreachable"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    return Response({"status": "ok"})


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def auth_config(request):
    """Public: how the web app signs in. The anon key is Supabase's public browser key."""
    supabase = django_settings.PREPTRACK_AUTH == "supabase"
    return Response({
        "mode": django_settings.PREPTRACK_AUTH,
        "supabase_url": django_settings.SUPABASE_URL if supabase else None,
        "supabase_anon_key": django_settings.SUPABASE_ANON_KEY if supabase else None,
        "login_domain": django_settings.PREPTRACK_LOGIN_DOMAIN if supabase else None,
    })


@api_view(["GET"])
def meta(request):
    base = {
        "app": {"name": "PrepTrack.", "tagline": "FAANG-targeted SDE interview preparation planner"},
        "account": _account(request),
        "stacks": STACKS,
        "limits": {
            "min_daily": MIN_DAILY_LIMIT,
            "max_daily": MAX_DAILY_LIMIT,
            "max_extended_day": MAX_EXTENDED_DAY_MINUTES,
        },
    }
    if django_settings.PREPTRACK_AUTH == "local":
        base["csrf_token"] = get_token(request._request)
    try:
        settings, today = _context()
    except planning.OnboardingRequired:
        return Response({**base, "needs_onboarding": True, "today": clock.today(), "plan": None,
                         "tracks": [], "optional_tracks": []})
    tracks = list(Track.objects.all())
    return Response(
        {
            **base,
            "needs_onboarding": False,
            "today": today,
            "plan": analytics.plan_info(settings, today),
            "tracks": [track_dict(t) for t in tracks if t.slug != settings.optional_stack],
            "optional_tracks": [track_dict(t) for t in tracks if t.slug == settings.optional_stack],
        }
    )


@api_view(["POST"])
@throttle_classes([OnboardingThrottle])
def onboarding(request):
    """Start the journey: the chosen stack is fixed until the learner starts fresh."""
    data = _validated(OnboardingSerializer, request.data)
    if PlanSettings.load() is not None:
        return Response({"detail": "Your plan is already running. To switch stacks, use Settings → Start fresh."},
                        status=status.HTTP_409_CONFLICT)
    zone = planning.valid_timezone(data.get("timezone")) or django_settings.TIME_ZONE
    today = dj_timezone.localdate(timezone=ZoneInfo(zone))
    with scheduler.lock():
        if data["demo"]:
            plan = planning.seed_demo(today, user=request.user, stack=data["stack"], timezone=zone,
                                      display_name=data.get("display_name") or None)
        else:
            plan = planning.start_fresh(today, user=request.user, stack=data["stack"], timezone=zone,
                                        daily_limit=data.get("daily_limit_minutes"),
                                        display_name=data.get("display_name") or None)
    return Response(_settings_payload(plan, clock.today()), status=status.HTTP_201_CREATED)



@api_view(["GET"])
def dashboard(request):
    settings, today = _context()
    return Response(analytics.dashboard(settings, today))


@api_view(["GET"])
def today_summary(request):
    """Today's budget line and streak for the app's top bar: about 1 KB instead of the dashboard."""
    settings, today = _context()
    return Response({"today": today, **analytics.today_summary(settings, today)})


@api_view(["GET"])
def day(request, day: str):
    settings, today = _context()
    return Response(analytics.day_detail(settings, _parse_day(day), today))


# --------------------------------------------------------------------------- tasks


@api_view(["GET", "POST"])
def tasks(request):
    settings, today = _context()
    if request.method == "POST":
        data = _validated(TaskCreateSerializer, request.data, optional_stack=settings.optional_stack)
        task = scheduler.create_task(
            today,
            title=data["title"],
            description=data.get("description", ""),
            estimated_minutes=data["estimated_minutes"],
            priority=data["priority"],
            planned_date=data.get("planned_date") or today,
            track=data.get("track"),
            topic=data.get("topic"),
        )
        return Response(_fresh(task), status=status.HTTP_201_CREATED)

    qs = Task.objects.select_related("topic", "track")
    params = request.query_params
    if params.get("date"):
        qs = qs.filter(scheduled_date=_parse_day(params["date"]))
    if params.get("start"):
        qs = qs.filter(scheduled_date__gte=_parse_day(params["start"]))
    if params.get("end"):
        qs = qs.filter(scheduled_date__lte=_parse_day(params["end"]))
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    if params.get("track"):
        qs = qs.filter(track__slug=params["track"])
    if params.get("topic"):
        qs = qs.filter(topic_id=params["topic"])
    if params.get("q"):
        qs = qs.filter(title__icontains=params["q"][:100])
    if params.get("overflow") == "1":
        qs = qs.filter(status=Task.Status.PENDING, scheduled_date__isnull=True)
    return Response([task_dict(t) for t in qs.order_by("scheduled_date", "sequence", "id")[:500]])


@api_view(["GET", "PATCH", "DELETE"])
def task_detail(request, task_id: int):
    settings, today = _context()
    task = _task(task_id)
    if request.method == "GET":
        events = task.events.all()[:30]
        from .serializers import event_dict

        return Response({**task_dict(task), "events": [event_dict(e) for e in events]})
    if request.method == "DELETE":
        if not (task.is_custom or task.source_attempt_id):
            return Response(
                {"detail": "Plan tasks can't be deleted. Skip them instead."}, status=status.HTTP_400_BAD_REQUEST
            )
        with scheduler.lock():
            task.delete()
            if not task.is_optional:
                scheduler.replan(today, settings, note="Task deleted")
        return Response(status=status.HTTP_204_NO_CONTENT)

    data = _validated(TaskUpdateSerializer, request.data)
    if task.is_optional:
        if set(data) - {"notes", "actual_minutes"}:
            return Response({"detail": "Optional lessons keep their plan details. You can add notes."},
                            status=status.HTTP_400_BAD_REQUEST)
        if "actual_minutes" in data and task.status != Task.Status.COMPLETED:
            return Response({"detail": "Only completed tasks have actual minutes."}, status=status.HTTP_400_BAD_REQUEST)
        for field, value in data.items():
            setattr(task, field, value)
        task.save(update_fields=[*data, "updated_at"])
        return Response(_fresh(task))
    replan_needed = False
    for field in ("title", "description", "notes"):
        if field in data:
            setattr(task, field, data[field])
    if "estimated_minutes" in data and data["estimated_minutes"] != task.estimated_minutes:
        task.estimated_minutes = data["estimated_minutes"]
        replan_needed = task.status == Task.Status.PENDING
    if "priority" in data and data["priority"] != task.priority:
        task.priority = data["priority"]
        replan_needed = replan_needed or task.status == Task.Status.PENDING
    if "actual_minutes" in data:
        if task.status != Task.Status.COMPLETED:
            return Response({"detail": "Only completed tasks have actual minutes."}, status=status.HTTP_400_BAD_REQUEST)
        task.actual_minutes = data["actual_minutes"]
    task.save()
    if replan_needed:
        with scheduler.lock():
            if task.pinned:
                task.pinned = False
                task.save(update_fields=["pinned"])
            scheduler.replan(today, settings, note="Task edited")
    return Response(_fresh(task))


@api_view(["POST"])
def task_complete(request, task_id: int):
    _, today = _context()
    data = _validated(CompleteSerializer, request.data or {})
    task = _task(task_id)
    if task.is_optional:
        # Optional work can be done on any day and never touches the budget or schedule.
        return Response(_fresh(practice.set_optional_done(task, True, actual_minutes=data.get("actual_minutes"))))
    task = scheduler.complete_task(today, task, actual_minutes=data.get("actual_minutes"))
    return Response(_fresh(task))


@api_view(["POST"])
def task_reopen(request, task_id: int):
    _, today = _context()
    task = _task(task_id)
    if task.is_optional:
        return Response(_fresh(practice.set_optional_done(task, False)))
    return Response(_fresh(scheduler.reopen_task(today, task)))


@api_view(["POST"])
def task_skip(request, task_id: int):
    _, today = _context()
    return Response(_fresh(scheduler.skip_task(today, _task(task_id, required=True))))


@api_view(["POST"])
def task_unskip(request, task_id: int):
    _, today = _context()
    return Response(_fresh(scheduler.unskip_task(today, _task(task_id, required=True))))


@api_view(["POST"])
def task_move(request, task_id: int):
    _, today = _context()
    data = _validated(MoveSerializer, request.data)
    task = scheduler.move_task(today, _task(task_id, required=True), data["date"], extend=data["extend"])
    return Response(_fresh(task))


# --------------------------------------------------------------------------- today's budget


def _budget_payload(settings: PlanSettings, today: date, pulled: list[Task] | None = None) -> dict:
    capacity = scheduler.capacity_for(settings, today)
    used = scheduler.used_minutes(today)
    scheduled = scheduler.scheduled_minutes(today)
    return {
        "capacity": capacity,
        "default_limit": settings.daily_limit_minutes,
        "used_minutes": used,
        "scheduled_minutes": scheduled,
        "free_minutes": max(capacity - used - scheduled, 0),
        "is_extended": capacity > settings.daily_limit_minutes,
        "pulled": [task_dict(t) for t in (pulled or [])],
    }


@api_view(["POST"])
def today_budget(request):
    settings, today = _context()
    data = _validated(BudgetSerializer, request.data)
    scheduler.set_today_budget(today, data["minutes"])
    return Response(_budget_payload(settings, today))


@api_view(["POST"])
def today_extend(request):
    settings, today = _context()
    data = _validated(ExtendSerializer, request.data)
    _, pulled = scheduler.extend_today(today, data["extra_minutes"], pull=data["pull"])
    return Response(_budget_payload(settings, today, pulled))


@api_view(["POST"])
def today_pull_next(request):
    settings, today = _context()
    with scheduler.lock():
        pulled = scheduler.pull_forward(today, settings)
    return Response(_budget_payload(settings, today, pulled))


@api_view(["POST"])
def today_reset_budget(request):
    settings, today = _context()
    scheduler.reset_today_budget(today)
    return Response(_budget_payload(settings, today))


# --------------------------------------------------------------------------- schedule / progress / roadmap


@api_view(["GET"])
def schedule(request):
    settings, today = _context()
    return Response(analytics.schedule_overview(settings, today))


@api_view(["POST"])
def schedule_replan(request):
    settings, today = _context()
    with scheduler.lock():
        result = scheduler.replan(today, settings, note="Manual re-optimize")
    return Response({"result": result.as_dict(), "schedule": analytics.schedule_overview(settings, today)})


@api_view(["GET"])
def progress(request):
    settings, today = _context()
    return Response(analytics.progress(settings, today))


@api_view(["GET"])
def roadmap(request):
    settings, today = _context()
    return Response(analytics.roadmap(settings, today))


@api_view(["GET"])
def topic_detail(request, topic_id: int):
    settings, today = _context()
    topic = get_object_or_404(Topic.objects.select_related("track"), id=topic_id)
    return Response(analytics.topic_detail(settings, topic, today))


# --------------------------------------------------------------------------- assessments


def _kind(kind: str) -> str:
    return OPTIONAL if kind == OPTIONAL else MAIN


def _quiz_summaries(settings: PlanSettings, today: date, kind: str) -> tuple[list[dict], list[float], list[AssessmentAttempt]]:
    attempts = list(
        AssessmentAttempt.objects.filter(assessment__kind=kind).select_related("assessment")
        .only("id", "assessment", "score_percent", "submitted_at", "topic_breakdown", "weak_topic_ids", "assessment__week")
        .order_by("-submitted_at")
    )
    attempts_by_week: dict[int, list[AssessmentAttempt]] = defaultdict(list)
    for attempt in attempts:
        attempts_by_week[attempt.assessment.week].append(attempt)
    generated = {a.week: a for a in Assessment.objects.filter(kind=kind)}
    topics_by_week: dict[int, list[dict]] = defaultdict(list)
    topics = Topic.objects.select_related("track").only("id", "name", "week", "track__slug").order_by("order")
    topics = topics.filter(track__slug=settings.optional_stack) if kind == OPTIONAL else topics.exclude(track__slug=settings.optional_stack)
    for topic in topics:
        topics_by_week[topic.week].append({"id": topic.id, "name": topic.name, "track": topic.track.slug})
    interview_sets = practice.week_summaries(settings, kind)
    theme = planning.week_theme
    items = []
    for week in range(1, PLAN_WEEKS + 1):
        start, end = settings.week_range(week)
        mine = attempts_by_week.get(week, [])
        assessment = generated.get(week)
        default_title = (assessments.optional_title(settings, week) if kind == OPTIONAL
                         else f"Week {week}: {theme(week, settings.stack)}")
        items.append(
            {
                "week": week,
                "kind": kind,
                "title": assessment.title if assessment else default_title,
                "theme": theme(week, settings.stack),
                "start": start,
                "end": end,
                "status": assessments.week_status(settings, week, today, bool(mine)),
                "attempts": len(mine),
                "best_score": max((a.score_percent for a in mine), default=None),
                "last_score": mine[0].score_percent if mine else None,
                "last_attempt_id": mine[0].id if mine else None,
                "question_count": len(assessment.question_ids) if assessment else assessments.quiz_size(kind),
                "topics": topics_by_week.get(week, []),
                "weak_topics": [e["topic_name"] for e in mine[0].topic_breakdown if e["topic_id"] in mine[0].weak_topic_ids] if mine else [],
                "interview_set": interview_sets[week],
            }
        )
    return items, [i["best_score"] for i in items if i["best_score"] is not None], attempts


def _quiz_stats(scored: list[float], kind: str, attempts: list[AssessmentAttempt]) -> dict:
    accuracy = assessments.topic_accuracy(kind, attempts=attempts)
    names = dict(Topic.objects.filter(id__in=list(accuracy)).values_list("id", "name"))
    weak_topics = sorted(
        (
            {"topic_id": tid, "name": names.get(tid, "Topic"), **acc}
            for tid, acc in accuracy.items()
            if acc["percent"] is not None and acc["percent"] < assessments.WEAK_THRESHOLD
        ),
        key=lambda r: r["percent"],
    )
    return {
        "taken": len(scored),
        "average": round(sum(scored) / len(scored), 1) if scored else None,
        "best": max(scored) if scored else None,
        "weak_topics": weak_topics[:8],
    }


@api_view(["GET"])
def assessment_list(request):
    settings, today = _context()
    items, scored, attempts = _quiz_summaries(settings, today, MAIN)
    optional_items, optional_scored, optional_attempts = _quiz_summaries(settings, today, OPTIONAL)
    for item, optional in zip(items, optional_items, strict=True):
        item["optional"] = optional
    return Response(
        {
            "today": today,
            "current_week": analytics.clamp_week(settings, today),
            "stack": settings.stack,
            "optional_stack": settings.optional_stack,
            "items": items,
            "stats": _quiz_stats(scored, MAIN, attempts),
            "optional_stats": _quiz_stats(optional_scored, OPTIONAL, optional_attempts),
        }
    )


def _assessment_payload(settings: PlanSettings, week: int, today: date, kind: str = MAIN) -> dict:
    start, end = settings.week_range(week)
    attempts = list(
        AssessmentAttempt.objects.filter(assessment__week=week, assessment__kind=kind)
        .select_related("assessment").order_by("-submitted_at")
    )
    state = assessments.week_status(settings, week, today, bool(attempts))
    optional = kind == OPTIONAL
    base = {
        "week": week,
        "kind": kind,
        "stack": settings.stack,
        "optional_stack": settings.optional_stack,
        "theme": planning.week_theme(week, settings.stack),
        "start": start,
        "end": end,
        "status": state,
        "today": today,
        # Assignment type 2 is practice, so it is available before the quiz unlocks.
        "interview_set": practice.week_set(settings, week, kind),
    }
    if state == "locked":
        # The topic list and its mock links; the summary and reading list are not shown here.
        topics = Topic.objects.filter(week=week).select_related("track").defer("summary", "resources")
        topics = list(topics.filter(track__slug=settings.optional_stack) if optional else topics.exclude(track__slug=settings.optional_stack))
        return {
            **base,
            "title": assessments.optional_title(settings, week) if optional else f"Week {week}: {planning.week_theme(week, settings.stack)}",
            "unlocks_on": start,
            "topics": [{"id": t.id, "name": t.name, "track": track_dict(t.track)} for t in topics],
            "questions": [],
            "mock_links": assessments.mock_links(topics),
            "attempts": [],
            "revision_tasks": [],
        }
    assessment = assessments.get_or_generate(settings, week, kind)
    questions = {
        q.id: q
        for q in Question.objects.filter(id__in=assessment.question_ids).select_related("topic__track")
        .only("id", "prompt", "options", "difficulty", "topic", "topic__name", "topic__track", "topic__track__slug")
    }
    covered = list(assessment.topics.select_related("track").defer("summary", "resources").order_by("order"))
    revision = (Task.all_objects.filter(source_attempt__assessment__week=week, source_attempt__assessment__kind=kind)
                .select_related("topic", "track").defer(*TOPIC_TEXT_ON_TASK))
    return {
        **base,
        "title": assessment.title,
        "generation": assessment.generation,
        "generated_at": assessment.generated_at,
        "topics": [{"id": t.id, "name": t.name, "track": track_dict(t.track)} for t in covered],
        "questions": [
            {
                "id": qid,
                "prompt": questions[qid].prompt,
                "options": questions[qid].options,
                "topic_id": questions[qid].topic_id,
                "topic_name": questions[qid].topic.name,
                "track": questions[qid].topic.track.slug,
                "difficulty": questions[qid].difficulty,
            }
            for qid in assessment.question_ids
            if qid in questions
        ],
        "mock_links": assessments.mock_links(covered),
        "attempts": [attempt_summary(a) for a in attempts],
        "revision_tasks": [task_dict(t) for t in revision],
    }


def _attempt_payload(attempt: AssessmentAttempt) -> dict:
    revision = Task.all_objects.filter(source_attempt=attempt).select_related("topic", "track")
    return {
        **attempt_summary(attempt),
        "title": attempt.assessment.title,
        "results": assessments.attempt_results(attempt),
        "revision_tasks": [task_dict(t) for t in revision],
    }


@api_view(["GET"])
def assessment_detail(request, week: int, kind: str = MAIN):
    settings, today = _context()
    if not 1 <= week <= PLAN_WEEKS:
        return Response({"detail": "There is no such week in your plan."}, status=status.HTTP_404_NOT_FOUND)
    return Response(_assessment_payload(settings, week, today, _kind(kind)))


@api_view(["POST"])
def assessment_submit(request, week: int, kind: str = MAIN):
    settings, today = _context()
    data = _validated(SubmitSerializer, request.data)
    attempt = assessments.submit(settings, week, data["answers"], duration_seconds=data["duration_seconds"],
                                 today=today, kind=_kind(kind))
    attempt = AssessmentAttempt.objects.select_related("assessment").get(id=attempt.id)
    return Response(_attempt_payload(attempt), status=status.HTTP_201_CREATED)


@api_view(["POST"])
def assessment_regenerate(request, week: int, kind: str = MAIN):
    settings, today = _context()
    if not 1 <= week <= PLAN_WEEKS or settings.week_range(week)[0] > today:
        return Response({"detail": "This assessment isn't available yet."}, status=status.HTTP_400_BAD_REQUEST)
    assessments.generate(settings, week, _kind(kind))
    return Response(_assessment_payload(settings, week, today, _kind(kind)))


@api_view(["GET"])
def attempt_detail(request, attempt_id: int):
    _context()
    attempt = get_object_or_404(AssessmentAttempt.objects.select_related("assessment"), id=attempt_id)
    return Response(_attempt_payload(attempt))


# --------------------------------------------------------------------------- settings


def _settings_payload(settings: PlanSettings, today: date) -> dict:
    return {
        "display_name": settings.display_name,
        "stack": settings.stack,
        "optional_stack": settings.optional_stack,
        "stacks": STACKS,
        "start_date": settings.start_date,
        "deadline": settings.deadline,
        "daily_limit_minutes": settings.daily_limit_minutes,
        "min_daily_limit": MIN_DAILY_LIMIT,
        "max_daily_limit": MAX_DAILY_LIMIT,
        "is_demo": settings.is_demo,
        "timezone": settings.timezone,
        "today": today,
        "min_deadline": max(today + timedelta(days=7), settings.start_date + timedelta(days=28)),
        "max_deadline": settings.start_date + timedelta(days=730),
    }


@api_view(["GET", "PATCH"])
def plan_settings(request):
    settings, today = _context()
    if request.method == "PATCH":
        if "stack" in request.data:
            return Response({"detail": "Your stack is fixed for this plan. To switch, use Start fresh and pick the other stack."},
                            status=status.HTTP_400_BAD_REQUEST)
        data = _validated(SettingsUpdateSerializer, request.data, partial=True)
        payload = _settings_payload(settings, today)
        if "deadline" in data and not payload["min_deadline"] <= data["deadline"] <= payload["max_deadline"]:
            return Response(
                {"detail": f"Pick a deadline between {payload['min_deadline']:%b %d, %Y} and {payload['max_deadline']:%b %d, %Y}."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        with scheduler.lock():
            for field, value in data.items():
                setattr(settings, field, value)
            settings.save()
            if "daily_limit_minutes" in data or "deadline" in data:
                scheduler.replan(today, settings, note="Plan settings changed")
        if "timezone" in data:
            tenancy.use_plan(settings)
            today = clock.today()
    return Response(_settings_payload(settings, today))


@api_view(["POST"])
def plan_reset(request):
    """Start the journey again. This is the only way to switch stacks."""
    today = clock.today()
    data = _validated(ResetSerializer, request.data)
    previous = PlanSettings.load()
    stack = data.get("stack") or (previous.stack if previous else "python")
    with scheduler.lock():
        if data["mode"] == "demo":
            settings = planning.seed_demo(today, user=request.user, stack=stack,
                                          timezone=previous.timezone if previous else None)
        else:
            settings = planning.start_fresh(today, user=request.user, stack=stack)
    return Response(_settings_payload(settings, clock.today()))

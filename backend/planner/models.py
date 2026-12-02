from __future__ import annotations

from datetime import date, timedelta

from django.conf import settings as django_settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone as dj_timezone

from . import tenancy

DEFAULT_DAILY_LIMIT = 180
MIN_DAILY_LIMIT = 60
MAX_DAILY_LIMIT = 180
# Absolute ceiling for a single day, even after you explicitly extend "today".
MAX_EXTENDED_DAY_MINUTES = 480
PLAN_WEEKS = 26
STACKS = ("python", "java")


# --------------------------------------------------------------------------- scoping


class PlanScoped(models.Manager):
    """Rows owned by the active plan only; raises ``tenancy.NoPlan`` without one."""

    lookup = "plan_id"

    def get_queryset(self):
        return super().get_queryset().filter(**{self.lookup: tenancy.plan_id()})


class EventScoped(PlanScoped):
    lookup = "task__plan_id"


class AttemptScoped(PlanScoped):
    lookup = "assessment__plan_id"


class RequiredTasks(PlanScoped):
    """Budgeting, progress and scheduling see required work only, including reverse relations."""

    def get_queryset(self):
        return super().get_queryset().filter(is_optional=False)


class UserPlans(models.Manager):
    def get_queryset(self):
        user = tenancy.user_id()
        if user is None:
            raise tenancy.NoPlan("No signed-in learner for this request.")
        return super().get_queryset().filter(user_id=user)


class PlanOwned(models.Model):
    """New rows join the active plan unless a plan is given explicitly."""

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.plan_id is None:
            self.plan_id = tenancy.plan_id()
        super().save(*args, **kwargs)


# --------------------------------------------------------------------------- shared catalog


class Track(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=80)
    short_name = models.CharField(max_length=30)
    description = models.TextField(blank=True)
    color = models.CharField(max_length=9)
    icon = models.CharField(max_length=40)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self) -> str:
        return self.name


class Topic(models.Model):
    track = models.ForeignKey(Track, on_delete=models.CASCADE, related_name="topics")
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=120)
    summary = models.TextField(blank=True)
    month = models.PositiveSmallIntegerField()
    week = models.PositiveSmallIntegerField()
    order = models.PositiveIntegerField(default=0)
    importance = models.PositiveSmallIntegerField(default=2)
    resources = models.JSONField(default=list, blank=True)
    practice_links = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["order"]

    def __str__(self) -> str:
        return self.name


class CatalogVersion(models.Model):
    """Fingerprint of the curriculum loaded into Track/Topic/Question."""

    key = models.CharField(max_length=20, unique=True, default="catalog")
    version = models.CharField(max_length=64)
    updated_at = models.DateTimeField(auto_now=True)


# --------------------------------------------------------------------------- a learner's plan


class PlanSettings(models.Model):
    """One plan per learner: the window, daily limit and chosen full-stack track."""

    class Stack(models.TextChoices):
        PYTHON = "python", "Python full stack"
        JAVA = "java", "Java full stack"

    objects = UserPlans()
    unscoped = models.Manager()

    user = models.OneToOneField(django_settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="plan")
    stack = models.CharField(max_length=10, choices=Stack.choices, default=Stack.PYTHON)
    timezone = models.CharField(max_length=64, default="UTC")
    display_name = models.CharField(max_length=60, default="Future FAANG Engineer")
    start_date = models.DateField()
    deadline = models.DateField()
    daily_limit_minutes = models.PositiveSmallIntegerField(
        default=DEFAULT_DAILY_LIMIT,
        validators=[MinValueValidator(MIN_DAILY_LIMIT), MaxValueValidator(MAX_DAILY_LIMIT)],
    )
    last_synced_on = models.DateField(null=True, blank=True)
    is_demo = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "plan settings"

    @classmethod
    def load(cls) -> "PlanSettings | None":
        user = tenancy.user_id()
        return cls.unscoped.filter(user_id=user).first() if user is not None else None

    @property
    def optional_stack(self) -> str:
        return "java" if self.stack == "python" else "python"

    def week_of(self, day: date) -> int:
        return (day - self.start_date).days // 7 + 1

    def week_range(self, week: int) -> tuple[date, date]:
        start = self.start_date + timedelta(days=7 * (week - 1))
        return start, start + timedelta(days=6)

    @property
    def total_days(self) -> int:
        return (self.deadline - self.start_date).days + 1


class DayCapacity(PlanOwned):
    """An explicit, user-requested study budget for one day (overrides the limit)."""

    objects = PlanScoped()
    unscoped = models.Manager()

    plan = models.ForeignKey(PlanSettings, on_delete=models.CASCADE, related_name="+")
    date = models.DateField()
    minutes = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(MAX_EXTENDED_DAY_MINUTES)]
    )
    note = models.CharField(max_length=120, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["date"]
        verbose_name_plural = "day capacities"
        constraints = [models.UniqueConstraint(fields=["plan", "date"], name="unique_plan_day_capacity")]


class PracticeRecord(PlanOwned):
    objects = PlanScoped()
    unscoped = models.Manager()

    plan = models.ForeignKey(PlanSettings, on_delete=models.CASCADE)
    question_key = models.SlugField(max_length=100)
    solved = models.BooleanField(default=False)
    solution = models.TextField(blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["plan", "question_key"], name="unique_plan_practice_question")]


class Task(PlanOwned):
    objects = RequiredTasks()
    all_objects = PlanScoped()
    unscoped = models.Manager()

    plan = models.ForeignKey(PlanSettings, on_delete=models.CASCADE, related_name="+")
    is_optional = models.BooleanField(default=False)

    class Kind(models.TextChoices):
        LEARN = "learn", "Learn"
        PRACTICE = "practice", "Practice"
        REVISE = "revise", "Revise"
        PROJECT = "project", "Project"
        MOCK = "mock", "Mock"
        ASSESSMENT = "assessment", "Weekly assessment"
        REVIEW = "review", "Weekly review"
        CUSTOM = "custom", "Custom"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        COMPLETED = "completed", "Completed"
        SKIPPED = "skipped", "Skipped"

    class Priority(models.IntegerChoices):
        CRITICAL = 1, "Critical"
        HIGH = 2, "High"
        MEDIUM = 3, "Medium"
        LOW = 4, "Low"

    topic = models.ForeignKey(Topic, null=True, blank=True, on_delete=models.SET_NULL, related_name="tasks")
    track = models.ForeignKey(Track, null=True, blank=True, on_delete=models.SET_NULL, related_name="tasks")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.LEARN)
    estimated_minutes = models.PositiveSmallIntegerField(validators=[MinValueValidator(5), MaxValueValidator(180)])
    actual_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    priority = models.PositiveSmallIntegerField(choices=Priority.choices, default=Priority.MEDIUM)
    sequence = models.PositiveIntegerField(default=0, db_index=True)
    # planned_date is the baseline from the original plan; scheduled_date is where the
    # smart scheduler currently puts the task (None = cannot fit before the deadline).
    planned_date = models.DateField()
    scheduled_date = models.DateField(null=True, blank=True, db_index=True)
    pinned = models.BooleanField(default=False)
    not_before = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING, db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    completed_on = models.DateField(null=True, blank=True, db_index=True)
    missed_count = models.PositiveSmallIntegerField(default=0)
    reschedule_count = models.PositiveSmallIntegerField(default=0)
    links = models.JSONField(default=list, blank=True)
    notes = models.TextField(blank=True)
    is_custom = models.BooleanField(default=False)
    assessment_week = models.PositiveSmallIntegerField(null=True, blank=True)
    source_attempt = models.ForeignKey(
        "AssessmentAttempt", null=True, blank=True, on_delete=models.SET_NULL, related_name="revision_tasks"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["scheduled_date", "sequence", "id"]
        indexes = [models.Index(fields=["status", "scheduled_date"])]

    def __str__(self) -> str:
        return self.title

    @property
    def is_revision(self) -> bool:
        return self.source_attempt_id is not None


class TaskEvent(models.Model):
    objects = EventScoped()
    unscoped = models.Manager()

    class Type(models.TextChoices):
        CREATED = "created", "Created"
        COMPLETED = "completed", "Completed"
        REOPENED = "reopened", "Reopened"
        MISSED = "missed", "Missed"
        RESCHEDULED = "rescheduled", "Rescheduled"
        PULLED = "pulled", "Pulled into today"
        POSTPONED = "postponed", "Postponed by you"
        RETURNED = "returned", "Returned to plan"
        OVERFLOW = "overflow", "Doesn't fit before deadline"
        RESTORED = "restored", "Back in schedule"
        SKIPPED = "skipped", "Skipped"
        UNSKIPPED = "unskipped", "Restored from skipped"

    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="events")
    type = models.CharField(max_length=16, choices=Type.choices)
    from_date = models.DateField(null=True, blank=True)
    to_date = models.DateField(null=True, blank=True)
    occurred_on = models.DateField(db_index=True)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class DaySnapshot(PlanOwned):
    """Frozen totals for a finished day, used by history charts."""

    objects = PlanScoped()
    unscoped = models.Manager()

    plan = models.ForeignKey(PlanSettings, on_delete=models.CASCADE, related_name="+")
    date = models.DateField()
    capacity_minutes = models.PositiveSmallIntegerField(default=0)
    planned_minutes = models.PositiveIntegerField(default=0)
    planned_count = models.PositiveSmallIntegerField(default=0)
    completed_minutes = models.PositiveIntegerField(default=0)
    completed_count = models.PositiveSmallIntegerField(default=0)
    missed_minutes = models.PositiveIntegerField(default=0)
    missed_count = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["date"]
        constraints = [models.UniqueConstraint(fields=["plan", "date"], name="unique_plan_day_snapshot")]


class Question(models.Model):
    class Difficulty(models.TextChoices):
        EASY = "easy", "Easy"
        MEDIUM = "medium", "Medium"
        HARD = "hard", "Hard"

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="questions")
    prompt = models.TextField()
    options = models.JSONField()
    answer_index = models.PositiveSmallIntegerField()
    explanation = models.TextField(blank=True)
    difficulty = models.CharField(max_length=8, choices=Difficulty.choices, default=Difficulty.MEDIUM)

    class Meta:
        ordering = ["id"]


class Assessment(PlanOwned):
    """A weekly quiz. ``main`` covers the plan's own tracks; ``optional`` the other stack."""

    class Kind(models.TextChoices):
        MAIN = "main", "Main"
        OPTIONAL = "optional", "Optional"

    objects = PlanScoped()
    unscoped = models.Manager()

    plan = models.ForeignKey(PlanSettings, on_delete=models.CASCADE, related_name="+")
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.MAIN)
    week = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=160)
    start_date = models.DateField()
    end_date = models.DateField()
    topics = models.ManyToManyField(Topic, related_name="assessments", blank=True)
    question_ids = models.JSONField(default=list)
    generation = models.PositiveSmallIntegerField(default=1)
    generated_at = models.DateTimeField()

    class Meta:
        ordering = ["week"]
        constraints = [models.UniqueConstraint(fields=["plan", "week", "kind"], name="unique_plan_week_assessment")]


class AssessmentAttempt(models.Model):
    objects = AttemptScoped()
    unscoped = models.Manager()

    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="attempts")
    question_ids = models.JSONField(default=list)
    answers = models.JSONField(default=dict)
    correct_count = models.PositiveSmallIntegerField(default=0)
    total_count = models.PositiveSmallIntegerField(default=0)
    score_percent = models.FloatField(default=0)
    topic_breakdown = models.JSONField(default=list)
    weak_topic_ids = models.JSONField(default=list)
    duration_seconds = models.PositiveIntegerField(default=0)
    submitted_at = models.DateTimeField()
    submitted_on = models.DateField()

    class Meta:
        ordering = ["-submitted_at", "-id"]


# --------------------------------------------------------------------------- account-level settings


class AISettings(models.Model):
    """PrepTrack AI provider choice per learner. API keys are stored encrypted."""

    user = models.OneToOneField(django_settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_settings")
    provider = models.CharField(max_length=20, default="freellmapi")
    model_by_provider = models.JSONField(default=dict, blank=True)
    key_by_provider = models.JSONField(default=dict, blank=True)
    base_url = models.CharField(max_length=300, blank=True)
    updated_at = models.DateTimeField(auto_now=True)


class Subscription(models.Model):
    user = models.OneToOneField(django_settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subscription")
    plan_code = models.CharField(max_length=20, blank=True)
    current_period_end = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def is_active(self) -> bool:
        return bool(self.current_period_end and self.current_period_end > dj_timezone.now())


class Payment(models.Model):
    class Status(models.TextChoices):
        CREATED = "created", "Created"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"

    user = models.ForeignKey(django_settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payments")
    plan_code = models.CharField(max_length=20)
    amount = models.PositiveIntegerField(help_text="In the smallest currency unit (paise).")
    currency = models.CharField(max_length=3, default="INR")
    order_id = models.CharField(max_length=64, unique=True)
    payment_id = models.CharField(max_length=64, unique=True, null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.CREATED)
    period_end = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class Account(models.Model):
    """Username sign-in and the learner's own security question for password resets.

    The answer is stored as a salted password hash, never in plain text. Repeated wrong
    answers lock resets for this account for a while.
    """

    user = models.OneToOneField(django_settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="account")
    username = models.CharField(max_length=30, unique=True)
    security_question = models.CharField(max_length=200)
    security_answer = models.CharField(max_length=128)
    failed_attempts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.username


class Feedback(models.Model):
    """A short note from a learner about something that isn't working (Settings → Feedback)."""

    MAX_LENGTH = 50

    user = models.ForeignKey(django_settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="feedback")
    message = models.CharField(max_length=MAX_LENGTH)
    page = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name_plural = "feedback"

    def __str__(self) -> str:
        return self.message

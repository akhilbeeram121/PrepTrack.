from django.contrib import admin

from .models import (
    Account,
    Assessment,
    AssessmentAttempt,
    DayCapacity,
    DaySnapshot,
    Feedback,
    Payment,
    PlanSettings,
    PracticeRecord,
    Question,
    Subscription,
    Task,
    TaskEvent,
    Topic,
    Track,
)


class AllLearnersAdmin(admin.ModelAdmin):
    """The admin sees every learner's rows, so it bypasses the per-request plan scope.
    Links to plan-owned rows are read-only (their default managers need a plan in scope)."""

    def get_queryset(self, request):
        qs = self.model.unscoped.get_queryset()
        ordering = self.get_ordering(request)
        return qs.order_by(*ordering) if ordering else qs

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        related = db_field.remote_field.model
        if hasattr(related, "unscoped"):
            kwargs.setdefault("queryset", related.unscoped.all())
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Task)
class TaskAdmin(AllLearnersAdmin):
    list_display = ("title", "plan", "track", "kind", "priority", "estimated_minutes", "planned_date", "scheduled_date", "status", "is_optional")
    list_filter = ("status", "kind", "priority", "track", "is_optional")
    search_fields = ("title", "description")
    date_hierarchy = "planned_date"
    readonly_fields = ("plan", "source_attempt")


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("name", "track", "month", "week", "importance")
    list_filter = ("track", "month")
    search_fields = ("name",)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("prompt", "topic", "difficulty")
    list_filter = ("topic__track", "difficulty")
    search_fields = ("prompt",)


@admin.register(TaskEvent)
class TaskEventAdmin(AllLearnersAdmin):
    list_display = ("task", "type", "from_date", "to_date", "occurred_on")
    list_filter = ("type",)
    readonly_fields = ("task",)


@admin.register(PlanSettings)
class PlanSettingsAdmin(AllLearnersAdmin):
    list_display = ("user", "stack", "display_name", "start_date", "deadline", "timezone", "is_demo")
    list_filter = ("stack", "is_demo")
    raw_id_fields = ("user",)


@admin.register(DayCapacity, DaySnapshot, PracticeRecord)
class PlanRowAdmin(AllLearnersAdmin):
    readonly_fields = ("plan",)


@admin.register(Assessment)
class AssessmentAdmin(AllLearnersAdmin):
    list_display = ("title", "plan", "kind", "week", "generation")
    list_filter = ("kind",)
    readonly_fields = ("plan",)


@admin.register(AssessmentAttempt)
class AttemptAdmin(AllLearnersAdmin):
    list_display = ("assessment", "score_percent", "submitted_on")
    readonly_fields = ("assessment",)


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "plan_code", "current_period_end")
    raw_id_fields = ("user",)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("order_id", "user", "plan_code", "amount", "currency", "status", "paid_at")
    list_filter = ("status", "plan_code")
    search_fields = ("order_id", "payment_id")
    raw_id_fields = ("user",)


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ("created_at", "message", "page", "user")
    list_filter = ("created_at",)
    search_fields = ("message", "page")
    readonly_fields = ("user", "message", "page", "created_at")


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ("username", "user", "created_at", "locked_until")
    search_fields = ("username",)
    readonly_fields = ("user", "security_answer", "created_at", "updated_at")


admin.site.register(Track)
admin.site.site_header = "PrepTrack admin"

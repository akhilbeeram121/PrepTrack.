from django.contrib import admin

from .models import Assessment, AssessmentAttempt, DayCapacity, DaySnapshot, PlanSettings, Question, Task, TaskEvent, Topic, Track


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "track", "kind", "priority", "estimated_minutes", "planned_date", "scheduled_date", "status", "missed_count")
    list_filter = ("status", "kind", "priority", "track")
    search_fields = ("title", "description")
    date_hierarchy = "planned_date"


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
class TaskEventAdmin(admin.ModelAdmin):
    list_display = ("task", "type", "from_date", "to_date", "occurred_on")
    list_filter = ("type",)


admin.site.register([Track, PlanSettings, DayCapacity, DaySnapshot, Assessment, AssessmentAttempt])
admin.site.site_header = "PrepTrack admin"

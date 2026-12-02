"""Multi-user plans, Python/Java stack choice, optional quizzes, per-user AI settings and billing.

An existing single-user plan is kept: it becomes the plan of a local account named
``local`` and keeps every task, event, snapshot, quiz and practice record.
"""
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def adopt_existing_plan(apps, schema_editor):
    from django.contrib.auth.hashers import make_password

    app_label, model_name = settings.AUTH_USER_MODEL.split(".")
    User = apps.get_model(app_label, model_name)
    Plan = apps.get_model("planner", "PlanSettings")
    plans = list(Plan.objects.order_by("id"))
    if not plans:
        return
    for index, plan in enumerate(plans):
        username = "local" if index == 0 else f"local-{plan.id}"
        user, created = User.objects.get_or_create(username=username)
        if created:
            user.password = make_password(None)
            user.save(update_fields=["password"])
        plan.user_id = user.id
        plan.timezone = settings.TIME_ZONE
        plan.save(update_fields=["user", "timezone"])
    owner = plans[0]
    for name in ("Task", "DayCapacity", "DaySnapshot", "Assessment"):
        apps.get_model("planner", name).objects.filter(plan__isnull=True).update(plan=owner)

    # Optional Java lessons gain the same kind of direct reference link as the Python lessons.
    from planner.data.java_path import JAVA_REFS

    Task = apps.get_model("planner", "Task")
    for task in Task.objects.filter(is_optional=True, topic__slug__in=list(JAVA_REFS)).select_related("topic"):
        if not task.links:
            task.links = [JAVA_REFS[task.topic.slug][0]]
            task.save(update_fields=["links"])


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("planner", "0002_practice_and_optional_lessons"),
    ]

    operations = [
        migrations.CreateModel(
            name="CatalogVersion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("key", models.CharField(default="catalog", max_length=20, unique=True)),
                ("version", models.CharField(max_length=64)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
        ),
        migrations.CreateModel(
            name="AISettings",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("provider", models.CharField(default="freellmapi", max_length=20)),
                ("model_by_provider", models.JSONField(blank=True, default=dict)),
                ("key_by_provider", models.JSONField(blank=True, default=dict)),
                ("base_url", models.CharField(blank=True, max_length=300)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="ai_settings", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="Subscription",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("plan_code", models.CharField(blank=True, max_length=20)),
                ("current_period_end", models.DateTimeField(blank=True, null=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="subscription", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="Payment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("plan_code", models.CharField(max_length=20)),
                ("amount", models.PositiveIntegerField(help_text="In the smallest currency unit (paise).")),
                ("currency", models.CharField(default="INR", max_length=3)),
                ("order_id", models.CharField(max_length=64, unique=True)),
                ("payment_id", models.CharField(blank=True, max_length=64, null=True, unique=True)),
                ("status", models.CharField(choices=[("created", "Created"), ("paid", "Paid"), ("failed", "Failed")], default="created", max_length=10)),
                ("period_end", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("paid_at", models.DateTimeField(blank=True, null=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="payments", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at", "-id"]},
        ),
        migrations.AlterModelOptions(name="track", options={"ordering": ["order", "id"]}),
        migrations.AddField(
            model_name="plansettings",
            name="user",
            field=models.OneToOneField(null=True, on_delete=django.db.models.deletion.CASCADE, related_name="plan", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name="plansettings",
            name="stack",
            field=models.CharField(choices=[("python", "Python full stack"), ("java", "Java full stack")], default="python", max_length=10),
        ),
        migrations.AddField(model_name="plansettings", name="timezone", field=models.CharField(default="UTC", max_length=64)),
        migrations.AddField(
            model_name="task",
            name="plan",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name="+", to="planner.plansettings"),
        ),
        migrations.AddField(
            model_name="daycapacity",
            name="plan",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name="+", to="planner.plansettings"),
        ),
        migrations.AddField(
            model_name="daysnapshot",
            name="plan",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name="+", to="planner.plansettings"),
        ),
        migrations.AddField(
            model_name="assessment",
            name="plan",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, related_name="+", to="planner.plansettings"),
        ),
        migrations.AddField(
            model_name="assessment",
            name="kind",
            field=models.CharField(choices=[("main", "Main"), ("optional", "Optional")], default="main", max_length=10),
        ),
        migrations.AlterField(model_name="daycapacity", name="date", field=models.DateField()),
        migrations.AlterField(model_name="daysnapshot", name="date", field=models.DateField()),
        migrations.AlterField(model_name="assessment", name="week", field=models.PositiveSmallIntegerField()),
        migrations.RunPython(adopt_existing_plan, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="plansettings",
            name="user",
            field=models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="plan", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AlterField(
            model_name="task",
            name="plan",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="+", to="planner.plansettings"),
        ),
        migrations.AlterField(
            model_name="daycapacity",
            name="plan",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="+", to="planner.plansettings"),
        ),
        migrations.AlterField(
            model_name="daysnapshot",
            name="plan",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="+", to="planner.plansettings"),
        ),
        migrations.AlterField(
            model_name="assessment",
            name="plan",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="+", to="planner.plansettings"),
        ),
        migrations.AddConstraint(model_name="daycapacity", constraint=models.UniqueConstraint(fields=("plan", "date"), name="unique_plan_day_capacity")),
        migrations.AddConstraint(model_name="daysnapshot", constraint=models.UniqueConstraint(fields=("plan", "date"), name="unique_plan_day_snapshot")),
        migrations.AddConstraint(
            model_name="assessment",
            constraint=models.UniqueConstraint(fields=("plan", "week", "kind"), name="unique_plan_week_assessment"),
        ),
    ]

"""A read-only view for the Supabase dashboard: one row per learner with trial and Pro state.

Only on Postgres (the hosted database). Pro itself is granted by inserting or updating the
learner's row in planner_subscription (see README, "Granting Pro by hand").
"""
from django.db import migrations

VIEW = """
create or replace view learner_overview as
select a.username,
       u.username as supabase_user_id,
       u.date_joined as joined_at,
       u.date_joined + interval '7 days' as trial_ends_at,
       s.plan_code,
       s.current_period_end as pro_until,
       coalesce(s.current_period_end > now(), false) as pro_active
from planner_account a
join auth_user u on u.id = a.user_id
left join planner_subscription s on s.user_id = u.id
"""


def create_view(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(VIEW)


def drop_view(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("drop view if exists learner_overview")


class Migration(migrations.Migration):

    dependencies = [("planner", "0004_accounts")]

    operations = [migrations.RunPython(create_view, drop_view)]

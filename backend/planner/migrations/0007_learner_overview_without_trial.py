"""The learner_overview dashboard view no longer guesses a trial end date.

The trial is counted from the later of sign-up and the Pro launch date in settings.py, which
the database cannot know, so the column was misleading. Only on Postgres (the hosted database).
"""
from django.db import migrations

VIEW = """
create view learner_overview as
select a.username,
       u.username as supabase_user_id,
       u.date_joined as joined_at,
       s.plan_code,
       s.current_period_end as pro_until,
       coalesce(s.current_period_end > now(), false) as pro_active
from planner_account a
join auth_user u on u.id = a.user_id
left join planner_subscription s on s.user_id = u.id
"""
PREVIOUS_VIEW = """
create view learner_overview as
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


def replace_view(sql):
    def run(apps, schema_editor):
        if schema_editor.connection.vendor == "postgresql":
            # Dropping a column from a view needs drop + create; "or replace" can only add columns.
            schema_editor.execute("drop view if exists learner_overview")
            schema_editor.execute(sql)

    return run


class Migration(migrations.Migration):

    dependencies = [("planner", "0006_feedback")]

    operations = [migrations.RunPython(replace_view(VIEW), replace_view(PREVIOUS_VIEW))]

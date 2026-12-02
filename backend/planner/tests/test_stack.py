"""Python or Java full stack: the chosen stack is scheduled, the other one is a complete optional track."""
import json
from datetime import date, timedelta

from django.test import Client

from planner.data.curriculum import PY_TO_JAVA, STACK_TOPICS
from planner.data.java_path import JAVA_REFS
from planner.models import Assessment, AssessmentAttempt, Question, Task, Topic
from planner.services import assessments, planning, scheduler
from planner.tests.base import ScopedTestCase

START = date(2026, 1, 5)  # a Monday


class StackPlanTests(ScopedTestCase):
    def test_java_plan_schedules_java_and_offers_python_as_optional(self):
        plan = planning.build_plan(START, stack="java")
        scheduler.sync(START, force=True)
        self.assertEqual((plan.stack, plan.optional_stack), ("java", "python"))
        required = Task.objects.exclude(track__isnull=True)
        self.assertFalse(required.filter(track__slug="python").exists())
        self.assertTrue(required.filter(track__slug="java").exists())
        self.assertEqual(Task.objects.filter(kind=Task.Kind.ASSESSMENT).count(), 26)
        optional = Task.all_objects.filter(is_optional=True)
        self.assertTrue(optional.exists())
        self.assertEqual(set(optional.values_list("track__slug", flat=True)), {"python"})
        self.assertFalse(optional.filter(links=[]).exists(), "every optional lesson keeps its reference links")
        java_topics = {t["slug"] for t in STACK_TOPICS["java"]}
        self.assertTrue(set(required.exclude(topic__isnull=True).values_list("topic__slug", flat=True)) <= java_topics)

    def test_both_stacks_have_the_same_daily_rhythm_and_links(self):
        python = planning.build_plan(START, stack="python")
        python_days = sorted(set(Task.objects.values_list("planned_date", flat=True)))
        python_minutes = sum(Task.objects.values_list("estimated_minutes", flat=True))
        java = planning.build_plan(START, stack="java")
        self.assertNotEqual(python.id, java.id)
        self.assertEqual(sorted(set(Task.objects.values_list("planned_date", flat=True))), python_days)
        self.assertEqual(sum(Task.objects.values_list("estimated_minutes", flat=True)), python_minutes)
        # Every Java lesson has a direct official reference, like the Python lessons.
        for slug in PY_TO_JAVA.values():
            with self.subTest(topic=slug):
                tasks = Task.objects.filter(topic__slug=slug)
                self.assertTrue(tasks.exists())
                self.assertTrue(all(t.links for t in tasks))
                if slug in JAVA_REFS:
                    refs = {r["url"] for r in JAVA_REFS[slug]}
                    self.assertTrue(any(link["url"] in refs for t in tasks for link in t.links))


class OptionalTrackApiTests(ScopedTestCase):
    def setUp(self):
        self.plan = planning.seed_demo(date.today(), stack="java", days_in=10)
        self.client = Client(enforce_csrf_checks=True)
        self.token = self.client.get("/api/meta/").json()["csrf_token"]

    def post(self, url, data=None):
        return self.client.post(url, json.dumps(data or {}), content_type="application/json", HTTP_X_CSRFTOKEN=self.token)

    def test_views_follow_the_chosen_stack(self):
        roadmap = self.client.get("/api/roadmap/").json()
        self.assertEqual([t["slug"] for t in roadmap["optional_tracks"]], ["python"])
        self.assertIn("java", [t["slug"] for t in roadmap["tracks"]])
        weeks = [w for m in roadmap["months"] for w in m["weeks"]]
        self.assertTrue(all(t["track"]["slug"] == "python" for w in weeks for t in w["optional_topics"]))
        self.assertEqual(self.client.get("/api/dashboard/").status_code, 200)
        self.assertNotIn("python", [t["slug"] for t in self.client.get("/api/dashboard/").json()["tracks"]])
        bank = self.client.get("/api/practice/?topic=python-concurrency").json()
        self.assertTrue(all(PY_TO_JAVA["python-concurrency"] in item["topics"] for item in bank["items"]),
                        "Python topic links open the matching Java topic for a Java learner")
        self.assertNotIn("Python & Django", [c["name"] for c in bank["facets"]["categories"]])
        self.assertEqual(bank["applied"]["topic"], PY_TO_JAVA["python-concurrency"])
        day = self.client.get(f"/api/day/{date.today().isoformat()}/").json()
        self.assertEqual(day["optional_stack"], "python")
        self.assertTrue(all(t["track"]["slug"] == "python" for t in day["optional_lessons"]))
        created = self.post("/api/tasks/", {"title": "Mock", "estimated_minutes": 30, "track": "python"})
        self.assertEqual(created.status_code, 400, "custom tasks can't go on the optional track")

    def test_optional_quiz_works_like_the_main_quiz_but_never_counts(self):
        listing = self.client.get("/api/assessments/").json()
        first = listing["items"][0]
        self.assertEqual((first["kind"], first["optional"]["kind"]), ("main", "optional"))
        self.assertEqual(first["optional"]["question_count"], assessments.OPTIONAL_QUIZ_SIZE)
        quiz = self.client.get("/api/assessments/1/optional/").json()
        self.assertEqual(quiz["kind"], "optional")
        self.assertEqual(len(quiz["questions"]), assessments.OPTIONAL_QUIZ_SIZE)
        self.assertEqual({q["track"] for q in quiz["questions"]}, {"python"})
        main = self.client.get("/api/assessments/1/").json()
        self.assertNotIn("python", {q["track"] for q in main["questions"]})
        before_dashboard = self.client.get("/api/dashboard/").json()["completion"]
        before_main = self.client.get("/api/assessments/").json()["stats"]
        required_before = list(Task.objects.order_by("id").values_list("id", "scheduled_date", "status"))
        wrong = {}
        for q in Question.objects.filter(id__in=[q["id"] for q in quiz["questions"]]):
            wrong[str(q.id)] = (q.answer_index + 1) % len(q.options)
        submitted = self.post("/api/assessments/1/optional/submit/", {"answers": wrong, "duration_seconds": 300})
        self.assertEqual(submitted.status_code, 201, submitted.content)
        result = submitted.json()
        self.assertEqual((result["kind"], result["score_percent"]), ("optional", 0.0))
        self.assertTrue(result["revision_tasks"], "weak optional topics get optional revision tasks")
        self.assertTrue(all(t["optional"] for t in result["revision_tasks"]))
        self.assertEqual(list(Task.objects.order_by("id").values_list("id", "scheduled_date", "status")), required_before,
                         "the required schedule never changes")
        self.assertEqual(self.client.get("/api/dashboard/").json()["completion"], before_dashboard)
        after = self.client.get("/api/assessments/").json()
        self.assertEqual(after["stats"], before_main)
        self.assertEqual(after["optional_stats"]["taken"], 1)
        self.assertEqual(after["items"][0]["optional"]["attempts"], 1)
        self.assertEqual(self.client.get(f"/api/attempts/{result['id']}/").json()["kind"], "optional")
        revision = result["revision_tasks"][0]
        self.assertEqual(self.post(f"/api/tasks/{revision['id']}/complete/").json()["status"], "completed")
        regenerated = self.post("/api/assessments/1/optional/regenerate/").json()
        self.assertEqual(regenerated["generation"], 2)
        self.assertEqual(Assessment.objects.filter(week=1, kind="optional").count(), 1)
        locked = self.client.get("/api/assessments/26/optional/").json()
        self.assertEqual((locked["status"], locked["questions"]), ("locked", []))
        self.assertEqual(self.post("/api/assessments/26/optional/submit/", {"answers": {}}).status_code, 400)
        self.assertFalse(AssessmentAttempt.objects.filter(assessment__kind="optional", assessment__week=26).exists())

    def test_videos_come_with_every_topic(self):
        topic = Topic.objects.get(slug="arrays-hashing")
        sheet = self.client.get(f"/api/topics/{topic.id}/").json()
        self.assertEqual(len(sheet["videos"]), 3)
        channels = {v["channel"] for v in sheet["videos"]}
        self.assertTrue(channels & {"take U forward", "Abdul Bari"}, "DSA videos come from Striver and Abdul Bari")
        task = self.client.get("/api/tasks/?status=pending").json()[0]
        self.assertTrue(task["topic"] is None or len(task["topic"]["videos"]) == 3)


class StackSeedTests(ScopedTestCase):
    def test_demo_history_works_for_java(self):
        plan = planning.seed_demo(date.today(), stack="java")
        self.assertEqual(plan.stack, "java")
        self.assertTrue(Task.objects.filter(status=Task.Status.COMPLETED).exists())
        self.assertTrue(AssessmentAttempt.objects.filter(assessment__kind="main").exists())
        for week in range(1, 4):
            topics = set(Question.objects.filter(id__in=Assessment.objects.get(week=week, kind="main").question_ids)
                         .values_list("topic__track__slug", flat=True))
            self.assertNotIn("python", topics)
        self.assertTrue(plan.week_of(date.today()) >= 1)
        self.assertLessEqual(plan.start_date, date.today() - timedelta(days=21))

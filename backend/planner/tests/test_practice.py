"""Question bank, daily FAANG assignments, weekly interview sets and the other stack's optional lessons.

Uses a small synthetic dataset in a temporary file, so no download is needed and the real
backend/.dataset file is never read.
"""
import json
import tempfile
from datetime import timedelta
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, TestCase, override_settings

from planner.tests.base import ScopedTestCase

from planner.data.interview_bank import TOPIC_INFO
from planner.management.commands import import_question_dataset as importer
from planner.models import PracticeRecord, Task, TaskEvent
from planner.services import clock, planning, practice
from planner.services import question_catalog as catalog

FREQ = {"30d": 100, "3m": 90, "6m": 80, "all": 70}
PROBLEMS = [
    {"slug": "two-sum", "title": "Two Sum", "difficulty": "Easy", "tags": ["Array", "Hash Table"], "premium": False,
     "companies": {"Amazon": FREQ, "Google": {"all": 50}}},
    {"slug": "sliding-window-maximum", "title": "Sliding Window Maximum", "difficulty": "Hard", "premium": False,
     "tags": ["Array", "Queue", "Sliding Window", "Heap (Priority Queue)", "Monotonic Queue"], "companies": {"Google": {"30d": 40, "all": 60}}},
    {"slug": "unique-paths", "title": "Unique Paths", "difficulty": "Medium", "tags": ["Math", "Dynamic Programming", "Combinatorics"], "companies": {"Meta": {"6m": 30}}},
    {"slug": "minimum-path-sum", "title": "Minimum Path Sum", "difficulty": "Medium", "tags": ["Array", "Dynamic Programming", "Matrix"], "companies": {"Amazon": {"all": 40}}},
    {"slug": "burst-balloons", "title": "Burst Balloons", "difficulty": "Hard", "tags": ["Array", "Dynamic Programming"], "companies": {"Google": {"3m": 20}}},
    {"slug": "combine-two-tables", "title": "Combine Two Tables", "difficulty": "Easy", "tags": ["Database"], "companies": {"Meta": {"all": 30}}},
    {"slug": "department-top-three-salaries", "title": "Department Top Three Salaries", "difficulty": "Hard", "tags": ["Database"], "companies": {"Amazon": {"3m": 50}}},
    {"slug": "paid-graph", "title": "Paid Graph Problem", "difficulty": "Medium", "tags": ["Graph Theory"], "premium": True, "companies": {"Apple": {"3m": 20}}},
    {"slug": "mystery-problem", "title": "Mystery Problem", "difficulty": "Medium", "tags": [], "companies": {"Netflix": {"all": 10}}},
    # Invalid rows are dropped at load time.
    {"slug": "../../etc/passwd", "title": "Bad slug", "difficulty": "Easy", "companies": {"Amazon": {"all": 5}}},
    {"slug": "bad-level", "title": "Bad level", "difficulty": "Impossible", "companies": {"Amazon": {"all": 5}}},
    {"slug": "unknown-company", "title": "Unknown company", "difficulty": "Easy", "companies": {"Contoso": {"all": 5}}},
    {"slug": "bad-frequency", "title": "Bad frequency", "difficulty": "Easy", "companies": {"Amazon": {"all": 1000}}},
    "not a row",
]


class PracticeTests(ScopedTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.dataset = Path(folder.name) / "questions.json"
        cls.dataset.write_text(json.dumps({"format": 1, "imported_at": "2026-11-30T10:00:00+05:30", "premium_checked": True, "problems": PROBLEMS}))
        cls.missing = Path(folder.name) / "missing.json"
        isolated = override_settings(PREPTRACK_DATASET_PATH=cls.dataset)
        isolated.enable()
        cls.addClassCleanup(isolated.disable)

    def setUp(self):
        self.today = clock.today()
        self.plan = planning.start_fresh(self.today)
        self.client = Client(enforce_csrf_checks=True)
        self.token = self.client.get("/api/meta/").json()["csrf_token"]

    def bank(self, query=""):
        response = self.client.get("/api/practice/?" + query)
        self.assertEqual(response.status_code, 200, response.content[:300])
        return response.json()

    def patch(self, url, data):
        return self.client.patch(url, json.dumps(data), content_type="application/json", HTTP_X_CSRFTOKEN=self.token)

    def post(self, url, data=None):
        return self.client.post(url, json.dumps(data or {}), content_type="application/json", HTTP_X_CSRFTOKEN=self.token)

    # ------------------------------------------------------------------ catalog

    def test_without_a_dataset_the_curated_reports_still_work(self):
        with override_settings(PREPTRACK_DATASET_PATH=self.missing):
            data = self.bank()
        self.assertFalse(data["dataset"]["installed"])
        self.assertIn("import_question_dataset", data["dataset"]["command"])
        self.assertEqual(data["stats"]["tagged"], 0)
        self.assertEqual(data["stats"]["reports"], data["stats"]["total"])
        self.assertTrue(all(item["origin"] == "report" and item["url"].startswith("https://") for item in data["items"]))

    def test_dataset_rows_are_validated_mapped_and_scored(self):
        data = self.bank()
        self.assertEqual(data["dataset"]["problems"], 9)
        self.assertTrue(data["dataset"]["installed"])
        two_sum = catalog.get("lc-two-sum")
        self.assertEqual(two_sum["url"], "https://leetcode.com/problems/two-sum/")
        self.assertEqual(two_sum["company_scores"], {"Amazon": 90.0, "Google": 5.0})  # (4*100 + 3*90 + 2*80 + 70) / 10
        self.assertEqual(two_sum["recency"], {"Amazon": "30d", "Google": "older"})
        self.assertEqual((two_sum["expected"], two_sum["companies"]), (90.0, ["Amazon", "Google"]))
        expected_topics = {
            "lc-two-sum": "arrays-hashing", "lc-sliding-window-maximum": "sliding-window", "lc-unique-paths": "dp-1d",
            "lc-minimum-path-sum": "dp-2d", "lc-burst-balloons": "dp-advanced", "lc-combine-two-tables": "dbms-sql-basics",
            "lc-department-top-three-salaries": "dbms-advanced-sql", "lc-paid-graph": "graphs-traversal", "lc-mystery-problem": "mixed-company",
        }
        for key, topic in expected_topics.items():
            with self.subTest(key=key):
                self.assertEqual(catalog.get(key)["topic_slug"], topic)
                self.assertTrue(catalog.get(key)["gfg_url"].startswith("https://www.geeksforgeeks.org/"))
        self.assertEqual(catalog.get("lc-sliding-window-maximum")["topics"], ["sliding-window", "heaps", "stack-monotonic", "arrays-hashing"])
        self.assertTrue(catalog.get("lc-paid-graph")["premium"])
        self.assertIsNone(catalog.get("lc-unique-paths")["premium"], "unknown when the file has no flag")
        for bad in ("lc-bad-level", "lc-unknown-company", "lc-bad-frequency"):
            self.assertIsNone(catalog.get(bad))

    def test_every_tag_rule_points_at_a_roadmap_topic(self):
        slugs = {slug for slug, _ in catalog.TAG_RULES} - {"dp"} | {"dp-1d", "dp-2d", "dp-advanced", "dbms-sql-basics", "mixed-company"}
        self.assertEqual(slugs - set(TOPIC_INFO), set())

    def test_company_wise_and_topic_wise_sorting(self):
        amazon = self.bank("company=Amazon&sort=company")
        self.assertEqual({item["group"] for item in amazon["items"]}, {"Amazon"})
        self.assertEqual(amazon["items"][0]["key"], "lc-two-sum")
        scores = [item["score"] for item in amazon["items"] if item["score"] is not None]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertTrue(any(item["origin"] == "report" for item in amazon["items"]))

        everyone = self.bank("sort=company&origin=tagged&page_size=100")
        self.assertEqual(everyone["questions"], 9)
        self.assertEqual(everyone["total"], 10, "a question asked at two companies is listed under both")
        self.assertEqual(list(everyone["groups"]), ["Amazon", "Apple", "Google", "Meta", "Netflix"])
        self.assertEqual([i["group"] for i in everyone["items"] if i["key"] == "lc-two-sum"], ["Amazon", "Google"])

        by_topic = self.bank("sort=topic&origin=tagged&page_size=100")
        order = list(dict.fromkeys(item["group"] for item in by_topic["items"]))
        self.assertEqual(order[0], "Arrays & Hashing")
        self.assertLess(order.index("Sliding Window"), order.index("Dynamic Programming I: 1-D"))

        dp2 = self.bank("topic=dp-2d&sort=expected")
        self.assertIn("lc-minimum-path-sum", [i["key"] for i in dp2["items"]])
        self.assertIn("coin-ways", [i["key"] for i in dp2["items"]], "curated reports join the same topic")
        expected = self.bank("sort=expected&origin=tagged")
        self.assertEqual(expected["items"][0]["key"], "lc-two-sum")

    def test_filters_facets_search_and_pages(self):
        hard = self.bank("difficulty=Hard&origin=tagged")
        self.assertEqual({i["key"] for i in hard["items"]}, {"lc-sliding-window-maximum", "lc-burst-balloons", "lc-department-top-three-salaries"})
        self.assertNotIn("lc-paid-graph", [i["key"] for i in self.bank("free=1&page_size=100&origin=tagged")["items"]])
        self.assertEqual([i["key"] for i in self.bank("q=two+sum&origin=tagged&sort=expected")["items"]], ["lc-two-sum"])
        facets = self.bank("company=Netflix")["facets"]
        self.assertEqual({c["name"] for c in facets["companies"]}, {"Amazon", "Apple", "Google", "Meta", "Netflix"})
        self.assertGreater(next(c["count"] for c in facets["companies"] if c["name"] == "Amazon"), 0, "a facet ignores its own filter")
        paged = self.bank("page_size=5&page=2&sort=title")
        self.assertEqual((paged["page"], len(paged["items"])), (2, 5))
        self.assertEqual(self.bank("page_size=5&page=9999")["page"], self.bank("page_size=5")["pages"])
        for query in ("company=Contoso", "sort=random", "page_size=1000", "topic=not-a-topic", "difficulty=Insane"):
            with self.subTest(query=query):
                self.assertEqual(self.client.get("/api/practice/?" + query).status_code, 400)

    def test_solved_state_and_notes_are_saved_locally(self):
        for key in ("lc-two-sum", "pair-sum"):
            with self.subTest(key=key):
                response = self.patch(f"/api/practice/{key}/", {"solved": True, "solution": "Hash map of complements, O(n)."})
                self.assertEqual(response.status_code, 200, response.content)
                self.assertEqual((response.json()["solved"], response.json()["solution"]), (True, "Hash map of complements, O(n)."))
        self.assertEqual(PracticeRecord.objects.filter(plan=self.plan, solved=True).count(), 2)
        data = self.bank("status=solved")
        self.assertEqual({i["key"] for i in data["items"]}, {"lc-two-sum", "pair-sum"})
        self.assertEqual(data["stats"]["solved"], 2)
        # The page shows each saved solution; unsolved items carry an empty one.
        self.assertEqual({i["solution"] for i in data["items"]}, {"Hash map of complements, O(n)."})
        self.assertEqual({i["solution"] for i in self.bank("status=unsolved")["items"]}, {""})
        self.assertNotIn("lc-two-sum", [i["key"] for i in self.bank("status=unsolved&origin=tagged&page_size=100")["items"]])
        self.assertEqual(self.patch("/api/practice/lc-no-such-problem/", {"solved": True}).status_code, 404)
        self.assertEqual(self.patch("/api/practice/lc-two-sum/", {}).status_code, 400)
        response = self.client.patch("/api/practice/lc-two-sum/", json.dumps({"solved": False}), content_type="application/json")
        self.assertEqual(response.status_code, 403)
        self.assertTrue(PracticeRecord.objects.get(question_key="lc-two-sum").solved)

    # ------------------------------------------------------------------ assignments

    def test_daily_assignment_is_stable_linked_and_outside_the_budget(self):
        url = f"/api/day/{self.today.isoformat()}/"
        first = self.client.get(url).json()
        self.assertTrue(first["assignments"])
        for group in first["assignments"]:
            self.assertTrue(group["gfg_url"].startswith("https://www.geeksforgeeks.org/"))
            self.assertTrue(group["questions"])
            self.assertTrue({q["pick"] for q in group["questions"]} <= {"expected", "asked"})
        keys = [q["key"] for g in first["assignments"] for q in g["questions"]]
        self.assertEqual(len(keys), len(set(keys)), "no question repeats within a day")
        budget = (first["scheduled_minutes"], first["used_minutes"], first["capacity"])
        self.patch(f"/api/practice/{keys[0]}/", {"solved": True})
        second = self.client.get(url).json()
        self.assertEqual([q["key"] for g in second["assignments"] for q in g["questions"]], keys, "solving never reshuffles")
        self.assertEqual(second["assignment_stats"], {"total": len(keys), "solved": 1})
        self.assertEqual((second["scheduled_minutes"], second["used_minutes"], second["capacity"]), budget)
        later = self.client.get(f"/api/day/{(self.today + timedelta(days=9)).isoformat()}/").json()
        self.assertTrue(later["assignments"] and all(g["gfg_url"] for g in later["assignments"]))
        outside = self.client.get("/api/day/2000-01-01/").json()
        self.assertEqual((outside["assignments"], outside["optional_lessons"]), ([], []))

    def test_optional_lessons_work_like_tasks_but_never_count(self):
        url = f"/api/day/{self.today.isoformat()}/"
        day = self.client.get(url).json()
        self.assertEqual((day["optional_stack"], day["optional_label"]), ("java", "Java & Spring Boot"))
        self.assertTrue(day["optional_lessons"])
        lesson = day["optional_lessons"][0]
        self.assertTrue(lesson["optional"])
        self.assertEqual(lesson["track"]["slug"], "java")
        self.assertTrue(lesson["links"], "every optional lesson has a direct reference link")
        self.assertTrue(lesson["topic"]["gfg_url"].startswith("https://www.geeksforgeeks.org/"))
        self.assertEqual(len(lesson["topic"]["videos"]), 3)
        self.assertTrue(all(v["url"].startswith("https://www.youtube.com/watch?v=") for v in lesson["topic"]["videos"]))
        self.assertTrue(day["optional_assignments"], "the optional stack has its own daily assignment")
        self.assertEqual(day["optional_assignment_stats"]["total"], sum(len(g["questions"]) for g in day["optional_assignments"]))
        before = self.client.get("/api/dashboard/").json()["completion"]
        done = self.post(f"/api/tasks/{lesson['id']}/complete/", {"actual_minutes": 25})
        self.assertEqual(done.status_code, 200, done.content)
        self.assertEqual((done.json()["status"], done.json()["actual_minutes"]), ("completed", 25))
        self.assertEqual(self.client.get("/api/dashboard/").json()["completion"], before)
        self.assertEqual(Task.objects.filter(status=Task.Status.COMPLETED).count(), 0, "required work is unchanged")
        after = self.client.get(url).json()
        self.assertEqual(after["optional_lessons"][0]["status"], "completed")
        self.assertEqual((after["used_minutes"], after["scheduled_minutes"]), (day["used_minutes"], day["scheduled_minutes"]))
        noted = self.patch(f"/api/tasks/{lesson['id']}/", {"notes": "Records vs classes"})
        self.assertEqual((noted.status_code, noted.json()["notes"]), (200, "Records vs classes"))
        self.assertEqual(self.patch(f"/api/tasks/{lesson['id']}/", {"estimated_minutes": 10}).status_code, 400)
        self.assertEqual(self.client.get(f"/api/tasks/{lesson['id']}/").json()["events"], [])
        for action, payload in (("skip", {}), ("move", {"date": (self.today + timedelta(days=1)).isoformat()})):
            with self.subTest(action=action):
                response = self.post(f"/api/tasks/{lesson['id']}/{action}/", payload)
                self.assertEqual((response.status_code, response.json()["code"]), (400, "optional_task"))
        reopened = self.post(f"/api/tasks/{lesson['id']}/reopen/")
        self.assertEqual((reopened.json()["status"], reopened.json()["actual_minutes"]), ("pending", None))
        self.assertFalse(TaskEvent.objects.filter(task_id=lesson["id"]).exists(), "optional work writes no history events")
        later = Task.all_objects.filter(is_optional=True, planned_date__gt=self.today).first()
        early = self.post(f"/api/tasks/{later.id}/complete/")
        self.assertEqual(early.json()["status"], "completed", "optional lessons can be done on any day")

    def test_weekly_interview_set_is_the_second_assignment_type(self):
        detail = self.client.get("/api/assessments/1/").json()
        interview = detail["interview_set"]
        self.assertGreater(interview["total"], 0)
        week_topics = {slug for slug, _ in practice.week_topics(1)}
        self.assertTrue({g["topic_slug"] for g in interview["groups"]} <= week_topics)
        self.assertEqual({q["pick"] for g in interview["groups"] for q in g["questions"]}, {"expected", "asked"})
        listing = self.client.get("/api/assessments/").json()["items"][0]["interview_set"]
        self.assertEqual(listing, {"total": interview["total"], "solved": 0})
        key = interview["groups"][0]["questions"][0]["key"]
        self.patch(f"/api/practice/{key}/", {"solved": True})
        self.assertEqual(self.client.get("/api/assessments/1/").json()["interview_set"]["solved"], 1)
        self.assertEqual(self.client.get("/api/assessments/").json()["items"][0]["interview_set"]["solved"], 1)
        locked = self.client.get("/api/assessments/26/").json()
        self.assertEqual(locked["status"], "locked")
        self.assertGreater(locked["interview_set"]["total"], 0, "practice is available before the quiz unlocks")
        optional = self.client.get("/api/assessments/1/optional/").json()["interview_set"]
        self.assertEqual(optional["kind"], "optional")
        self.assertGreater(optional["total"], 0)
        self.assertTrue({g["topic_slug"] for g in optional["groups"]} <= {slug for slug, _ in practice.optional_week_topics(self.plan, 1)})
        listed = self.client.get("/api/assessments/").json()["items"][0]["optional"]["interview_set"]
        self.assertEqual(listed["total"], optional["total"])

    def test_roadmap_lists_the_optional_stack_and_topic_sheets(self):
        roadmap = self.client.get("/api/roadmap/").json()
        self.assertEqual([t["slug"] for t in roadmap["tracks"]], ["dsa", "core", "python", "design", "ai", "interview"])
        self.assertEqual([t["slug"] for t in roadmap["optional_tracks"]], ["java"])
        weeks = [w for m in roadmap["months"] for w in m["weeks"]]
        optional = [t for w in weeks for t in w["optional_topics"]]
        self.assertTrue(optional and all(t["optional"] and t["track"]["slug"] == "java" for t in optional))
        for slug in ("dsa", "core", "python", "design", "ai", "interview"):
            with self.subTest(track=slug):
                self.assertTrue(any(t["track"]["slug"] == slug for w in weeks for t in w["topics"]))
        java = self.client.get(f"/api/topics/{optional[0]['id']}/").json()
        self.assertTrue(java["optional"])
        self.assertTrue(java["tasks"] and all(t["optional"] for t in java["tasks"]))
        self.assertEqual(java["resources"][0]["site"], "GeeksforGeeks")
        self.assertEqual(len(java["videos"]), 3)
        required = next(t for w in weeks for t in w["topics"])
        sheet = self.client.get(f"/api/topics/{required['id']}/").json()
        self.assertFalse(sheet["optional"])
        self.assertEqual(sheet["resources"][0]["site"], "GeeksforGeeks")
        self.assertTrue(all(task["topic"]["gfg_url"].startswith("https://www.geeksforgeeks.org/") for task in sheet["tasks"]))


class ImporterTests(ScopedTestCase):
    CSV = (
        "Difficulty,Title,Frequency,Acceptance Rate,Link,Topics\n"
        'EASY,Two Sum,100.0,0.5,https://leetcode.com/problems/two-sum,"Array, Hash Table"\n'
        'HARD,Evil,50,0.5,javascript:alert(1),"Array"\n'
        'MEDIUM,Plain http,50,0.5,http://leetcode.com/problems/plain-http,"Array"\n'
        'IMPOSSIBLE,Bad level,50,0.5,https://leetcode.com/problems/bad-level,"Array"\n'
        'MEDIUM,Bad frequency,abc,0.5,https://leetcode.com/problems/bad-frequency,"Array"\n'
        'MEDIUM,Too frequent,101,0.5,https://leetcode.com/problems/too-frequent,"Array"\n'
        'MEDIUM,LRU Cache,87.9,0.5,https://leetcode.com/problems/lru-cache/,"Hash Table, Linked List, Design"\n'
    )
    NO_TOPICS = "Difficulty,Title,Frequency,Acceptance Rate,Link\nEASY,Two Sum,40,0.5,https://leetcode.com/problems/two-sum\n"

    def test_csv_parsing_keeps_only_valid_https_problem_links(self):
        problems = {}
        self.assertEqual(importer.parse_csv(self.CSV, "Amazon", "all", problems), 2)
        self.assertEqual(sorted(problems), ["lru-cache", "two-sum"])
        self.assertEqual(importer.parse_csv(self.NO_TOPICS, "Netflix", "30d", problems), 1)
        self.assertEqual(problems["two-sum"]["companies"], {"Amazon": {"all": 100.0}, "Netflix": {"30d": 40.0}})
        self.assertEqual(problems["two-sum"]["tags"], ["Array", "Hash Table"])
        with self.assertRaises(ValueError):
            importer.parse_csv("Name,Url\nx,y\n", "Amazon", "all", {})

    def test_premium_flags_page_through_the_problem_list(self):
        pages = [{"totalNum": 3, "data": [{"titleSlug": "a", "isPaidOnly": False}, {"titleSlug": "b", "isPaidOnly": True}]},
                 {"totalNum": 3, "data": [{"titleSlug": "c", "isPaidOnly": False}]}]
        sent = []

        def post(body):
            sent.append(json.loads(body)["variables"])
            return json.dumps({"data": {"questionList": pages[len(sent) - 1]}}).encode()

        self.assertEqual(importer.premium_flags(post, pause=0), {"a": False, "b": True, "c": False})
        self.assertEqual(sent, [{"skip": 0, "limit": 100}, {"skip": 2, "limit": 100}])

    def test_command_writes_atomically_and_keeps_old_data_on_failure(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        target = Path(folder.name) / "nested" / "questions.json"
        with override_settings(PREPTRACK_DATASET_PATH=target):
            with patch.object(importer, "fetch", return_value=self.CSV.encode()) as fetch, \
                 patch.object(importer, "premium_flags", return_value={"two-sum": False, "lru-cache": False}):
                call_command("import_question_dataset", stdout=StringIO())
            self.assertTrue(all(call.args[0].startswith(catalog.RAW_BASE) for call in fetch.call_args_list))
            self.assertEqual(fetch.call_count, len(catalog.COMPANIES) * len(catalog.WINDOWS))
            saved = json.loads(target.read_text())
            self.assertTrue(saved["premium_checked"])
            self.assertEqual([p["slug"] for p in saved["problems"]], ["lru-cache", "two-sum"])
            self.assertEqual(catalog.get("lc-lru-cache")["topic_slug"], "linked-list")
            before = target.read_text()
            with patch.object(importer, "fetch") as fetch:
                call_command("import_question_dataset", "--if-missing", stdout=StringIO())
                fetch.assert_not_called()
            with patch.object(importer, "fetch", side_effect=OSError("offline")), self.assertRaises(CommandError):
                call_command("import_question_dataset", stdout=StringIO())
            self.assertEqual(target.read_text(), before)
            self.assertEqual(list(target.parent.glob("*.tmp")), [])

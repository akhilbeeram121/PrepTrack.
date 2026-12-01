"""Opt-in production-bundle browser test; never uses or rebuilds the running planner."""
import os
import subprocess
import tempfile
from pathlib import Path
from unittest import skipUnless
from unittest.mock import patch

from django.conf import settings
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings

from planner.services import clock, planning, tutor, tutor_online
from .test_tutor import ollama_fixture


@skipUnless(os.environ.get("PREPTRACK_BROWSER_TESTS") == "1", "set PREPTRACK_BROWSER_TESTS=1 to run Chrome")
class TutorBrowserTests(StaticLiveServerTestCase):
    host = "127.0.0.1"

    @classmethod
    def setUpClass(cls):
        cls.frontend = settings.PROJECT_ROOT / "frontend"
        build = tempfile.TemporaryDirectory(prefix=".tutor-test-", dir=cls.frontend)
        cls.addClassCleanup(build.cleanup)
        dist = Path(build.name)
        subprocess.run(["npm", "run", "build", "--", "--outDir", str(dist)], cwd=cls.frontend, check=True, timeout=120)
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.ai_settings = Path(scratch.name) / "ai.json"
        config = override_settings(FRONTEND_DIST=dist, STATICFILES_DIRS=[dist], PREPTRACK_OLLAMA_MODEL="qwen2.5:3b",
                                   PREPTRACK_AI_SETTINGS_PATH=cls.ai_settings)
        config.enable()
        cls.addClassCleanup(config.disable)
        super().setUpClass()

    def test_desktop_and_touch_tutor(self):
        planning.start_fresh(clock.today())  # Django's isolated test database
        rejected = tutor.TutorIssue("bad_key", "Groq rejected the API key. Check that it is correct and active.")
        with ollama_fixture() as calls, patch.object(tutor_online, "_request", return_value={"items": [
            {"question_id": 123, "title": "Example community question", "owner": {"display_name": "Example author"}},
        ]}) as online, patch.object(tutor, "_provider_request", side_effect=rejected) as provider:
            subprocess.run(["node", "e2e/tutor.mjs"], cwd=self.frontend, env={**os.environ, "BASE_URL": self.live_server_url}, check=True, timeout=120)
        prompts = [body["messages"] for path, body in calls if path == "/api/chat"]
        self.assertEqual(len(prompts), 2)
        self.assertEqual(prompts[-1][-3:], [prompts[0][-1], {"role": "assistant", "content": "Keep the target inside [lo, hi).\n\nFor [2, 4, 8], inspecting 4 first rules out half the interval."}, {"role": "user", "content": "Another example?"}])
        online.assert_called_once_with("priority queues")
        self.assertEqual({c.args[0] for c in provider.call_args_list}, {"groq"}, "the key only ever goes to the provider it was saved for")
        self.assertNotIn("gsk_browser_test_key", self.ai_settings.read_text(), "removed keys are gone from disk")

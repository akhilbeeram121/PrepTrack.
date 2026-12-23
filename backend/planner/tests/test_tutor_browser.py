"""Opt-in production-bundle browser test; never uses or rebuilds the running planner."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from unittest import skipUnless
from unittest.mock import patch

from django.conf import settings
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings

from planner.models import AISettings
from planner.services import clock, planning, tutor, tutor_online

from .test_tutor import SAMPLE_ANSWER, freellmapi_fixture


@skipUnless(os.environ.get("PREPTRACK_BROWSER_TESTS") == "1", "set PREPTRACK_BROWSER_TESTS=1 to run Chrome")
class TutorBrowserTests(StaticLiveServerTestCase):
    host = "127.0.0.1"

    @classmethod
    def setUpClass(cls):
        cls.frontend = Path(os.environ.get("PREPTRACK_FRONTEND_DIR") or settings.PROJECT_ROOT / "frontend")
        build = tempfile.TemporaryDirectory(prefix=".tutor-test-", dir=cls.frontend)
        cls.addClassCleanup(build.cleanup)
        dist = Path(build.name)
        npm = shutil.which("npm") or "npm"
        subprocess.run([npm, "run", "build", "--", "--outDir", str(dist)], cwd=cls.frontend, check=True, timeout=120)
        config = override_settings(FRONTEND_DIST=dist, STATICFILES_DIRS=[dist])
        config.enable()
        cls.addClassCleanup(config.disable)
        super().setUpClass()

    def test_desktop_and_touch_tutor(self):
        planning.start_fresh(clock.today(), user=planning.local_user())  # Django's isolated test database
        rejected = tutor.TutorIssue("bad_key", "Groq rejected the API key. Check that it is correct and active.")
        real_request = tutor._provider_request
        providers = []

        def provider_request(provider, *args, **kwargs):
            providers.append(provider)
            if provider == "groq":
                raise rejected
            return real_request(provider, *args, **kwargs)

        with freellmapi_fixture() as (calls, url), patch.object(tutor_online, "_request", return_value={"items": [
            {"question_id": 123, "title": "Example community question", "owner": {"display_name": "Example author"}},
        ]}) as online, patch.object(tutor, "_provider_request", side_effect=provider_request):
            node = shutil.which("node") or "node"
            subprocess.run([node, "e2e/tutor.mjs"], cwd=self.frontend, env={**os.environ, "BASE_URL": self.live_server_url, "FREELLMAPI_URL": url},
                           check=True, timeout=180)
        chats = [c["body"]["messages"] for c in calls if c["path"] == "/v1/chat/completions"]
        self.assertGreaterEqual(len(chats), 2)
        self.assertEqual(chats[1][-3:], [chats[0][-1], {"role": "assistant", "content": SAMPLE_ANSWER}, {"role": "user", "content": "Another example?"}])
        self.assertTrue(all(c["body"]["model"] == "auto" for c in calls if c["path"] == "/v1/chat/completions"))
        online.assert_called_once_with("priority queues")
        self.assertEqual(set(providers), {"freellmapi", "groq"}, "each key only ever goes to the provider it was saved for")
        saved = AISettings.objects.get(user=planning.local_user())
        self.assertEqual(set(saved.key_by_provider), {"freellmapi"}, "the removed Groq key is gone")
        self.assertEqual(saved.provider, "freellmapi")

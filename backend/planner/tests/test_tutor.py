"""Tutor tests need no downloaded model, API key or internet connection.

Ollama is a disposable loopback fixture; API providers are a recorded fake connection.
Every test writes AI settings to its own temporary file, never backend/.ai_settings.json.
"""
import json
import ssl
import stat
import tempfile
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from unittest.mock import patch

from django.core.cache import cache
from django.middleware.csrf import get_token
from django.test import Client, RequestFactory, SimpleTestCase, override_settings

from planner.services import ai_config, tutor, tutor_online
from planner.services.tutor_resources import library

LOCAL_MODEL = {"model_info": {"general.architecture": "qwen2"}, "capabilities": ["completion"]}
SAMPLE_ANSWER = "Keep the target inside [lo, hi).\n\nFor [2, 4, 8], inspecting 4 first rules out half the interval."
TAGS = {"models": [{"name": "qwen2.5:3b"}, {"name": "llama3.2:3b"}, {"name": "gpt-oss:120b-cloud", "remote_host": "https://ollama.com:443"},
                   {"name": "remote-alias", "remote_model": "hosted"}]}
KEY = "gsk_TEST_1234567890abcdefWXYZ"


@contextmanager
def ollama_fixture():
    """Exercise the actual HTTP client against a disposable loopback protocol fixture."""
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, payload):
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(payload).encode())

        def do_GET(self):
            calls.append((self.path, None))
            self.reply(200, TAGS) if self.path == "/api/tags" else self.reply(404, {})

        def do_POST(self):
            calls.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            endpoints = {"/api/show": LOCAL_MODEL, "/api/chat": {"done": True, "message": {"role": "assistant", "content": SAMPLE_ANSWER}}}
            self.reply(200 if self.path in endpoints else 404, endpoints.get(self.path, {}))

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server, patch.object(tutor, "OLLAMA_PORT", 0):
        tutor.OLLAMA_PORT = server.server_port
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        try:
            yield calls
        finally:
            server.shutdown()
            thread.join()


class _Response:
    def __init__(self, status, payload):
        self.status = status
        self._raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()

    def read(self, amount=-1):
        return self._raw if amount < 0 else self._raw[:amount]


@contextmanager
def provider_fixture(*replies):
    """Replace HTTPSConnection with a recorder that answers from ``replies`` in order."""
    calls, queue = [], list(replies)

    class Connection:
        def __init__(self, host, port, timeout=None, context=None):
            self.host, self.port, self.timeout, self.context = host, port, timeout, context

        def request(self, method, path, body=None, headers=None):
            reply = queue[0]
            calls.append({"host": self.host, "port": self.port, "context": self.context, "method": method, "path": path,
                          "headers": dict(headers or {}), "body": json.loads(body) if body else None})
            if isinstance(reply, BaseException):
                queue.pop(0)
                raise reply

        def getresponse(self):
            return _Response(*queue.pop(0))

        def close(self):
            pass

    with patch.object(tutor, "HTTPSConnection", Connection):
        yield calls


@override_settings(PREPTRACK_OLLAMA_MODEL="qwen2.5:3b", CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "tutor-tests"}})
class TutorTests(SimpleTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.settings_file = Path(folder.name) / "ai.json"
        isolated = override_settings(PREPTRACK_AI_SETTINGS_PATH=self.settings_file)
        isolated.enable()
        self.addCleanup(isolated.disable)
        self.client = Client(enforce_csrf_checks=True)
        request = RequestFactory().get("/")
        self.token = get_token(request)
        self.client.cookies["csrftoken"] = request.META["CSRF_COOKIE"]
        cache.clear()

    def post(self, endpoint, data):
        return self.client.post("/api/tutor/" + endpoint + "/", data, content_type="application/json", HTTP_X_CSRFTOKEN=self.token)

    def configure(self, **data):
        response = self.client.patch("/api/tutor/config/", json.dumps(data), content_type="application/json", HTTP_X_CSRFTOKEN=self.token)
        self.assertEqual(response.status_code, 200, response.content)
        return response

    # ------------------------------------------------------------------ library and Ollama mode

    def test_topic_and_problem_retrieval(self):
        for query, expected in [("How do I solve Two Sum?", "Two Sum"), ("SQL joins", "Joins between tables"), ("explain Dijkstra", "Dijkstra"), ("DP", "Dynamic programming")]:
            with self.subTest(query=query):
                links = library(query)["resources"]
                # The topic's GeeksforGeeks reading may rank first; the specific match stays near the top.
                self.assertTrue(any(expected in link["title"] for link in links[:3]), [link["title"] for link in links[:3]])
                self.assertEqual(len({link["url"] for link in links}), len(links))
                self.assertTrue(all(link["url"].startswith("https://") for link in links))
        self.assertEqual(library("noSuchTopic999")["resources"], [])

    def test_chat_uses_native_api_and_bounded_conversation(self):
        history = [{"role": "user", "content": "Explain binary search"}, {"role": "assistant", "content": "Start with sorted data."}]
        with ollama_fixture() as calls:
            response = self.post("ask", {"question": "Another example?", "history": history, "host": "ignored", "model": "ignored"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["answer"], SAMPLE_ANSWER)
        self.assertEqual(response.json()["status"]["label"], "Local · qwen2.5:3b")
        self.assertEqual(response.json()["topics"][0]["name"], "Binary Search")
        self.assertEqual([path for path, _ in calls], ["/api/show", "/api/chat"])
        body = calls[-1][1]
        self.assertEqual(body["model"], "qwen2.5:3b")
        self.assertEqual(body["messages"][1:-1], history)
        self.assertEqual(body["messages"][-1], {"role": "user", "content": "Another example?"})
        self.assertIn("Binary Search", body["messages"][0]["content"])
        self.assertNotIn("tools", body)
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertFalse(self.settings_file.exists(), "Reading defaults never creates a settings file")

    def test_installed_local_models_exclude_cloud_and_remote_entries(self):
        with ollama_fixture() as calls:
            models = self.post("models", {"mode": "ollama"}).json()["models"]
            self.configure(ollama_model="llama3.2:3b")
            self.post("ask", {"question": "Explain heaps"})
        self.assertEqual(models, ["llama3.2:3b", "qwen2.5:3b"])
        self.assertEqual(calls[0], ("/api/tags", None))
        self.assertEqual(calls[-1][1]["model"], "llama3.2:3b")

    def test_chat_rejects_invalid_input_before_inference(self):
        with patch.object(tutor, "_post") as upstream:
            for payload in ({"question": "  "}, {"question": "a" * 2401}, {"question": "why", "history": [{"role": "system", "content": "anything"}]},
                            {"question": "why", "history": [{"role": "user", "content": "text"}] * 7}):
                self.assertEqual(self.post("ask", payload).status_code, 400)
            upstream.assert_not_called()

    def test_csrf_is_required_for_every_write(self):
        with patch.object(tutor, "_post") as upstream, patch.object(tutor_online, "search") as online, patch.object(tutor, "HTTPSConnection") as remote:
            for endpoint, payload in [("ask", {"question": "binary search"}), ("links", {"query": "graph", "online": True}),
                                      ("test", {}), ("models", {"mode": "api"})]:
                self.assertEqual(self.client.post(f"/api/tutor/{endpoint}/", payload, content_type="application/json").status_code, 403)
            response = self.client.patch("/api/tutor/config/", json.dumps({"api_key": KEY}), content_type="application/json")
            self.assertEqual(response.status_code, 403)
            upstream.assert_not_called()
            online.assert_not_called()
            remote.assert_not_called()
        self.assertFalse(self.settings_file.exists())

    def test_cloud_or_unverified_models_never_receive_a_question(self):
        for info in ({"remote_model": "hosted", **LOCAL_MODEL}, {"remote_host": "https://example.org", **LOCAL_MODEL},
                     {"capabilities": ["completion"]}, {**LOCAL_MODEL, "capabilities": ["embedding"]}):
            with self.subTest(info=info), patch.object(tutor, "_post", return_value=info) as upstream:
                reply = self.post("ask", {"question": "Explain SQL joins"}).json()
                self.assertIsNone(reply["answer"])
                self.assertTrue(reply["resources"])
                upstream.assert_called_once_with("/api/show", {"model": "qwen2.5:3b"}, timeout=4)
        # A cloud alias can be neither configured nor smuggled in through the settings file.
        self.assertEqual(self.client.patch("/api/tutor/config/", json.dumps({"ollama_model": "gpt-oss:120b-cloud"}), content_type="application/json",
                                           HTTP_X_CSRFTOKEN=self.token).status_code, 400)
        self.settings_file.write_text(json.dumps({"ollama_model": "some:cloud"}))
        self.assertEqual(ai_config.load()["ollama_model"], "qwen2.5:3b")
        with self.assertRaises(tutor.TutorIssue) as raised:
            tutor._verify_local("some:cloud")
        self.assertEqual(raised.exception.state, "not_local")

    def test_ollama_offline_and_timeout_preserve_library_links(self):
        for error, expected in [(ConnectionRefusedError(), "offline"), (TimeoutError(), "timeout")]:
            with self.subTest(state=expected), patch.object(tutor.HTTPConnection, "request", side_effect=error):
                data = self.post("ask", {"question": "DSA: sliding window"}).json()
                self.assertIsNone(data["answer"])
                self.assertEqual(data["status"]["state"], expected)
                self.assertTrue(data["resources"])

    def test_missing_model_malformed_output_and_redirect(self):
        with patch.object(tutor, "HTTPConnection") as connection:
            response = connection.return_value.getresponse.return_value
            for code, state in [(404, "missing_model"), (302, "unavailable")]:
                response.status = code
                self.assertEqual(self.client.get("/api/tutor/status/").json()["state"], state)
            self.assertEqual(connection.call_count, 2)
            connection.assert_called_with("127.0.0.1", 11434, timeout=4)
        with patch.object(tutor, "_post", side_effect=[LOCAL_MODEL, {"done": True, "message": {"content": ""}}]):
            reply = self.post("ask", {"question": "binary search"}).json()
            self.assertIsNone(reply["answer"])
            self.assertEqual(reply["status"]["state"], "unavailable")

    # ------------------------------------------------------------------ API-key mode

    def test_api_key_is_saved_privately_and_never_returned(self):
        with patch.object(tutor, "HTTPSConnection") as remote:
            saved = self.configure(mode="api", provider="groq", api_key=KEY)
            self.assertNotIn(KEY, saved.content.decode())
            groq = next(p for p in saved.json()["providers"] if p["id"] == "groq")
            self.assertEqual((groq["has_key"], groq["key_hint"], groq["key_source"]), (True, "…WXYZ", "saved"))
            self.assertEqual(stat.S_IMODE(self.settings_file.stat().st_mode), 0o600)
            self.assertEqual(json.loads(self.settings_file.read_text())["keys"], {"groq": KEY})
            for url in ("/api/tutor/config/", "/api/tutor/status/"):
                self.assertNotIn(KEY, self.client.get(url).content.decode())
            status = self.client.get("/api/tutor/status/").json()
            self.assertEqual((status["state"], status["mode"], status["label"]), ("ready", "api", "Groq · openai/gpt-oss-120b"))
            remote.assert_not_called()  # status checks never contact the provider
            removed = self.configure(remove_key=True).json()
            self.assertFalse(next(p for p in removed["providers"] if p["id"] == "groq")["has_key"])
            self.assertNotIn(KEY, self.settings_file.read_text())
            self.assertEqual(self.client.get("/api/tutor/status/").json()["state"], "needs_key")
            remote.assert_not_called()

    def test_invalid_settings_are_rejected_without_echoing_input(self):
        bad = [{"provider": "evil"}, {"api_key": "short"}, {"api_key": "gsk_abc\r\nX-Evil: 1"}, {"api_key": "has spaces in it"},
               {"ollama_model": "http://evil.example/model"}, {"model": "two words"}, {"mode": "cloud"}, {}, {"remove_key": False}]
        for payload in bad:
            with self.subTest(payload=payload):
                response = self.client.patch("/api/tutor/config/", json.dumps(payload), content_type="application/json", HTTP_X_CSRFTOKEN=self.token)
                self.assertEqual(response.status_code, 400)
                for value in payload.values():
                    if isinstance(value, str) and len(value) > 5:
                        self.assertNotIn(value, response.content.decode())
        self.assertFalse(self.settings_file.exists())

    def test_openai_style_chat_uses_the_fixed_provider_endpoint(self):
        self.configure(mode="api", provider="groq", model="openai/gpt-oss-20b", api_key=KEY)
        answer = {"choices": [{"message": {"content": "<think>scratch work</think>Use a hash map of complements."}, "finish_reason": "stop"}]}
        history = [{"role": "user", "content": "Two sum?"}, {"role": "user", "content": "Explain it again"}]
        with provider_fixture((200, answer)) as calls:
            reply = self.post("ask", {"question": "And the complexity?", "history": history}).json()
        self.assertEqual(reply["answer"], "Use a hash map of complements.")
        self.assertEqual(reply["status"]["label"], "Groq · openai/gpt-oss-20b")
        [call] = calls
        self.assertEqual((call["host"], call["port"], call["method"], call["path"]), ("api.groq.com", 443, "POST", "/openai/v1/chat/completions"))
        self.assertIsInstance(call["context"], ssl.SSLContext)
        self.assertEqual(call["context"].verify_mode, ssl.CERT_REQUIRED)
        self.assertEqual(call["headers"]["Authorization"], f"Bearer {KEY}")
        body = call["body"]
        self.assertEqual((body["model"], body["max_completion_tokens"]), ("openai/gpt-oss-20b", 2048))
        self.assertEqual([m["role"] for m in body["messages"]], ["system", "user"], "consecutive user turns are merged")
        self.assertIn("Explain it again", body["messages"][1]["content"])
        self.assertTrue(body["messages"][1]["content"].endswith("And the complexity?"))
        self.assertNotIn("tools", body)

    def test_anthropic_style_chat_and_truncation(self):
        self.configure(mode="api", provider="anthropic", model="claude-test", api_key=KEY)
        with provider_fixture((200, {"content": [{"type": "text", "text": "Heaps keep the minimum on top."}], "stop_reason": "max_tokens"})) as calls:
            reply = self.post("ask", {"question": "Explain heaps"}).json()
        self.assertTrue(reply["answer"].startswith("Heaps keep the minimum on top."))
        self.assertIn("Response limit reached", reply["answer"])
        call = calls[0]
        self.assertEqual((call["host"], call["path"]), ("api.anthropic.com", "/v1/messages"))
        self.assertEqual((call["headers"]["x-api-key"], call["headers"]["anthropic-version"]), (KEY, "2023-06-01"))
        self.assertNotIn("Authorization", call["headers"])
        self.assertIn("PrepTrack AI", call["body"]["system"])
        self.assertEqual(call["body"]["messages"], [{"role": "user", "content": "Explain heaps"}])

    def test_provider_failures_map_to_clear_states_and_never_echo_the_key(self):
        self.configure(mode="api", provider="openai", model="gpt-test", api_key=KEY)
        cases = [((401, {"error": {"message": f"Incorrect API key provided: {KEY}."}}), "bad_key"),
                 ((429, {"error": {"message": "Quota exceeded"}}), "rate_limited"),
                 ((404, {"error": {"message": "The model does not exist"}}), "missing_model"),
                 ((503, b"<html>down</html>"), "unavailable"),
                 (TimeoutError(), "timeout"), (ConnectionRefusedError(), "offline")]
        for reply, state in cases:
            with self.subTest(state=state), provider_fixture(reply):
                response = self.post("ask", {"question": "Explain tries"})
                body = response.json()
                self.assertIsNone(body["answer"])
                self.assertEqual(body["status"]["state"], state)
                self.assertTrue(body["resources"], "library links still work")
                self.assertNotIn(KEY, response.content.decode())
                self.assertNotIn("WXYZ", body["status"]["detail"])

    def test_first_question_picks_a_current_model_from_the_live_list(self):
        self.configure(mode="api", provider="gemini", api_key=KEY)
        listing = {"data": [{"id": "models/gemini-2.0-flash"}, {"id": "models/gemini-3-flash-preview"}, {"id": "models/gemini-3-flash"},
                            {"id": "models/gemini-3.1-flash-lite"}, {"id": "models/text-embedding-004"}, {"id": "models/gemini-3-flash-image"}]}
        chat = {"choices": [{"message": {"content": "Sure."}, "finish_reason": "stop"}]}
        with provider_fixture((200, listing), (200, chat)) as calls:
            reply = self.post("ask", {"question": "Explain graphs"}).json()
        self.assertEqual([(c["method"], c["path"]) for c in calls], [("GET", "/v1beta/openai/models"), ("POST", "/v1beta/openai/chat/completions")])
        self.assertEqual(calls[1]["body"]["model"], "gemini-3-flash")
        self.assertEqual(reply["status"]["model"], "gemini-3-flash")
        self.assertEqual(ai_config.load()["models"], {"gemini": "gemini-3-flash"})

    def test_connection_test_validates_openrouter_key_and_offers_free_models(self):
        self.configure(mode="api", provider="openrouter", api_key=KEY)
        free = {"prompt": "0", "completion": "0"}
        models = {"data": [{"id": "openrouter/free", "pricing": free, "architecture": {"output_modalities": ["text"]}},
                           {"id": "meta/llama-free:free", "pricing": free}, {"id": "vendor/paid-model", "pricing": {"prompt": "0.000001", "completion": "0.000002"}},
                           {"id": "google/music:free", "pricing": free, "architecture": {"output_modalities": ["text", "audio"]}}]}
        with provider_fixture((200, {"data": {"label": "key"}}), (200, models)) as calls:
            probe = self.post("test", {}).json()
        self.assertTrue(probe["ok"], probe)
        self.assertEqual(probe["models"], ["meta/llama-free:free", "openrouter/free"])
        self.assertEqual(probe["status"]["model"], "openrouter/free")
        self.assertEqual([c["path"] for c in calls], ["/api/v1/key", "/api/v1/models"])
        self.assertTrue(all(c["headers"]["Authorization"] == f"Bearer {KEY}" for c in calls))
        self.assertNotIn(KEY, json.dumps(probe))

    def test_connection_test_reports_a_rejected_key(self):
        self.configure(mode="api", provider="groq", api_key=KEY)
        with provider_fixture((401, {"error": {"message": "Invalid API Key"}})):
            probe = self.post("test", {}).json()
        self.assertFalse(probe["ok"])
        self.assertEqual(probe["status"]["state"], "bad_key")
        self.assertEqual(self.post("models", {"mode": "api", "provider": "anthropic"}).json()["models"], [], "no key, no request")

    def test_environment_key_is_used_but_never_shown(self):
        with patch.dict("os.environ", {"PREPTRACK_AI_API_KEY": KEY, "PREPTRACK_AI_PROVIDER": "groq"}):
            self.configure(mode="api", provider="groq")
            config = self.client.get("/api/tutor/config/")
            groq = next(p for p in config.json()["providers"] if p["id"] == "groq")
            self.assertEqual((groq["has_key"], groq["key_source"]), (True, "environment"))
            self.assertNotIn(KEY, config.content.decode())
            self.assertNotIn(KEY, self.settings_file.read_text())

    # ------------------------------------------------------------------ optional online search

    def test_online_requires_explicit_request_and_returns_canonical_links(self):
        supplied = {"items": [{"title": "Maps &amp; sets", "question_id": 123, "owner": {"display_name": "Example author"}, "link": "not trusted"}]}
        with patch.object(tutor_online, "_request", return_value=supplied) as external, patch.object(tutor, "_post") as model:
            self.assertTrue(self.post("links", {"query": "binary search"}).json()["resources"])
            external.assert_not_called()
            data = self.post("links", {"query": "maps", "online": True, "history": ["not sent"]}).json()
            external.assert_called_once_with("maps")
            self.assertEqual(data["online_resources"][0]["url"], "https://stackoverflow.com/questions/123")
            self.assertEqual(data["online_resources"][0]["title"], "Maps & sets")
            self.post("links", {"query": "maps", "online": True})
            external.assert_called_once()
            model.assert_not_called()

    def test_search_provider_failure_is_not_a_chat_failure(self):
        with patch.object(tutor_online, "_request", side_effect=TimeoutError()):
            body = self.post("links", {"query": "binary search", "online": True}).json()
        self.assertTrue(body["resources"])
        self.assertEqual(body["online_resources"], [])
        self.assertTrue(body["notice"])

"""PrepTrack AI tests need no API key or internet connection.

FreeLLMAPI is a disposable loopback HTTP fixture (the real client code connects to it);
other providers are a recorded fake connection. Settings live in the test database.
"""
import json
import socket
import ssl
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.middleware.csrf import get_token
from django.test import Client, RequestFactory, override_settings

from planner.models import AISettings
from planner.services import ai_config, tutor, tutor_online
from planner.services.planning import local_user
from planner.services.tutor_resources import library
from planner.tests.base import SUPABASE, MemberClient, ScopedTestCase, token_for

SAMPLE_ANSWER = "Keep the target inside [lo, hi).\n\nFor [2, 4, 8], inspecting 4 first rules out half the interval."
KEY = "gsk_TEST_1234567890abcdefWXYZ"
FREE_KEY = "freellmapi-test-unified-key-0000ABCD"
ROUTED = "groq/llama-3.3-70b-versatile"
MODELS = {"object": "list", "data": [{"id": "auto"}, {"id": "fusion"}, {"id": "auto:coding"}, {"id": ROUTED},
                                     {"id": "gemini-2.5-flash"}, {"id": "text-embedding-004"}]}


@contextmanager
def freellmapi_fixture(answer: str = SAMPLE_ANSWER):
    """A loopback stand-in for a FreeLLMAPI router: unified key, model list, chat, X-Routed-Via."""
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, payload, routed=None):
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            if routed:
                self.send_header("X-Routed-Via", routed)
            self.end_headers()
            self.wfile.write(json.dumps(payload).encode())

        def authorized(self):
            if self.headers.get("Authorization") != f"Bearer {FREE_KEY}":
                self.reply(401, {"error": {"message": "Invalid unified API key"}})
                return False
            return True

        def do_GET(self):
            calls.append({"method": "GET", "path": self.path, "host": self.headers.get("Host"), "body": None})
            if self.authorized():
                self.reply(200, MODELS) if self.path == "/v1/models?available=true" else self.reply(404, {})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            calls.append({"method": "POST", "path": self.path, "host": self.headers.get("Host"), "body": body})
            if self.authorized():
                if self.path != "/v1/chat/completions":
                    return self.reply(404, {})
                self.reply(200, {"choices": [{"message": {"role": "assistant", "content": answer}, "finish_reason": "stop"}]}, ROUTED)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        try:
            yield calls, f"http://127.0.0.1:{server.server_port}/v1"
        finally:
            server.shutdown()
            thread.join()


class _Response:
    def __init__(self, status, payload, headers=None):
        self.status = status
        self._raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self._headers = headers or {}

    def read(self, amount=-1):
        return self._raw if amount < 0 else self._raw[:amount]

    def getheader(self, name, default=None):
        return self._headers.get(name, default)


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


def _addrinfo(*ips):
    return [(socket.AF_INET6 if ":" in ip else socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 443)) for ip in ips]


class TutorTests(ScopedTestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        request = RequestFactory().get("/")
        self.token = get_token(request)
        self.client.cookies["csrftoken"] = request.META["CSRF_COOKIE"]

    def post(self, endpoint, data):
        return self.client.post("/api/tutor/" + endpoint + "/", data, content_type="application/json", HTTP_X_CSRFTOKEN=self.token)

    def patch_config(self, data):
        return self.client.patch("/api/tutor/config/", json.dumps(data), content_type="application/json", HTTP_X_CSRFTOKEN=self.token)

    def configure(self, **data):
        response = self.patch_config(data)
        self.assertEqual(response.status_code, 200, response.content)
        return response

    # ------------------------------------------------------------------ library

    def test_topic_and_problem_retrieval(self):
        for query, expected in [("How do I solve Two Sum?", "Two Sum"), ("SQL joins", "Joins between tables"), ("explain Dijkstra", "Dijkstra"), ("DP", "Dynamic programming")]:
            with self.subTest(query=query):
                links = library(query)["resources"]
                # The topic's GeeksforGeeks reading may rank first; the specific match stays near the top.
                self.assertTrue(any(expected in link["title"] for link in links[:3]), [link["title"] for link in links[:3]])
                self.assertEqual(len({link["url"] for link in links}), len(links))
                self.assertTrue(all(link["url"].startswith("https://") for link in links))
        self.assertEqual(library("noSuchTopic999")["resources"], [])
        self.assertTrue(library("Spring Boot REST controllers")["topics"], "Java stack topics are searchable too")

    # ------------------------------------------------------------------ FreeLLMAPI (default provider)

    def test_freellmapi_is_the_default_with_auto_modes_and_an_install_link(self):
        config = self.client.get("/api/tutor/config/").json()
        self.assertEqual(config["provider"], "freellmapi")
        free = config["providers"][0]
        self.assertEqual(free["id"], "freellmapi")
        self.assertEqual((free["install_url"], free["default_base_url"], free["default_model"]),
                         (ai_config.FREELLMAPI_INSTALL, "http://localhost:3001/v1", "auto"))
        self.assertEqual([m["id"] for m in free["auto_models"]],
                         ["auto", "auto:smart", "auto:fast", "auto:reliable", "auto:balanced", "auto:cheap", "fusion"])
        self.assertNotIn("ollama", json.dumps(config).lower(), "Ollama is gone from PrepTrack AI")
        status = self.client.get("/api/tutor/status/").json()
        self.assertEqual((status["state"], status["label"]), ("needs_key", "FreeLLMAPI · auto"))
        self.assertIn("unified key", status["detail"])

    def test_freellmapi_answers_through_the_unified_key(self):
        history = [{"role": "user", "content": "Explain binary search"}, {"role": "assistant", "content": "Start with sorted data."}]
        with freellmapi_fixture() as (calls, url):
            self.configure(base_url=url, api_key=FREE_KEY)
            response = self.post("ask", {"question": "Another example?", "history": history, "model": "ignored"})
        body = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(body["answer"], SAMPLE_ANSWER)
        self.assertEqual((body["status"]["model"], body["status"]["routed_via"]), ("auto", ROUTED))
        self.assertEqual(body["topics"][0]["name"], "Binary Search")
        [call] = calls
        self.assertEqual((call["method"], call["path"]), ("POST", "/v1/chat/completions"))
        self.assertTrue(call["host"].startswith("127.0.0.1:"))
        self.assertEqual(call["body"]["model"], "auto")
        self.assertEqual(call["body"]["messages"][1:-1], history)
        self.assertEqual(call["body"]["messages"][-1], {"role": "user", "content": "Another example?"})
        self.assertNotIn("tools", call["body"])
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertNotIn(FREE_KEY, response.content.decode())

    def test_freellmapi_model_finder_offers_auto_modes_first(self):
        with freellmapi_fixture() as (calls, url):
            self.configure(base_url=url, api_key=FREE_KEY)
            models = self.post("models", {}).json()["models"]
            probe = self.post("test", {}).json()
            self.configure(model="auto:fast")
            self.post("ask", {"question": "Explain heaps"})
        self.assertEqual(models[:7], ["auto", "auto:smart", "auto:fast", "auto:reliable", "auto:balanced", "auto:cheap", "fusion"])
        self.assertIn(ROUTED, models)
        self.assertIn("auto:coding", models, "named FreeLLMAPI profiles are offered too")
        self.assertNotIn("text-embedding-004", models)
        self.assertTrue(probe["ok"], probe)
        self.assertEqual(probe["status"]["model"], "auto")
        self.assertEqual(calls[-1]["body"]["model"], "auto:fast")
        self.assertEqual([c["path"] for c in calls[:2]], ["/v1/models?available=true", "/v1/models?available=true"])

    def test_freellmapi_wrong_key_and_offline_router(self):
        with freellmapi_fixture() as (_, url):
            self.configure(base_url=url, api_key="freellmapi-wrong-key-123456")
            rejected = self.post("ask", {"question": "Explain tries"}).json()
        self.assertEqual(rejected["status"]["state"], "bad_key")
        self.assertTrue(rejected["resources"], "library links still work")
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            closed = probe.getsockname()[1]
        self.configure(base_url=f"http://127.0.0.1:{closed}/v1")
        offline = self.post("ask", {"question": "Explain tries"}).json()
        self.assertEqual(offline["status"]["state"], "offline")
        self.assertIn("FreeLLMAPI", offline["status"]["detail"])

    def test_freellmapi_url_is_validated(self):
        for bad in ("ftp://localhost:3001/v1", "http://user:secret@localhost:3001/v1", "http://localhost:3001/v1?x=1",
                    "http://localhost:3001/v1#x", "javascript:alert(1)", "http://[::1/v1", "http://localhost:99999/v1",
                    "http://localhost/v1/../admin", "localhost:3001"):
            with self.subTest(url=bad):
                self.assertEqual(self.patch_config({"base_url": bad}).status_code, 400)
        saved = self.configure(base_url="http://LocalHost:3001/").json()
        self.assertEqual(saved["providers"][0]["base_url"], "http://localhost:3001/v1")
        self.assertEqual(self.configure(base_url="").json()["providers"][0]["base_url"], "http://localhost:3001/v1")

    def test_local_mode_still_refuses_link_local_and_metadata_addresses(self):
        self.configure(base_url="http://169.254.169.254/v1", api_key=FREE_KEY)
        with patch.object(tutor.socket, "create_connection") as connect:
            reply = self.post("ask", {"question": "Explain graphs"}).json()
        self.assertEqual(reply["status"]["state"], "blocked_url")
        connect.assert_not_called()

    # ------------------------------------------------------------------ other providers

    def test_api_key_is_encrypted_and_never_returned(self):
        with patch.object(tutor, "HTTPSConnection") as remote:
            saved = self.configure(provider="groq", api_key=KEY)
            self.assertNotIn(KEY, saved.content.decode())
            groq = next(p for p in saved.json()["providers"] if p["id"] == "groq")
            self.assertEqual((groq["has_key"], groq["key_hint"], groq["key_source"]), (True, "…WXYZ", "saved"))
            stored = AISettings.objects.get(user=local_user()).key_by_provider["groq"]
            self.assertNotIn(KEY, stored, "keys are encrypted at rest")
            self.assertEqual(ai_config._open(stored), KEY)
            for url in ("/api/tutor/config/", "/api/tutor/status/"):
                self.assertNotIn(KEY, self.client.get(url).content.decode())
            status = self.client.get("/api/tutor/status/").json()
            self.assertEqual((status["state"], status["label"]), ("ready", "Groq · openai/gpt-oss-120b"))
            remote.assert_not_called()  # status checks never contact the provider
            removed = self.configure(remove_key=True).json()
            self.assertFalse(next(p for p in removed["providers"] if p["id"] == "groq")["has_key"])
            self.assertNotIn("groq", AISettings.objects.get(user=local_user()).key_by_provider)
            self.assertEqual(self.client.get("/api/tutor/status/").json()["state"], "needs_key")
            remote.assert_not_called()

    def test_a_key_saved_under_another_secret_is_ignored(self):
        self.configure(provider="groq", api_key=KEY)
        with override_settings(PREPTRACK_ENCRYPTION_KEY=ai_config.Fernet.generate_key().decode()):
            groq = next(p for p in self.client.get("/api/tutor/config/").json()["providers"] if p["id"] == "groq")
        self.assertFalse(groq["has_key"])

    def test_invalid_settings_are_rejected_without_echoing_input(self):
        self.assertEqual(self.patch_config({"provider": "ollama"}).status_code, 400, "Ollama is no longer a provider")
        bad = [{"provider": "evil"}, {"api_key": "short"}, {"api_key": "gsk_abc\r\nX-Evil: 1"},
               {"api_key": "has spaces in it"}, {"model": "two words"}, {}, {"remove_key": False}]
        for payload in bad:
            with self.subTest(payload=payload):
                response = self.patch_config(payload)
                self.assertEqual(response.status_code, 400)
                for value in payload.values():
                    if isinstance(value, str) and len(value) > 5:
                        self.assertNotIn(value, response.content.decode())
        self.assertFalse(AISettings.objects.exclude(key_by_provider={}).exists())

    def test_openai_style_chat_uses_the_fixed_provider_endpoint(self):
        self.configure(provider="groq", model="openai/gpt-oss-20b", api_key=KEY)
        answer = {"choices": [{"message": {"content": "<think>scratch work</think>Use a hash map of complements."}, "finish_reason": "stop"}]}
        history = [{"role": "user", "content": "Two sum?"}, {"role": "user", "content": "Explain it again"}]
        with provider_fixture((200, answer)) as calls:
            reply = self.post("ask", {"question": "And the complexity?", "history": history}).json()
        self.assertEqual(reply["answer"], "Use a hash map of complements.")
        self.assertEqual(reply["status"]["label"], "Groq · openai/gpt-oss-20b")
        self.assertNotIn("routed_via", reply["status"])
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
        self.configure(provider="anthropic", model="claude-test", api_key=KEY)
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
        self.configure(provider="openai", model="gpt-test", api_key=KEY)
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
        self.configure(provider="gemini", api_key=KEY)
        listing = {"data": [{"id": "models/gemini-2.0-flash"}, {"id": "models/gemini-3-flash-preview"}, {"id": "models/gemini-3-flash"},
                            {"id": "models/gemini-3.1-flash-lite"}, {"id": "models/text-embedding-004"}, {"id": "models/gemini-3-flash-image"}]}
        chat = {"choices": [{"message": {"content": "Sure."}, "finish_reason": "stop"}]}
        with provider_fixture((200, listing), (200, chat)) as calls:
            reply = self.post("ask", {"question": "Explain graphs"}).json()
        self.assertEqual([(c["method"], c["path"]) for c in calls], [("GET", "/v1beta/openai/models"), ("POST", "/v1beta/openai/chat/completions")])
        self.assertEqual(calls[1]["body"]["model"], "gemini-3-flash")
        self.assertEqual(reply["status"]["model"], "gemini-3-flash")
        self.assertEqual(ai_config.load(local_user())["models"], {"gemini": "gemini-3-flash"})

    def test_connection_test_validates_openrouter_key_and_offers_free_models(self):
        self.configure(provider="openrouter", api_key=KEY)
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
        self.configure(provider="groq", api_key=KEY)
        with provider_fixture((401, {"error": {"message": "Invalid API Key"}})):
            probe = self.post("test", {}).json()
        self.assertFalse(probe["ok"])
        self.assertEqual(probe["status"]["state"], "bad_key")
        self.assertEqual(self.post("models", {"provider": "anthropic"}).json()["models"], [], "no key, no request")

    def test_environment_key_is_used_locally_but_never_shown(self):
        with patch.dict("os.environ", {"PREPTRACK_AI_API_KEY": KEY, "PREPTRACK_AI_PROVIDER": "groq"}):
            self.configure(provider="groq")
            config = self.client.get("/api/tutor/config/")
            groq = next(p for p in config.json()["providers"] if p["id"] == "groq")
            self.assertEqual((groq["has_key"], groq["key_source"]), (True, "environment"))
            self.assertNotIn(KEY, config.content.decode())
            self.assertEqual(AISettings.objects.get(user=local_user()).key_by_provider, {})

    def test_one_question_at_a_time_per_learner(self):
        self.configure(provider="groq", api_key=KEY)
        user = local_user()
        self.assertTrue(tutor._acquire(user.pk))
        try:
            with provider_fixture() as calls:
                reply = self.post("ask", {"question": "Explain heaps"}).json()
            self.assertEqual(reply["status"]["state"], "busy")
            self.assertEqual(calls, [])
        finally:
            tutor._release(user.pk)

    def test_csrf_is_required_for_every_write(self):
        with patch.object(tutor_online, "search") as online, patch.object(tutor, "HTTPSConnection") as remote, \
                patch.object(tutor, "HTTPConnection") as plain:
            for endpoint, payload in [("ask", {"question": "binary search"}), ("links", {"query": "graph", "online": True}),
                                      ("test", {}), ("models", {})]:
                self.assertEqual(self.client.post(f"/api/tutor/{endpoint}/", payload, content_type="application/json").status_code, 403)
            response = self.client.patch("/api/tutor/config/", json.dumps({"api_key": KEY}), content_type="application/json")
            self.assertEqual(response.status_code, 403)
            online.assert_not_called()
            remote.assert_not_called()
            plain.assert_not_called()
        self.assertFalse(AISettings.objects.exclude(key_by_provider={}).exists())

    # ------------------------------------------------------------------ optional online search

    def test_online_requires_explicit_request_and_returns_canonical_links(self):
        supplied = {"items": [{"title": "Maps &amp; sets", "question_id": 123, "owner": {"display_name": "Example author"}, "link": "not trusted"}]}
        with patch.object(tutor_online, "_request", return_value=supplied) as external, patch.object(tutor, "_api_chat") as model:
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


@override_settings(**SUPABASE)
class HostedTutorTests(ScopedTestCase):
    """Online (multi-user) PrepTrack: signed-in learners, private keys and an SSRF guard."""

    def setUp(self):
        self.alice = MemberClient(token_for(email="alice@example.com"))
        self.bob = MemberClient(token_for(email="bob@example.com"))

    def ask(self, client=None):
        return (client or self.alice).send("post", "/api/tutor/ask/", {"question": "Explain graphs"}).json()

    def test_sign_in_is_required(self):
        anonymous = Client()
        for method, path in (("get", "/api/tutor/config/"), ("get", "/api/tutor/status/"), ("post", "/api/tutor/ask/")):
            with self.subTest(path=path):
                response = anonymous.get(path) if method == "get" else anonymous.post(path, "{}", content_type="application/json")
                self.assertEqual(response.status_code, 401)
                self.assertIn("Bearer", response["WWW-Authenticate"])

    def test_keys_are_private_to_each_learner(self):
        self.assertEqual(self.alice.send("patch", "/api/tutor/config/", {"provider": "groq", "api_key": KEY}).status_code, 200)
        bob = self.bob.get("/api/tutor/config/").json()
        self.assertEqual(bob["provider"], "freellmapi")
        self.assertFalse(any(p["has_key"] for p in bob["providers"]))
        self.assertTrue(bob["hosted"])

    def test_environment_keys_are_ignored_when_hosted(self):
        with patch.dict("os.environ", {"PREPTRACK_AI_API_KEY": KEY, "PREPTRACK_AI_PROVIDER": "freellmapi"}):
            self.assertEqual(self.alice.get("/api/tutor/status/").json()["state"], "needs_key")

    def test_freellmapi_needs_a_public_https_address(self):
        response = self.alice.send("patch", "/api/tutor/config/", {"base_url": "http://localhost:3001/v1"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("https://", response.content.decode())
        saved = self.alice.send("patch", "/api/tutor/config/", {"base_url": "https://router.example.com/v1", "api_key": FREE_KEY})
        self.assertEqual(saved.status_code, 200)
        for ips in (("127.0.0.1",), ("10.0.0.5",), ("169.254.169.254",), ("93.184.216.34", "192.168.1.4"), ("::1",), ("::ffff:127.0.0.1",)):
            with self.subTest(ips=ips), patch.object(tutor.socket, "getaddrinfo", return_value=_addrinfo(*ips)), \
                    patch.object(tutor.socket, "create_connection") as connect:
                reply = self.ask()
                self.assertEqual(reply["status"]["state"], "blocked_url")
                connect.assert_not_called()

    def test_freellmapi_connects_only_to_the_vetted_address(self):
        self.alice.send("patch", "/api/tutor/config/", {"base_url": "https://router.example.com/v1", "api_key": FREE_KEY})
        with patch.object(tutor.socket, "getaddrinfo", return_value=_addrinfo("93.184.216.34")) as resolve, \
                patch.object(tutor.socket, "create_connection", side_effect=ConnectionRefusedError()) as connect:
            reply = self.ask()
        resolve.assert_called_once_with("router.example.com", 443, type=socket.SOCK_STREAM)
        self.assertEqual(connect.call_args.args[0], ("93.184.216.34", 443))
        self.assertEqual(reply["status"]["state"], "offline")
        with patch.object(tutor.socket, "getaddrinfo", side_effect=socket.gaierror()):
            self.assertEqual(self.ask()["status"]["state"], "offline")

    def test_a_disabled_account_is_refused(self):
        self.alice.get("/api/tutor/status/")
        get_user_model().objects.filter(email="alice@example.com").update(is_active=False)
        self.assertEqual(self.alice.get("/api/tutor/status/").status_code, 401)

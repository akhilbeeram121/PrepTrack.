"""The same-origin relay for Supabase Auth. Supabase itself is never contacted: the TLS
connection is faked and every forwarded request is recorded."""
import json
from http.client import HTTPException
from unittest.mock import patch

from django.test import Client, override_settings

from planner import auth_proxy
from planner.tests.base import SUPABASE, ScopedTestCase

JSON = "application/json"


class FakeUpstream:
    """Stands in for http.client.HTTPSConnection; answers with a canned status and body."""

    def __init__(self):
        self.calls: list[dict] = []
        self.status = 200
        self.body = b'{"access_token":"a.b.c","token_type":"bearer"}'
        self.content_type = JSON
        self.fail: Exception | None = None

    def __call__(self, host, port, timeout, context):
        self.calls.append({"host": host, "port": port})
        return self

    def request(self, method, path, body, headers):
        if self.fail:
            raise self.fail
        self.calls[-1].update(method=method, path=path, body=body, headers=headers)

    def getresponse(self):
        upstream = self

        class Response:
            status = upstream.status

            def read(self, n):
                return upstream.body[:n]

            def getheader(self, name):
                return upstream.content_type if name == "Content-Type" else None

        return Response()

    def close(self):
        pass


@override_settings(**SUPABASE)
class AuthProxyTests(ScopedTestCase):
    def setUp(self):
        self.upstream = FakeUpstream()
        patcher = patch.object(auth_proxy, "HTTPSConnection", self.upstream)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = Client()

    def sign_in(self, **headers):
        return self.client.post("/api/auth/v1/token?grant_type=password", '{"email":"a@users.preptrack.invalid","password":"pw"}',
                                content_type=JSON, **headers)

    def test_sign_in_is_relayed_to_supabase_with_the_servers_public_key(self):
        response = self.sign_in(HTTP_X_SUPABASE_API_VERSION="2024-01-01", HTTP_APIKEY="whatever-the-browser-sent",
                                HTTP_AUTHORIZATION="Bearer public-anon-key")
        self.assertEqual((response.status_code, response["Content-Type"], response["Cache-Control"]), (200, JSON, "no-store"))
        self.assertEqual(json.loads(response.content)["access_token"], "a.b.c")
        call = self.upstream.calls[0]
        self.assertEqual((call["host"], call["port"], call["method"], call["path"]), ("project.supabase.co", 443, "POST", "/auth/v1/token?grant_type=password"))
        self.assertEqual(json.loads(call["body"])["password"], "pw")
        self.assertEqual(call["headers"]["apikey"], "public-anon-key", "the server's anon key, never the browser's header")
        self.assertEqual(call["headers"]["Authorization"], "Bearer public-anon-key")
        self.assertEqual(call["headers"]["X-Supabase-Api-Version"], "2024-01-01")
        self.assertNotIn("Cookie", call["headers"])

    def test_upstream_errors_pass_through_unchanged(self):
        self.upstream.status, self.upstream.body = 400, b'{"code":400,"error_code":"invalid_credentials","msg":"Invalid login credentials"}'
        response = self.sign_in()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(json.loads(response.content)["error_code"], "invalid_credentials")

    def test_refresh_sign_out_and_account_endpoints_are_relayed(self):
        self.client.post("/api/auth/v1/token?grant_type=refresh_token", '{"refresh_token":"r"}', content_type=JSON)
        self.client.post("/api/auth/v1/logout", "", content_type=JSON, HTTP_AUTHORIZATION="Bearer a.b.c")
        self.client.get("/api/auth/v1/user", HTTP_AUTHORIZATION="Bearer a.b.c")
        self.client.put("/api/auth/v1/user", '{"password":"new"}', content_type=JSON, HTTP_AUTHORIZATION="Bearer a.b.c")
        self.assertEqual([(c["method"], c["path"]) for c in self.upstream.calls],
                         [("POST", "/auth/v1/token?grant_type=refresh_token"), ("POST", "/auth/v1/logout"), ("GET", "/auth/v1/user"), ("PUT", "/auth/v1/user")])
        self.assertEqual(self.upstream.calls[1]["body"], b"{}")
        self.assertIsNone(self.upstream.calls[2]["body"])

    def test_only_the_sign_in_endpoints_exist(self):
        cases = [
            ("post", "/api/auth/v1/admin/users", 404),  # admin API: not a slug, not routed at all
            ("post", "/api/auth/v1/signup", 404),  # accounts are created by PrepTrack's own form
            ("get", "/api/auth/v1/token", 404),  # wrong method
            ("delete", "/api/auth/v1/user", 405),
            ("post", "/api/auth/v1/token?grant_type=id_token", 400),
            ("post", "/api/auth/v1/token?grant_type=password&redirect_to=https://evil.example", 400),
            ("post", "/api/auth/v1/token", 400),
            ("get", "/api/auth/v1/user?select=*", 400),
        ]
        for method, path, expected in cases:
            with self.subTest(path=path):
                response = self.client.generic(method.upper(), path, "{}" if method != "get" else "", content_type=JSON)
                self.assertEqual(response.status_code, expected)
        self.assertEqual(self.upstream.calls, [], "nothing was forwarded")

    def test_bad_input_is_refused_before_forwarding(self):
        self.assertEqual(self.client.post("/api/auth/v1/token?grant_type=password", "a=b", content_type="application/x-www-form-urlencoded").status_code, 415)
        self.assertEqual(self.client.post("/api/auth/v1/token?grant_type=password", "x" * (auth_proxy.MAX_BODY + 1), content_type=JSON).status_code, 413)
        self.assertEqual(self.sign_in(HTTP_AUTHORIZATION="Basic dXNlcjpwdw==").status_code, 400)
        self.assertEqual(self.sign_in(HTTP_AUTHORIZATION="Bearer " + "x" * auth_proxy.MAX_TOKEN_LENGTH).status_code, 400)
        self.assertEqual(self.upstream.calls, [])
        self.sign_in(HTTP_X_SUPABASE_API_VERSION="<script>")
        self.assertNotIn("X-Supabase-Api-Version", self.upstream.calls[0]["headers"], "unexpected header values are dropped, not forwarded")

    def test_unreachable_or_odd_upstream_becomes_a_clear_502(self):
        self.upstream.fail = HTTPException("boom")
        response = self.sign_in()
        self.assertEqual(response.status_code, 502)
        self.assertIn("sign-in service", json.loads(response.content)["msg"])
        self.upstream.fail = None
        self.upstream.content_type, self.upstream.body = "text/html", b"<html>blocked</html>"
        self.assertEqual(self.sign_in().status_code, 502)
        self.upstream.content_type, self.upstream.body = JSON, b"x" * (auth_proxy.MAX_RESPONSE + 1)
        self.assertEqual(self.sign_in().status_code, 502)

    def test_rate_limited_per_client_address(self):
        limit = int(auth_proxy.AuthProxyThrottle().get_rate().split("/")[0])
        for _ in range(limit):
            self.assertEqual(self.sign_in().status_code, 200)
        self.assertEqual(self.sign_in().status_code, 429)
        self.assertEqual(Client(REMOTE_ADDR="10.9.8.7").post("/api/auth/v1/logout", "", content_type=JSON).status_code, 200, "another address is unaffected")

    def test_relay_does_not_exist_in_local_mode(self):
        with override_settings(PREPTRACK_AUTH="local", SUPABASE_URL=""):
            self.assertEqual(self.sign_in().status_code, 404)
        self.assertEqual(self.upstream.calls, [])

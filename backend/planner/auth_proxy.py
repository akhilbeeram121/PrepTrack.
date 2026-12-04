"""Same-origin relay for the browser's Supabase Auth calls.

Some Indian ISPs block ``*.supabase.co`` at the DNS level, so a browser talking to Supabase
directly fails with a network error before sign-in even starts. The web app therefore sends
its sign-in traffic to ``/api/auth/v1/…`` on PrepTrack's own domain and this module forwards
it to Supabase Auth over verified TLS from the server, which is not blocked.

The relay is deliberately narrow: only the handful of GoTrue endpoints the sign-in flow uses,
only JSON, bounded request and response sizes, rate-limited per client address, and the
server's own public (anon) API key is always used, so the relay can't be pointed at admin
endpoints or used with other keys. Tokens issued by Supabase are unchanged, so the normal
``Authorization: Bearer`` verification on every other API call is unaffected.
"""
from __future__ import annotations

import re
from http.client import HTTPException, HTTPSConnection
from urllib.parse import parse_qs, urlsplit

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.throttling import AnonRateThrottle

from .auth import MAX_TOKEN_LENGTH
from .services import https

# GoTrue endpoints the browser needs: sign in / refresh, sign out, read and update the account.
ALLOWED = {
    "token": {"POST"},
    "logout": {"POST"},
    "user": {"GET", "PUT"},
}
ALLOWED_GRANTS = {"password", "refresh_token"}
MAX_BODY = 16 * 1024
MAX_RESPONSE = 256 * 1024
_API_VERSION = re.compile(r"\d{4}-\d{2}-\d{2}")
_BEARER = re.compile(r"Bearer [A-Za-z0-9._~+/=-]+")


class AuthProxyThrottle(AnonRateThrottle):
    scope = "auth_proxy"


def _error(message: str, status: int, code: str = "proxy_error") -> JsonResponse:
    # Shaped like a GoTrue error so supabase-js shows the message to the learner.
    return JsonResponse({"code": status, "error_code": code, "msg": message}, status=status, headers={"Cache-Control": "no-store"})


@api_view(["GET", "POST", "PUT"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AuthProxyThrottle])
def forward(request, endpoint: str):
    if settings.PREPTRACK_AUTH != "supabase":
        return _error("Not found.", 404, "not_found")
    methods = ALLOWED.get(endpoint)
    if not methods or request.method not in methods:
        return _error("Not found.", 404, "not_found")

    # Query string: only the grant type on /token, nothing anywhere else.
    query = ""
    if endpoint == "token":
        params = parse_qs(request.META.get("QUERY_STRING", ""), keep_blank_values=True)
        grant = params.get("grant_type", [""])[0]
        if set(params) != {"grant_type"} or grant not in ALLOWED_GRANTS:
            return _error("Unsupported sign-in request.", 400, "bad_request")
        query = f"?grant_type={grant}"
    elif request.META.get("QUERY_STRING"):
        return _error("Unsupported sign-in request.", 400, "bad_request")

    body = None
    if request.method in ("POST", "PUT"):
        raw = request.body
        if len(raw) > MAX_BODY:
            return _error("Request too large.", 413, "too_large")
        content_type = (request.content_type or "").split(";")[0].strip().lower()
        if raw and content_type != "application/json":
            return _error("JSON only.", 415, "unsupported_media_type")
        body = raw or b"{}"

    headers = {
        "apikey": settings.SUPABASE_ANON_KEY,
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": "PrepTrack/1.0",
    }
    authorization = request.headers.get("Authorization", "")
    if authorization:
        if len(authorization) > MAX_TOKEN_LENGTH or not _BEARER.fullmatch(authorization):
            return _error("Invalid Authorization header.", 400, "bad_request")
        headers["Authorization"] = authorization
    api_version = request.headers.get("X-Supabase-Api-Version", "")
    if _API_VERSION.fullmatch(api_version):
        headers["X-Supabase-Api-Version"] = api_version

    # Fixed host from settings over verified TLS; http.client never follows redirects.
    conn = HTTPSConnection(urlsplit(settings.SUPABASE_URL).hostname, 443, timeout=15, context=https.context())
    try:
        conn.request(request.method, f"/auth/v1/{endpoint}{query}", body, headers)
        upstream = conn.getresponse()
        payload = upstream.read(MAX_RESPONSE + 1)
        if len(payload) > MAX_RESPONSE:
            return _error("Sign-in service returned an unexpected response.", 502, "bad_gateway")
        upstream_type = (upstream.getheader("Content-Type") or "").split(";")[0].strip().lower()
        if payload and upstream_type != "application/json":
            return _error("Sign-in service returned an unexpected response.", 502, "bad_gateway")
        response = HttpResponse(payload, status=upstream.status, content_type="application/json")
    except (OSError, HTTPException):
        return _error("Couldn't reach the sign-in service. Please try again.", 502, "bad_gateway")
    finally:
        conn.close()
    response["Cache-Control"] = "no-store"
    return response

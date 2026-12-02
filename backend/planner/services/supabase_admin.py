"""Server-side calls to Supabase Auth: create username accounts, check and reset passwords.

Uses the project's secret key, which never leaves this server. The host is the configured
SUPABASE_URL over verified TLS; http.client never follows redirects.
"""
from __future__ import annotations

import json
from http.client import HTTPException, HTTPSConnection
from urllib.parse import urlsplit

from django.conf import settings

from . import https

_MAX = 256 * 1024


class AuthAdminError(Exception):
    def __init__(self, message: str, status: int = 502, code: str = ""):
        super().__init__(message)
        self.status = status
        self.code = code


def configured() -> bool:
    return settings.PREPTRACK_AUTH == "supabase" and bool(settings.SUPABASE_SECRET_KEY)


def login_email(username: str) -> str:
    return f"{username}@{settings.PREPTRACK_LOGIN_DOMAIN}"


def _request(method: str, path: str, body: dict | None = None, *, admin: bool = True) -> tuple[int, dict]:
    key = settings.SUPABASE_SECRET_KEY if admin else settings.SUPABASE_ANON_KEY
    headers = {"apikey": key, "Accept": "application/json", "User-Agent": "PrepTrack/1.0"}
    if admin:
        headers["Authorization"] = f"Bearer {key}"
    payload = None
    if body is not None:
        payload = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    conn = HTTPSConnection(urlsplit(settings.SUPABASE_URL).hostname, 443, timeout=15, context=https.context())
    try:
        conn.request(method, path, payload, headers)
        response = conn.getresponse()
        raw = response.read(_MAX + 1)
        if len(raw) > _MAX:
            raise AuthAdminError("Sign-in service returned an unexpected response.")
        data = json.loads(raw) if raw else {}
        return response.status, data if isinstance(data, dict) else {}
    except (OSError, HTTPException, ValueError) as exc:
        raise AuthAdminError("Couldn't reach the sign-in service. Please try again.") from exc
    finally:
        conn.close()


def create_user(username: str, password: str) -> str:
    status, data = _request("POST", "/auth/v1/admin/users", {
        "email": login_email(username), "password": password, "email_confirm": True,
        "user_metadata": {"username": username},
    })
    if status == 200 and isinstance(data.get("id"), str):
        return data["id"]
    code = str(data.get("error_code") or data.get("code") or "")
    if status == 422 and "exists" in code:
        raise AuthAdminError("That username is taken.", 409, "username_taken")
    if status == 422 and "password" in code:
        raise AuthAdminError("Pick a stronger password (at least 8 characters).", 400, "weak_password")
    raise AuthAdminError("Couldn't create the account right now. Please try again.")


def set_password(user_id: str, password: str) -> None:
    status, data = _request("PUT", f"/auth/v1/admin/users/{user_id}", {"password": password})
    if status != 200:
        code = str(data.get("error_code") or "")
        if "password" in code:
            raise AuthAdminError("Pick a stronger password (at least 8 characters).", 400, "weak_password")
        raise AuthAdminError("Couldn't change the password right now. Please try again.")


def delete_user(user_id: str) -> None:
    _request("DELETE", f"/auth/v1/admin/users/{user_id}")


def password_ok(username: str, password: str) -> bool:
    status, _ = _request("POST", "/auth/v1/token?grant_type=password",
                         {"email": login_email(username), "password": password}, admin=False)
    if status == 200:
        return True
    if status in (400, 401):
        return False
    raise AuthAdminError("Couldn't check your password right now. Please try again.")

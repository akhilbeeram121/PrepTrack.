"""Shared test helpers: an isolated learner scope per test and Supabase-style sign-in tokens."""
import json
import time
import uuid

import jwt
from django.core.cache import cache
from django.test import Client, TestCase

from planner import tenancy

SUPABASE = {
    "PREPTRACK_AUTH": "supabase",
    "SUPABASE_URL": "https://project.supabase.co",
    "SUPABASE_ANON_KEY": "public-anon-key",
    "SUPABASE_JWT_SECRET": "test-jwt-secret-that-is-long-enough-for-hs256",
}


class ScopedTestCase(TestCase):
    """Every test starts with no learner in scope (like a fresh request) and no rate-limit history."""

    def run(self, result=None):
        cache.clear()  # rate-limit counters must not carry over between tests
        tokens = tenancy.use(user=None)
        try:
            return super().run(result)
        finally:
            tenancy.restore(tokens)


def token_for(subject: str | None = None, *, email: str = "learner@example.com", secret: str | None = None,
              lifetime: int = 3600, **claims) -> str:
    now = int(time.time())
    payload = {
        "sub": subject or str(uuid.uuid4()),
        "email": email,
        "aud": "authenticated",
        "role": "authenticated",
        "iss": SUPABASE["SUPABASE_URL"] + "/auth/v1",
        "iat": now,
        "exp": now + lifetime,
        **claims,
    }
    return jwt.encode(payload, secret or SUPABASE["SUPABASE_JWT_SECRET"], algorithm="HS256")


class MemberClient(Client):
    """A browser signed in as one Supabase user (sends the access token on every call)."""

    def __init__(self, token: str, **kwargs):
        super().__init__(HTTP_AUTHORIZATION=f"Bearer {token}", **kwargs)

    def send(self, method: str, path: str, data=None):
        return getattr(self, method)(path, json.dumps(data or {}), content_type="application/json")

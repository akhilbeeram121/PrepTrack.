"""Who is calling.

* Local mode (no ``SUPABASE_URL``): the single learner on this computer. The server only
  answers on 127.0.0.1/localhost, and every state-changing request must pass Django's
  CSRF check so other websites open in the browser cannot drive the local API.
* Multi-user mode: a Supabase Auth access token in ``Authorization: Bearer``. Its
  signature, expiry, audience and issuer are verified on every request; a request
  without a valid token gets 401 and never reaches a learner's data.

After authentication the request is scoped to that learner's plan (see ``tenancy``).
"""
from __future__ import annotations

import uuid
from functools import lru_cache

import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from django.middleware.csrf import CsrfViewMiddleware
from rest_framework import exceptions
from rest_framework.authentication import BaseAuthentication, get_authorization_header

from . import tenancy
from .models import PlanSettings
from .services import https

SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}
LEEWAY_SECONDS = 30
MAX_TOKEN_LENGTH = 8192
ASYMMETRIC = ("RS256", "ES256")


class _CsrfCheck(CsrfViewMiddleware):
    def _reject(self, request, reason):
        return reason


class MemberMiddleware:
    """Starts every request with no learner in scope and clears the scope afterwards."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        tokens = tenancy.use(user=None)
        try:
            return self.get_response(request)
        finally:
            tenancy.restore(tokens)


def _json_only(request) -> None:
    # JSON bodies only: HTML forms from other sites can't send them without a CORS preflight.
    content_type = (request.content_type or "").split(";")[0].strip().lower()
    try:
        has_body = int(request.META.get("CONTENT_LENGTH") or 0) > 0
    except ValueError:
        has_body = True
    if has_body and content_type != "application/json":
        raise exceptions.UnsupportedMediaType(content_type or "unknown")


@lru_cache(maxsize=4)
def _jwks(url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(url, cache_keys=True, lifespan=600, timeout=5, ssl_context=https.context())


def verify_token(token: str) -> dict:
    """Claims of a valid Supabase access token; raises AuthenticationFailed otherwise."""
    base = settings.SUPABASE_URL
    expired = exceptions.AuthenticationFailed("Your sign-in has expired or is invalid. Please sign in again.")
    try:
        algorithm = jwt.get_unverified_header(token).get("alg")
        if algorithm == "HS256" and settings.SUPABASE_JWT_SECRET:
            key = settings.SUPABASE_JWT_SECRET
        elif algorithm in ASYMMETRIC:
            key = _jwks(f"{base}/auth/v1/.well-known/jwks.json").get_signing_key_from_jwt(token)
        else:
            raise expired
        claims = jwt.decode(
            token,
            key,
            algorithms=[algorithm],
            audience="authenticated",
            issuer=f"{base}/auth/v1",
            leeway=LEEWAY_SECONDS,
            options={"require": ["exp", "sub", "aud", "iss"]},
        )
    except jwt.PyJWKClientConnectionError as exc:
        raise exceptions.AuthenticationFailed("Could not verify your sign-in right now. Please try again.") from exc
    except jwt.PyJWTError as exc:
        raise expired from exc
    if claims.get("role") != "authenticated" or claims.get("is_anonymous") is True:
        raise expired
    return claims


def _member(claims: dict):
    try:
        subject = str(uuid.UUID(str(claims["sub"])))
    except (KeyError, ValueError) as exc:
        raise exceptions.AuthenticationFailed("Unrecognized account.") from exc
    email = claims.get("email")
    email = email.strip()[:254] if isinstance(email, str) else ""
    user, created = get_user_model().objects.get_or_create(username=subject, defaults={"email": email})
    if created:
        user.set_unusable_password()
        user.save(update_fields=["password"])
    elif email and user.email != email:
        user.email = email
        user.save(update_fields=["email"])
    if not user.is_active:
        raise exceptions.AuthenticationFailed("This account is disabled.")
    return user


def _scope(user) -> None:
    tenancy.use(user=user.id, plan=PlanSettings.unscoped.filter(user=user).first())


class MemberAuthentication(BaseAuthentication):
    def authenticate(self, request):
        if request.method not in SAFE_METHODS:
            _json_only(request)
        if settings.PREPTRACK_AUTH == "local":
            if request.method not in SAFE_METHODS:
                # Token cookie + X-CSRFToken header + Origin verification.
                check = _CsrfCheck(lambda _request: None)
                check.process_request(request._request)
                reason = check.process_view(request._request, None, (), {})
                if reason:
                    raise exceptions.PermissionDenied(f"CSRF check failed: {reason}")
            from .services.planning import local_user

            user = local_user()
            _scope(user)
            return user, None
        header = get_authorization_header(request).split()
        if not header or header[0].lower() != b"bearer":
            return None
        if len(header) != 2 or len(header[1]) > MAX_TOKEN_LENGTH:
            raise exceptions.AuthenticationFailed("Invalid Authorization header.")
        try:
            token = header[1].decode("ascii")
        except UnicodeDecodeError as exc:
            raise exceptions.AuthenticationFailed("Invalid Authorization header.") from exc
        user = _member(verify_token(token))
        _scope(user)
        return user, token

    def authenticate_header(self, request):
        return None if settings.PREPTRACK_AUTH == "local" else 'Bearer realm="PrepTrack"'

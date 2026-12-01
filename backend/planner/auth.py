from __future__ import annotations

from django.middleware.csrf import CsrfViewMiddleware
from rest_framework import exceptions
from rest_framework.authentication import BaseAuthentication

SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}


class _CsrfCheck(CsrfViewMiddleware):
    def _reject(self, request, reason):
        return reason


class LocalCsrfAuthentication(BaseAuthentication):
    """PrepTrack is a single-user app bound to 127.0.0.1, so there are no accounts.

    Every state-changing request must still pass Django's CSRF check (token cookie +
    X-CSRFToken header + Origin verification). That stops other websites open in your
    browser from changing your data through the local API.
    """

    def authenticate(self, request):
        if request.method not in SAFE_METHODS:
            # JSON bodies only: HTML forms from other sites can't send them without a CORS preflight.
            content_type = (request.content_type or "").split(";")[0].strip().lower()
            has_body = int(request.META.get("CONTENT_LENGTH") or 0) > 0
            if has_body and content_type != "application/json":
                raise exceptions.UnsupportedMediaType(content_type or "unknown")
            check = _CsrfCheck(lambda _request: None)
            check.process_request(request._request)
            reason = check.process_view(request._request, None, (), {})
            if reason:
                raise exceptions.PermissionDenied(f"CSRF check failed: {reason}")
        return None

    def authenticate_header(self, request):
        return None

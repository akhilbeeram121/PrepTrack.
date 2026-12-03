from __future__ import annotations

from functools import lru_cache

from django.conf import settings

from . import access
from .services import billing

# Razorpay Checkout loads its script from checkout.razorpay.com and opens its payment
# window in an iframe served by api.razorpay.com. Only allowed when checkout can happen:
# the PrepTrack Pro switch is on and the Razorpay keys are set.
RAZORPAY_SCRIPT = ("https://checkout.razorpay.com",)
RAZORPAY_FRAMES = ("https://api.razorpay.com", "https://checkout.razorpay.com")
RAZORPAY_CONNECT = ("https://api.razorpay.com", "https://lumberjack.razorpay.com")


@lru_cache(maxsize=8)
def content_security_policy(supabase_url: str = "", razorpay: bool = False) -> str:
    script, connect, img = ["'self'"], ["'self'"], ["'self'", "data:"]
    frame: list[str] = []
    if supabase_url:
        # Sign-in calls go from the browser straight to Supabase Auth.
        connect.append(supabase_url)
    if razorpay:
        script += RAZORPAY_SCRIPT
        frame += RAZORPAY_FRAMES
        connect += RAZORPAY_CONNECT
        img.append("https://*.razorpay.com")
    directives = [
        "default-src 'self'",
        "script-src " + " ".join(script),
        "style-src 'self' 'unsafe-inline'",
        "img-src " + " ".join(img),
        "font-src 'self' data:",
        "connect-src " + " ".join(connect),
        *(["frame-src " + " ".join(frame)] if frame else []),
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    ]
    return "; ".join(directives)


class SecurityHeadersMiddleware:
    """Adds a strict Content-Security-Policy to every response."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if not request.path.startswith("/admin/"):
            policy = content_security_policy(
                settings.SUPABASE_URL if settings.PREPTRACK_AUTH == "supabase" else "",
                access.payments_enabled() and billing.configured(),
            )
            response.setdefault("Content-Security-Policy", policy)
        response.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        return response

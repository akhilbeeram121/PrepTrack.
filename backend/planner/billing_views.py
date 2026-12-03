"""Paid plans. Orders and verification need a signed-in learner; the webhook is called by
Razorpay itself and is authenticated by its HMAC signature instead. None of these endpoints
exist while the PrepTrack Pro switch (settings.PREPTRACK_PAYMENTS) is off."""
from functools import wraps

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from rest_framework import serializers
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response

from . import access
from .services import billing
from .throttles import BillingThrottle


def when_pro_is_on(view):
    """Answers 404 for everyone while the switch is off, before any other processing."""

    @wraps(view)
    def guarded(request, *args, **kwargs):
        if not access.payments_enabled():
            return JsonResponse({"detail": "Not found."}, status=404)
        return view(request, *args, **kwargs)

    return guarded


class OrderInput(serializers.Serializer):
    plan = serializers.ChoiceField(choices=list(billing.PLANS))


class VerifyInput(serializers.Serializer):
    razorpay_order_id = serializers.CharField(max_length=64)
    razorpay_payment_id = serializers.CharField(max_length=64)
    razorpay_signature = serializers.CharField(max_length=128)


def _private(data, status=200):
    return Response(data, status=status, headers={"Cache-Control": "no-store"})


@when_pro_is_on
@api_view(["GET"])
def overview(request):
    return _private(billing.overview(request.user))


@when_pro_is_on
@api_view(["POST"])
@throttle_classes([BillingThrottle])
def order(request):
    payload = OrderInput(data=request.data)
    payload.is_valid(raise_exception=True)
    try:
        return _private(billing.create_order(request.user, payload.validated_data["plan"]), 201)
    except billing.BillingError as exc:
        return _private({"detail": str(exc)}, exc.status)


@when_pro_is_on
@api_view(["POST"])
@throttle_classes([BillingThrottle])
def verify(request):
    payload = VerifyInput(data=request.data)
    payload.is_valid(raise_exception=True)
    data = payload.validated_data
    try:
        subscription = billing.verify(request.user, data["razorpay_order_id"], data["razorpay_payment_id"], data["razorpay_signature"])
    except billing.BillingError as exc:
        return _private({"detail": str(exc)}, exc.status)
    return _private({"subscription": subscription, **billing.overview(request.user)})


@when_pro_is_on
@csrf_exempt
@require_POST
def webhook(request):
    try:
        activated = billing.handle_webhook(request.body, request.headers.get("X-Razorpay-Signature", ""))
    except billing.BillingError as exc:
        return JsonResponse({"detail": str(exc)}, status=exc.status)
    return JsonResponse({"ok": True, "activated": activated})

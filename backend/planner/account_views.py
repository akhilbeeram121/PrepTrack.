"""Username accounts on Supabase Auth, with a learner-chosen security question for resets.

Sign-up and password recovery are public (rate-limited per IP, plus a per-account lockout
after repeated wrong answers). Signing in itself happens in the browser against Supabase
Auth; every other API call then carries the verified Supabase access token.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, make_password
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle

from .models import Account
from .services import supabase_admin

USERNAME = re.compile(r"[a-z0-9](?:[a-z0-9._-]{1,28})[a-z0-9]")
MAX_WRONG_ANSWERS = 5
LOCK_MINUTES = 15
SUGGESTED_QUESTIONS = [
    "What was the name of your first school?",
    "What is the name of the town where you were born?",
    "What was the name of your first pet?",
    "What is your favourite book?",
    "What was your childhood nickname?",
]


class AuthThrottle(AnonRateThrottle):
    scope = "auth"


class SecurityThrottle(UserRateThrottle):
    """Signed-in callers: limits password checks behind the security-question change."""

    scope = "auth"


def normalize_answer(value: str) -> str:
    """Answers match regardless of letter case and extra spaces."""
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _username(value: str) -> str:
    value = value.strip().lower()
    if not USERNAME.fullmatch(value):
        raise serializers.ValidationError("Use 3–30 letters, numbers, dots, dashes or underscores (start and end with a letter or number).")
    return value


class SignupInput(serializers.Serializer):
    username = serializers.CharField(max_length=30)
    password = serializers.CharField(min_length=8, max_length=72, trim_whitespace=False)
    security_question = serializers.CharField(min_length=8, max_length=200)
    security_answer = serializers.CharField(min_length=2, max_length=100)

    def validate_username(self, value):
        return _username(value)

    def validate_security_answer(self, value):
        if len(normalize_answer(value)) < 2:
            raise serializers.ValidationError("Write an answer you'll remember (at least 2 characters).")
        return value


class QuestionInput(serializers.Serializer):
    username = serializers.CharField(max_length=30)

    def validate_username(self, value):
        return _username(value)


class ResetInput(QuestionInput):
    security_answer = serializers.CharField(max_length=100)
    new_password = serializers.CharField(min_length=8, max_length=72, trim_whitespace=False)


class SecurityUpdateInput(serializers.Serializer):
    current_password = serializers.CharField(max_length=72, trim_whitespace=False)
    security_question = serializers.CharField(min_length=8, max_length=200)
    security_answer = serializers.CharField(min_length=2, max_length=100)


def _unavailable():
    if settings.PREPTRACK_AUTH != "supabase":
        return Response({"detail": "Accounts are only used when PrepTrack runs with sign-in."}, status=status.HTTP_404_NOT_FOUND)
    if not supabase_admin.configured():
        return Response({"detail": "Sign-up isn't set up on this server yet."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    return None


def _failed(error: supabase_admin.AuthAdminError):
    return Response({"detail": str(error), **({"code": error.code} if error.code else {})}, status=error.status)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AuthThrottle])
def signup(request):
    if (blocked := _unavailable()) is not None:
        return blocked
    payload = SignupInput(data=request.data)
    payload.is_valid(raise_exception=True)
    data = payload.validated_data
    if Account.objects.filter(username=data["username"]).exists():
        return Response({"detail": "That username is taken.", "code": "username_taken"}, status=status.HTTP_409_CONFLICT)
    try:
        user_id = supabase_admin.create_user(data["username"], data["password"])
    except supabase_admin.AuthAdminError as exc:
        return _failed(exc)
    try:
        with transaction.atomic():
            user = get_user_model().objects.create(username=user_id, email=supabase_admin.login_email(data["username"]))
            user.set_unusable_password()
            user.save(update_fields=["password"])
            Account.objects.create(user=user, username=data["username"], security_question=data["security_question"].strip(),
                                   security_answer=make_password(normalize_answer(data["security_answer"])))
    except IntegrityError:
        supabase_admin.delete_user(user_id)
        return Response({"detail": "That username is taken.", "code": "username_taken"}, status=status.HTTP_409_CONFLICT)
    return Response({"username": data["username"], "login_email": supabase_admin.login_email(data["username"])},
                    status=status.HTTP_201_CREATED)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AuthThrottle])
def recovery_question(request):
    if (blocked := _unavailable()) is not None:
        return blocked
    payload = QuestionInput(data=request.data)
    payload.is_valid(raise_exception=True)
    account = Account.objects.filter(username=payload.validated_data["username"]).first()
    if account is None:
        return Response({"detail": "There's no account with that username."}, status=status.HTTP_404_NOT_FOUND)
    return Response({"username": account.username, "security_question": account.security_question})


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([AuthThrottle])
def recovery_reset(request):
    if (blocked := _unavailable()) is not None:
        return blocked
    payload = ResetInput(data=request.data)
    payload.is_valid(raise_exception=True)
    data = payload.validated_data
    wrong = Response({"detail": "That answer doesn't match. Check the spelling and try again."}, status=status.HTTP_400_BAD_REQUEST)
    with transaction.atomic():
        account = Account.objects.select_for_update().filter(username=data["username"]).select_related("user").first()
        if account is None:
            return Response({"detail": "There's no account with that username."}, status=status.HTTP_404_NOT_FOUND)
        now = timezone.now()
        if account.locked_until and account.locked_until > now:
            minutes = max(1, round((account.locked_until - now).total_seconds() / 60))
            return Response({"detail": f"Too many wrong answers. Try again in {minutes} minute{'s' if minutes != 1 else ''}."},
                            status=status.HTTP_429_TOO_MANY_REQUESTS)
        if not check_password(normalize_answer(data["security_answer"]), account.security_answer):
            account.failed_attempts += 1
            if account.failed_attempts >= MAX_WRONG_ANSWERS:
                account.failed_attempts = 0
                account.locked_until = now + timedelta(minutes=LOCK_MINUTES)
            account.save(update_fields=["failed_attempts", "locked_until", "updated_at"])
            return wrong
        account.failed_attempts = 0
        account.locked_until = None
        account.save(update_fields=["failed_attempts", "locked_until", "updated_at"])
        user_id = account.user.username
    try:
        supabase_admin.set_password(user_id, data["new_password"])
    except supabase_admin.AuthAdminError as exc:
        return _failed(exc)
    return Response({"username": data["username"], "login_email": supabase_admin.login_email(data["username"])})


@api_view(["GET", "PATCH"])
@throttle_classes([SecurityThrottle])
def security(request):
    """The signed-in learner's security question; changing it needs the current password."""
    account = Account.objects.filter(user=request.user).first()
    if request.method == "GET":
        return Response({"username": account.username if account else None,
                         "security_question": account.security_question if account else None,
                         "suggested_questions": SUGGESTED_QUESTIONS})
    if (blocked := _unavailable()) is not None:
        return blocked
    if account is None:
        return Response({"detail": "This account has no username sign-in."}, status=status.HTTP_400_BAD_REQUEST)
    payload = SecurityUpdateInput(data=request.data)
    payload.is_valid(raise_exception=True)
    data = payload.validated_data
    try:
        if not supabase_admin.password_ok(account.username, data["current_password"]):
            return Response({"detail": "Your current password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)
    except supabase_admin.AuthAdminError as exc:
        return _failed(exc)
    account.security_question = data["security_question"].strip()
    account.security_answer = make_password(normalize_answer(data["security_answer"]))
    account.save(update_fields=["security_question", "security_answer", "updated_at"])
    return Response({"username": account.username, "security_question": account.security_question,
                     "suggested_questions": SUGGESTED_QUESTIONS})


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def questions(request):
    return Response({"suggested_questions": SUGGESTED_QUESTIONS})

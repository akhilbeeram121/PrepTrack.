"""Learner feedback: one short note at a time, stored for the team to review."""
from rest_framework import serializers, status
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from .models import Feedback


class FeedbackThrottle(UserRateThrottle):
    scope = "feedback"


class FeedbackInput(serializers.Serializer):
    message = serializers.CharField(max_length=Feedback.MAX_LENGTH, trim_whitespace=True)
    page = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")

    def validate_message(self, value):
        value = " ".join(value.split())
        if len(value) < 3:
            raise serializers.ValidationError("Tell us a little more (at least 3 characters).")
        return value


@api_view(["POST"])
@throttle_classes([FeedbackThrottle])
def submit(request):
    payload = FeedbackInput(data=request.data)
    payload.is_valid(raise_exception=True)
    data = payload.validated_data
    entry = Feedback.objects.create(user=request.user, message=data["message"], page=data["page"][:120])
    return Response({"id": entry.id, "detail": "Thanks for your feedback, we'll look into it soon!"}, status=status.HTTP_201_CREATED)

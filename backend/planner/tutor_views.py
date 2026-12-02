"""PrepTrack AI endpoints. Each learner has their own provider settings and keys.

API keys are write-only: no response ever contains more than a key's last four characters.
"""
from rest_framework import serializers
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .services import ai_config, tutor, tutor_online
from .services.tutor_resources import library
from .throttles import TutorThrottle


class Turn(serializers.Serializer):
    role = serializers.ChoiceField(choices=("user", "assistant"))
    content = serializers.CharField(max_length=1600)


class QuestionInput(serializers.Serializer):
    question = serializers.CharField(max_length=2400)
    history = Turn(many=True, max_length=6, required=False, default=list)


class LinksInput(serializers.Serializer):
    query = serializers.CharField(max_length=120)
    online = serializers.BooleanField(required=False, default=False)


class ConfigInput(serializers.Serializer):
    provider = serializers.ChoiceField(choices=list(ai_config.PROVIDERS), required=False)
    model = serializers.CharField(max_length=160, required=False, allow_blank=True)
    api_key = serializers.CharField(max_length=512, required=False, write_only=True)
    remove_key = serializers.BooleanField(required=False)
    base_url = serializers.CharField(max_length=300, required=False, allow_blank=True)

    def validate_model(self, value):
        if value and not ai_config.valid_model(value):
            raise ValidationError("Use the model ID exactly as your provider lists it.")
        return value

    def validate_api_key(self, value):
        # Never echo the submitted value back in an error.
        if not ai_config.valid_key(value):
            raise ValidationError("That doesn't look like an API key. Paste the whole key without spaces.")
        return value

    def validate_base_url(self, value):
        if not value.strip():
            return ""
        try:
            return ai_config.normalize_base_url(value)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc


class ModelsInput(serializers.Serializer):
    provider = serializers.ChoiceField(choices=list(ai_config.PROVIDERS), required=False)


def _private(data):
    return Response(data, headers={"Cache-Control": "no-store"})


@api_view(["GET"])
def status(request):
    return _private(tutor.model_status(request.user))


@api_view(["GET", "PATCH"])
def config(request):
    if request.method == "GET":
        return _private(ai_config.public(request.user))
    payload = ConfigInput(data=request.data)
    payload.is_valid(raise_exception=True)
    changes = {k: v for k, v in payload.validated_data.items() if k != "remove_key" or v}
    if not changes:
        raise ValidationError("Nothing to change.")
    return _private(ai_config.public(request.user, ai_config.update(request.user, changes)))


@api_view(["POST"])
@throttle_classes([TutorThrottle])
def models(request):
    payload = ModelsInput(data=request.data)
    payload.is_valid(raise_exception=True)
    data = ai_config.load(request.user)
    provider = payload.validated_data.get("provider", data["provider"])
    try:
        key = ai_config.api_key(data, provider)
        if not key:
            label = ai_config.PROVIDERS[provider]["label"]
            return _private({"models": [], "detail": f"Save your {label} API key first."})
        return _private({"models": tutor.list_models(provider, key, data), "detail": ""})
    except tutor.TutorIssue as exc:
        return _private({"models": [], "detail": str(exc), "state": exc.state})


@api_view(["POST"])
@throttle_classes([TutorThrottle])
def test(request):
    return _private(tutor.probe(request.user))


@api_view(["POST"])
@throttle_classes([TutorThrottle])
def ask(request):
    payload = QuestionInput(data=request.data)
    payload.is_valid(raise_exception=True)
    return _private(tutor.ask(request.user, **payload.validated_data))


@api_view(["POST"])
def links(request):
    payload = LinksInput(data=request.data)
    payload.is_valid(raise_exception=True)
    query = payload.validated_data["query"]
    result = library(query, limit=12)
    online, notice = tutor_online.search(query) if payload.validated_data["online"] else ([], "")
    return _private({**result, "online_resources": online, "notice": notice})

"""Same-origin DRF endpoints; writes use the planner's normal JSON + CSRF checks.

API keys are write-only: no response ever contains more than a key's last four characters.
"""
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .services import ai_config, tutor, tutor_online
from .services.tutor_resources import library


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
    mode = serializers.ChoiceField(choices=ai_config.MODES, required=False)
    ollama_model = serializers.CharField(max_length=120, required=False)
    provider = serializers.ChoiceField(choices=list(ai_config.PROVIDERS), required=False)
    model = serializers.CharField(max_length=160, required=False, allow_blank=True)
    api_key = serializers.CharField(max_length=512, required=False, write_only=True)
    remove_key = serializers.BooleanField(required=False)

    def validate_ollama_model(self, value):
        if not ai_config.valid_ollama_model(value):
            raise ValidationError("Use an installed local model name such as qwen2.5:3b. Cloud models are not allowed.")
        return value

    def validate_model(self, value):
        if value and not ai_config.valid_model(value):
            raise ValidationError("Use the model ID exactly as your provider lists it.")
        return value

    def validate_api_key(self, value):
        # Never echo the submitted value back in an error.
        if not ai_config.valid_key(value):
            raise ValidationError("That doesn't look like an API key. Paste the whole key without spaces.")
        return value


class ModelsInput(serializers.Serializer):
    mode = serializers.ChoiceField(choices=ai_config.MODES, required=False)
    provider = serializers.ChoiceField(choices=list(ai_config.PROVIDERS), required=False)


def _private(data):
    return Response(data, headers={"Cache-Control": "no-store"})


@api_view(["GET"])
def status(request):
    return _private(tutor.model_status())


@api_view(["GET", "PATCH"])
def config(request):
    if request.method == "GET":
        return _private(ai_config.public())
    payload = ConfigInput(data=request.data)
    payload.is_valid(raise_exception=True)
    changes = {k: v for k, v in payload.validated_data.items() if k != "remove_key" or v}
    if not changes:
        raise ValidationError("Nothing to change.")
    return _private(ai_config.public(ai_config.update(changes)))


@api_view(["POST"])
def models(request):
    payload = ModelsInput(data=request.data)
    payload.is_valid(raise_exception=True)
    data = ai_config.load()
    mode = payload.validated_data.get("mode", data["mode"])
    try:
        if mode == "ollama":
            return _private({"models": tutor.ollama_models(), "detail": ""})
        provider = payload.validated_data.get("provider", data["provider"])
        key = ai_config.api_key(data, provider)
        if not key:
            label = ai_config.PROVIDERS[provider]["label"]
            return _private({"models": [], "detail": f"Save your {label} API key first."})
        return _private({"models": tutor.list_models(provider, key), "detail": ""})
    except tutor.TutorIssue as exc:
        return _private({"models": [], "detail": str(exc), "state": exc.state})


@api_view(["POST"])
def test(request):
    return _private(tutor.probe())


@api_view(["POST"])
def ask(request):
    payload = QuestionInput(data=request.data)
    payload.is_valid(raise_exception=True)
    return _private(tutor.ask(**payload.validated_data))


@api_view(["POST"])
def links(request):
    payload = LinksInput(data=request.data)
    payload.is_valid(raise_exception=True)
    query = payload.validated_data["query"]
    result = library(query, limit=12)
    online, notice = tutor_online.search(query) if payload.validated_data["online"] else ([], "")
    return _private({**result, "online_resources": online, "notice": notice})

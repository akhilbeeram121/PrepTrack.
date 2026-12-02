"""PrepTrack AI settings per learner: provider, model, API key and the FreeLLMAPI URL.

Settings live in the learner's ``AISettings`` row. API keys are encrypted (Fernet) and a
browser response never contains more than a key's last four characters. Built-in
providers are a fixed HTTPS host allowlist, so a saved key can only ever be sent to the
provider it was entered for. FreeLLMAPI is the learner's own self-hosted router; its URL
is checked again before every call (see ``tutor``).
"""
from __future__ import annotations

import base64
import hashlib
import os
import re
from functools import lru_cache
from urllib.parse import urlsplit, urlunsplit

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import transaction

from ..models import AISettings

FREELLMAPI = "freellmapi"
FREELLMAPI_REPO = "https://github.com/tashfeenahmed/freellmapi"
FREELLMAPI_INSTALL = "https://github.com/tashfeenahmed/freellmapi/blob/main/docs/en/install/01-install.md"
FREELLMAPI_DEFAULT_URL = "http://localhost:3001/v1"
# FreeLLMAPI's router entries: plain "auto" follows your fallback chain, the suffixes steer
# one request, and "fusion" asks a panel of models and has a judge merge their drafts.
AUTO_MODELS = (
    {"id": "auto", "label": "Auto (your fallback chain)"},
    {"id": "auto:smart", "label": "Auto · smartest models"},
    {"id": "auto:fast", "label": "Auto · fastest models"},
    {"id": "auto:reliable", "label": "Auto · most reliable"},
    {"id": "auto:balanced", "label": "Auto · balanced"},
    {"id": "auto:cheap", "label": "Auto · budget"},
    {"id": "fusion", "label": "Fusion (several models, one merged answer)"},
)
# "prefer" patterns pick a sensible default from the provider's live model list, so
# defaults keep working when providers rename models. "fallback" is used only when
# the list cannot be fetched.
PROVIDERS: dict[str, dict] = {
    FREELLMAPI: {
        "label": "FreeLLMAPI", "cost": "Free · one unified key", "key_url": FREELLMAPI_INSTALL,
        "install_url": FREELLMAPI_INSTALL, "repo_url": FREELLMAPI_REPO, "custom_url": True,
        "chat": "/chat/completions", "models": "/models?available=true", "style": "openai",
        "tokens": "max_tokens", "max_tokens": 2048, "temperature": True, "fallback": "auto", "prefer": (r"^auto$",),
    },
    "gemini": {
        "label": "Google Gemini", "cost": "Free tier", "key_url": "https://aistudio.google.com/apikey",
        "host": "generativelanguage.googleapis.com", "chat": "/v1beta/openai/chat/completions",
        "models": "/v1beta/openai/models", "style": "openai", "tokens": "max_tokens", "max_tokens": 4096,
        "temperature": True, "fallback": "gemini-2.5-flash",
        "prefer": (r"gemini.*flash(?!.*(lite|image|tts|live|audio))", r"gemini.*flash", r"gemini"),
    },
    "groq": {
        "label": "Groq", "cost": "Free tier", "key_url": "https://console.groq.com/keys",
        "host": "api.groq.com", "chat": "/openai/v1/chat/completions", "models": "/openai/v1/models",
        "style": "openai", "tokens": "max_completion_tokens", "max_tokens": 2048, "temperature": True,
        "fallback": "openai/gpt-oss-120b", "prefer": (r"gpt-oss-120b", r"gpt-oss", r"llama-4", r"qwen", r"llama"),
    },
    "openrouter": {
        "label": "OpenRouter", "cost": "Free models", "key_url": "https://openrouter.ai/settings/keys",
        "host": "openrouter.ai", "chat": "/api/v1/chat/completions", "models": "/api/v1/models",
        "auth_check": "/api/v1/key", "style": "openai", "tokens": "max_tokens", "max_tokens": 2048,
        "temperature": True, "fallback": "openrouter/free", "free_only": True, "prefer": (r"^openrouter/free$", r":free$"),
    },
    "openai": {
        "label": "OpenAI", "cost": "Paid", "key_url": "https://platform.openai.com/api-keys",
        "host": "api.openai.com", "chat": "/v1/chat/completions", "models": "/v1/models", "style": "openai",
        # Reasoning models reject custom temperatures and the legacy max_tokens field.
        "tokens": "max_completion_tokens", "max_tokens": 2048, "temperature": False, "fallback": "gpt-5-mini",
        "prefer": (r"^gpt-[\d.]+-mini$", r"^gpt-[\d.]+o?-mini", r"^gpt-[\d.]+$"),
    },
    "anthropic": {
        "label": "Anthropic Claude", "cost": "Paid", "key_url": "https://console.anthropic.com/settings/keys",
        "host": "api.anthropic.com", "chat": "/v1/messages", "models": "/v1/models", "style": "anthropic",
        "max_tokens": 2048, "fallback": "claude-haiku-4-5", "ordered": True, "prefer": (r"haiku", r"sonnet"),
    },
}
DEFAULT_PROVIDER = FREELLMAPI

_KEY = re.compile(r"[\x21-\x7e]{8,512}")
_MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,159}")
_PATH = re.compile(r"(?:/[A-Za-z0-9._~-]+)*")


def valid_key(value: str) -> bool:
    return isinstance(value, str) and bool(_KEY.fullmatch(value))


def valid_model(value: str) -> bool:
    return isinstance(value, str) and bool(_MODEL.fullmatch(value))


def multi_user() -> bool:
    return settings.PREPTRACK_AUTH != "local"


def normalize_base_url(value: str) -> str:
    """A FreeLLMAPI base URL such as http://localhost:3001/v1 (no credentials, query or fragment)."""
    try:
        parts = urlsplit(value.strip())
        port = parts.port
    except ValueError as exc:
        raise ValueError("Use a URL like http://localhost:3001/v1") from exc
    if (parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None
            or parts.password is not None or parts.query or parts.fragment):
        raise ValueError("Use a URL like http://localhost:3001/v1")
    if multi_user() and parts.scheme != "https":
        raise ValueError("Online PrepTrack can only reach a FreeLLMAPI server with a public https:// address.")
    path = parts.path.rstrip("/") or "/v1"
    if not _PATH.fullmatch(path) or len(path) > 100 or any(seg in (".", "..") for seg in path.split("/")):
        raise ValueError("Use a URL like http://localhost:3001/v1")
    host = parts.hostname.lower()
    netloc = (f"[{host}]" if ":" in host else host) + (f":{port}" if port else "")
    return urlunsplit((parts.scheme, netloc, path, "", ""))


# --------------------------------------------------------------------------- encryption


@lru_cache(maxsize=4)
def _fernet(configured: str, secret_key: str) -> Fernet:
    if configured:
        try:
            return Fernet(configured.encode())
        except (ValueError, TypeError) as exc:
            raise ImproperlyConfigured("PREPTRACK_ENCRYPTION_KEY must be a Fernet key (Fernet.generate_key()).") from exc
    derived = hashlib.sha256(b"preptrack-ai-keys:" + secret_key.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(derived))


def _box() -> Fernet:
    return _fernet(settings.PREPTRACK_ENCRYPTION_KEY, settings.SECRET_KEY)


def _seal(value: str) -> str:
    return _box().encrypt(value.encode()).decode()


def _open(token) -> str:
    if not isinstance(token, str):
        return ""
    try:
        value = _box().decrypt(token.encode()).decode()
    except (InvalidToken, ValueError):
        # Encrypted with a different key (e.g. a new SECRET_KEY): treat as not saved.
        return ""
    return value if valid_key(value) else ""


# --------------------------------------------------------------------------- per-learner settings


def _row(user) -> AISettings:
    row, _ = AISettings.objects.get_or_create(user=user)
    return row


def _data(row: AISettings) -> dict:
    models = row.model_by_provider if isinstance(row.model_by_provider, dict) else {}
    keys = row.key_by_provider if isinstance(row.key_by_provider, dict) else {}
    try:
        base_url = normalize_base_url(row.base_url) if row.base_url else ""
    except ValueError:
        base_url = ""
    return {
        "provider": row.provider if row.provider in PROVIDERS else DEFAULT_PROVIDER,
        "models": {p: m for p, m in models.items() if p in PROVIDERS and valid_model(m)},
        "keys": {p: k for p, k in ((p, _open(t)) for p, t in keys.items() if p in PROVIDERS) if k},
        "base_url": base_url,
    }


def load(user) -> dict:
    """Saved settings, with anything missing or invalid replaced by defaults."""
    return _data(_row(user))


def update(user, changes: dict) -> dict:
    """Apply validated changes. A key or model always belongs to the selected provider."""
    with transaction.atomic():
        _row(user)
        row = AISettings.objects.select_for_update().get(user=user)
        if "provider" in changes:
            row.provider = changes["provider"]
        provider = row.provider if row.provider in PROVIDERS else DEFAULT_PROVIDER
        models = dict(row.model_by_provider or {})
        keys = dict(row.key_by_provider or {})
        if "model" in changes:
            if changes["model"]:
                models[provider] = changes["model"]
            else:
                models.pop(provider, None)
        if changes.get("remove_key"):
            keys.pop(provider, None)
        elif changes.get("api_key"):
            keys[provider] = _seal(changes["api_key"])
        if "base_url" in changes:
            row.base_url = changes["base_url"]
        row.model_by_provider, row.key_by_provider = models, keys
        row.save()
        return _data(row)


def env_key(provider: str) -> str:
    """Local mode only: an optional key from PREPTRACK_AI_API_KEY + PREPTRACK_AI_PROVIDER."""
    if multi_user():
        return ""
    key = os.environ.get("PREPTRACK_AI_API_KEY", "").strip()
    target = os.environ.get("PREPTRACK_AI_PROVIDER", DEFAULT_PROVIDER).strip().lower()
    return key if target == provider and valid_key(key) else ""


def api_key(data: dict, provider: str) -> str:
    return env_key(provider) or data["keys"].get(provider, "")


def api_model(data: dict, provider: str) -> str:
    return data["models"].get(provider) or PROVIDERS[provider]["fallback"]


def base_url(data: dict) -> str:
    return data["base_url"] or FREELLMAPI_DEFAULT_URL


def _hint(key: str) -> str:
    return f"…{key[-4:]}" if len(key) >= 12 else "saved"


def public(user, data: dict | None = None) -> dict:
    """Everything the settings screen needs. Keys are reduced to their last four characters."""
    data = data or load(user)
    providers = []
    for pid, spec in PROVIDERS.items():
        key = api_key(data, pid)
        entry = {
            "id": pid, "label": spec["label"], "cost": spec["cost"], "key_url": spec["key_url"],
            "model": data["models"].get(pid, ""), "default_model": spec["fallback"],
            "has_key": bool(key), "key_hint": _hint(key) if key else "",
            "key_source": "environment" if env_key(pid) else "saved" if key else "",
        }
        if spec.get("custom_url"):
            entry.update(base_url=base_url(data), default_base_url=FREELLMAPI_DEFAULT_URL,
                         install_url=spec["install_url"], repo_url=spec["repo_url"], auto_models=list(AUTO_MODELS))
        providers.append(entry)
    return {
        "provider": data["provider"],
        "providers": providers,
        "storage": "Encrypted in your PrepTrack account" if multi_user() else "Encrypted in this computer's PrepTrack database",
        "hosted": multi_user(),
    }

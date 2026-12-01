"""PrepTrack AI settings: local Ollama (default) or the learner's own provider API key.

Settings live in an owner-only JSON file (``PREPTRACK_AI_SETTINGS_PATH``), never in
the database and never in a browser response. Provider endpoints are a fixed
allowlist, so a saved key can only ever be sent to the provider it was entered for.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from threading import Lock

from django.conf import settings

MODES = ("ollama", "api")
# "prefer" patterns pick a sensible default from the provider's live model list, so
# defaults keep working when providers rename models. "fallback" is used only when
# the list cannot be fetched.
PROVIDERS: dict[str, dict] = {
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

_KEY = re.compile(r"[\x21-\x7e]{8,512}")
_MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,159}")
_OLLAMA_MODEL = re.compile(r"[A-Za-z0-9][\w.-]*(?:/[\w.-]+)?(?::[\w.-]+)?", flags=re.ASCII)
_WRITE = Lock()


def valid_key(value: str) -> bool:
    return isinstance(value, str) and bool(_KEY.fullmatch(value))


def valid_model(value: str) -> bool:
    return isinstance(value, str) and bool(_MODEL.fullmatch(value))


def valid_ollama_model(value: str) -> bool:
    # Cloud aliases run remotely, so they are never accepted as a "local" model.
    return (isinstance(value, str) and len(value) <= 120 and bool(_OLLAMA_MODEL.fullmatch(value))
            and "cloud" not in value.casefold())


def _path() -> Path:
    return Path(settings.PREPTRACK_AI_SETTINGS_PATH)


def _defaults() -> dict:
    model = settings.PREPTRACK_OLLAMA_MODEL
    return {"mode": "ollama", "ollama_model": model if valid_ollama_model(model) else "qwen2.5:3b",
            "provider": "gemini", "models": {}, "keys": {}}


def load() -> dict:
    """Saved settings, with anything missing or invalid replaced by defaults."""
    data = _defaults()
    try:
        raw = json.loads(_path().read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return data
    if not isinstance(raw, dict):
        return data
    if raw.get("mode") in MODES:
        data["mode"] = raw["mode"]
    if valid_ollama_model(raw.get("ollama_model")):
        data["ollama_model"] = raw["ollama_model"]
    if raw.get("provider") in PROVIDERS:
        data["provider"] = raw["provider"]
    for field, check in (("models", valid_model), ("keys", valid_key)):
        values = raw.get(field)
        if isinstance(values, dict):
            data[field] = {p: v for p, v in values.items() if p in PROVIDERS and check(v)}
    return data


def _write(data: dict) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # mkstemp creates the file readable and writable by its owner only (0600).
    fd, tmp = tempfile.mkstemp(prefix=".ai_settings.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def update(changes: dict) -> dict:
    """Apply validated changes. A key or model always belongs to the selected provider."""
    with _WRITE:
        data = load()
        for field in ("mode", "ollama_model", "provider"):
            if field in changes:
                data[field] = changes[field]
        provider = data["provider"]
        if "model" in changes:
            if changes["model"]:
                data["models"][provider] = changes["model"]
            else:
                data["models"].pop(provider, None)
        if changes.get("remove_key"):
            data["keys"].pop(provider, None)
        elif changes.get("api_key"):
            data["keys"][provider] = changes["api_key"]
        _write(data)
        return data


def env_key(provider: str) -> str:
    """Optional key from the environment (PREPTRACK_AI_API_KEY + PREPTRACK_AI_PROVIDER)."""
    key = os.environ.get("PREPTRACK_AI_API_KEY", "").strip()
    target = os.environ.get("PREPTRACK_AI_PROVIDER", "gemini").strip().lower()
    return key if target == provider and valid_key(key) else ""


def api_key(data: dict, provider: str) -> str:
    return env_key(provider) or data["keys"].get(provider, "")


def api_model(data: dict, provider: str) -> str:
    return data["models"].get(provider) or PROVIDERS[provider]["fallback"]


def _hint(key: str) -> str:
    return f"…{key[-4:]}" if len(key) >= 12 else "saved"


def storage_label() -> str:
    path = _path().resolve()
    try:
        return str(path.relative_to(Path(settings.PROJECT_ROOT).resolve()))
    except ValueError:
        return str(path)


def public(data: dict | None = None) -> dict:
    """Everything the settings screen needs. Keys are reduced to their last four characters."""
    data = data or load()
    providers = []
    for pid, spec in PROVIDERS.items():
        key = api_key(data, pid)
        providers.append({
            "id": pid, "label": spec["label"], "cost": spec["cost"], "key_url": spec["key_url"],
            "model": data["models"].get(pid, ""), "default_model": spec["fallback"],
            "has_key": bool(key), "key_hint": _hint(key) if key else "",
            "key_source": "environment" if env_key(pid) else "saved" if key else "",
        })
    return {"mode": data["mode"], "ollama_model": data["ollama_model"], "provider": data["provider"],
            "providers": providers, "storage": storage_label()}

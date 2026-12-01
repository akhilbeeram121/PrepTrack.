"""PrepTrack AI: a read-only interview tutor backed by local Ollama or the learner's own API key.

No agent tools, URL fetching or shell. Ollama is always reached on loopback. API mode
only talks to the fixed provider endpoints in ``ai_config.PROVIDERS`` over verified
HTTPS, and only the question, a few recent chat turns and roadmap topic summaries
are sent; the learner's plan and progress never are.
"""
from __future__ import annotations

import json
import re
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from threading import BoundedSemaphore

from . import ai_config, https
from .tutor_resources import library

OLLAMA_PORT = 11434
_MAX_BODY = 1024 * 1024
_MAX_LIST = 4 * 1024 * 1024
# Waitress also serves the planner: slow model calls must never occupy all its threads.
_LOCAL = BoundedSemaphore(1)
_REMOTE = BoundedSemaphore(2)
_THINK = re.compile(r"<think>.*?(?:</think>|\Z)\s*", re.S | re.I)
_SECRETISH = re.compile(r"\b(?:sk|gsk|sk-or|sk-ant|AIza)[\w-]{6,}")
_NOT_CHAT = re.compile(r"embed|tts|whisper|transcri|audio|realtime|dall-e|imagen|image-|moderation|guard|veo|lyria|aqa|computer-use", re.I)
_SYSTEM = (
    "You are PrepTrack AI, a study tutor for software engineering interviews. Answer the learner's actual question "
    "in their language. Explain the intuition, then give a concrete worked example. For coding questions, trace a "
    "small input, include code when useful, explain time and space costs, and point out a common mistake. For "
    "design questions explain trade-offs. Adapt the depth to the question and build on earlier turns. If the "
    "question is ambiguous ask one focused clarification. Use short sections and fenced code blocks. Do not "
    "invent or print URLs; the app displays real links separately. Topic summaries below are catalog descriptions, "
    "not retrieved page contents. Do not claim to have browsed, executed code, or modified the learner's plan."
)


class TutorIssue(Exception):
    def __init__(self, state: str, message: str):
        super().__init__(message)
        self.state = state


def _read_json(response, limit: int) -> dict:
    raw = response.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("response too large")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("unexpected payload")
    return data


def _clean(text: str) -> str:
    # Some open reasoning models put their scratchpad in <think> blocks.
    return _THINK.sub("", text or "").strip()


def _merge(messages: list[dict]) -> list[dict]:
    """Providers expect alternating roles; a turn without an answer leaves two user turns."""
    merged: list[dict] = []
    for message in messages:
        if merged and merged[-1]["role"] == message["role"] and message["role"] != "system":
            merged[-1] = {**merged[-1], "content": merged[-1]["content"] + "\n\n" + message["content"]}
        else:
            merged.append(dict(message))
    return merged


# --------------------------------------------------------------------------- Ollama (loopback)


def _ollama(method: str, path: str, body: dict | None, timeout: int, limit: int = _MAX_BODY) -> dict:
    # A literal loopback socket ignores HTTP_PROXY/OLLAMA_HOST and never follows redirects.
    conn = HTTPConnection("127.0.0.1", OLLAMA_PORT, timeout=timeout)
    try:
        payload = None if body is None else json.dumps(body).encode()
        conn.request(method, path, payload, {"Content-Type": "application/json"} if payload else {})
        response = conn.getresponse()
        if response.status == 404:
            raise TutorIssue("missing_model", "The selected model is not installed. Pull it with Ollama or choose an installed model in PrepTrack AI settings.")
        if response.status != 200:
            raise TutorIssue("unavailable", f"Ollama returned HTTP {response.status}. Check its local server and available memory.")
        data = _read_json(response, limit)
        if data.get("error"):
            raise ValueError("error payload")
        return data
    except TimeoutError as exc:
        raise TutorIssue("timeout", "Ollama timed out. Try a shorter question or a smaller local model.") from exc
    except (OSError, HTTPException) as exc:
        raise TutorIssue("offline", "Cannot reach Ollama on this computer. Start Ollama, or switch PrepTrack AI to API-key mode in its settings.") from exc
    except (ValueError, RecursionError) as exc:
        raise TutorIssue("unavailable", "Ollama returned an unreadable response. Check the local server.") from exc
    finally:
        conn.close()


def _post(path: str, body: dict, timeout: int) -> dict:
    return _ollama("POST", path, body, timeout)


def _get(path: str, timeout: int) -> dict:
    return _ollama("GET", path, None, timeout, _MAX_LIST)


def _verify_local(model: str) -> None:
    if not ai_config.valid_ollama_model(model):
        raise TutorIssue("not_local", "Choose an installed local chat model, not a URL or cloud model.")
    # Check the manifest before each prompt, not just the name: a cloud alias can be
    # listed in a local Ollama installation under an ordinary-looking name.
    info = _post("/api/show", {"model": model}, timeout=4)
    metadata = info.get("model_info")
    if (info.get("remote_model") or info.get("remote_host") or not isinstance(metadata, dict)
            or not metadata.get("general.architecture")):
        raise TutorIssue("not_local", "Could not verify local model weights. Choose a downloaded local chat model.")
    capabilities = info.get("capabilities")
    if capabilities is not None and (not isinstance(capabilities, list) or "completion" not in capabilities):
        raise TutorIssue("unsupported", "This model cannot generate text. Choose a local chat model instead.")


def ollama_models() -> list[str]:
    """Installed local models; cloud and remote entries are left out."""
    data = _get("/api/tags", timeout=4)
    names = set()
    for item in data.get("models") if isinstance(data.get("models"), list) else []:
        if not isinstance(item, dict) or item.get("remote_host") or item.get("remote_model"):
            continue
        name = item.get("name") or item.get("model")
        if ai_config.valid_ollama_model(name):
            names.add(name)
    return sorted(names)


def _ollama_chat(model: str, messages: list[dict]) -> tuple[str, bool]:
    data = _post("/api/chat", {
        "model": model, "stream": False, "messages": messages,
        "options": {"num_ctx": 8192, "num_predict": 1200, "temperature": 0.35},
    }, timeout=150)
    message = data.get("message")
    text = message.get("content") if isinstance(message, dict) else None
    if not isinstance(text, str) or not data.get("done"):
        raise TutorIssue("unavailable", "Ollama did not return a completed answer. Please try again.")
    return _clean(text), data.get("done_reason") == "length"


# --------------------------------------------------------------------------- API providers (HTTPS)


def _provider_message(raw: bytes, key: str) -> str:
    try:
        data = json.loads(raw[:65536])
    except (ValueError, RecursionError):
        return ""
    if isinstance(data, list) and data:
        data = data[0]
    if not isinstance(data, dict):
        return ""
    error = data.get("error")
    message = error.get("message") if isinstance(error, dict) else error if isinstance(error, str) else data.get("message")
    if not isinstance(message, str):
        return ""
    if key:
        message = message.replace(key, "[key]")
    message = _SECRETISH.sub("[key]", message)
    return " ".join("".join(ch for ch in message if ch.isprintable()).split())[:180]


def _http_issue(label: str, status: int, detail: str) -> TutorIssue:
    suffix = f" Provider said: {detail}" if detail else ""
    if status in (401, 403) or (status == 400 and "key" in detail.lower()):
        return TutorIssue("bad_key", f"{label} rejected the API key. Check that it is correct and active.{suffix}")
    if status == 404:
        return TutorIssue("missing_model", f"{label} could not find that model. Pick one from the model list.{suffix}")
    if status == 402:
        return TutorIssue("billing", f"{label} needs credits for this model. Choose a free model or add billing.{suffix}")
    if status == 429:
        return TutorIssue("rate_limited", f"{label} rate limit or free quota reached. Wait a minute and try again.{suffix}")
    if status >= 500:
        return TutorIssue("unavailable", f"{label} is having problems (HTTP {status}). Try again shortly.")
    return TutorIssue("rejected", f"{label} rejected the request (HTTP {status}).{suffix}")


def _provider_request(provider: str, method: str, path: str, key: str, body: dict | None = None, *,
                      timeout: int = 90, limit: int = _MAX_BODY) -> dict:
    spec = ai_config.PROVIDERS[provider]
    label = spec["label"]
    headers = {"Accept": "application/json", "User-Agent": "PrepTrack/1.0 (local interview study planner)"}
    if spec["style"] == "anthropic":
        headers.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
    else:
        headers["Authorization"] = f"Bearer {key}"
    if provider == "openrouter":
        headers.update({"HTTP-Referer": "http://127.0.0.1", "X-Title": "PrepTrack"})
    payload = None
    if body is not None:
        payload = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    # Fixed host from the allowlist; http.client never follows redirects.
    conn = HTTPSConnection(spec["host"], 443, timeout=timeout, context=https.context())
    try:
        conn.request(method, path, payload, headers)
        response = conn.getresponse()
        if response.status != 200:
            raise _http_issue(label, response.status, _provider_message(response.read(65536), key))
        return _read_json(response, limit)
    except TutorIssue:
        raise
    except TimeoutError as exc:
        raise TutorIssue("timeout", f"{label} took too long to answer. Try again or choose a faster model.") from exc
    except (OSError, HTTPException) as exc:
        raise TutorIssue("offline", f"Cannot reach {label}. Check your internet connection.") from exc
    except (ValueError, RecursionError) as exc:
        raise TutorIssue("unavailable", f"{label} returned an unreadable response.") from exc
    finally:
        conn.close()


def _api_chat(provider: str, key: str, model: str, messages: list[dict]) -> tuple[str, bool]:
    spec = ai_config.PROVIDERS[provider]
    if spec["style"] == "anthropic":
        body = {"model": model, "max_tokens": spec["max_tokens"], "system": messages[0]["content"], "messages": messages[1:]}
        data = _provider_request(provider, "POST", spec["chat"], key, body)
        blocks = data.get("content")
        text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text") if isinstance(blocks, list) else ""
        return _clean(text), data.get("stop_reason") == "max_tokens"
    body = {"model": model, "messages": messages, spec["tokens"]: spec["max_tokens"]}
    if spec["temperature"]:
        body["temperature"] = 0.35
    data = _provider_request(provider, "POST", spec["chat"], key, body)
    choices = data.get("choices")
    first = choices[0] if isinstance(choices, list) and choices and isinstance(choices[0], dict) else {}
    message = first.get("message") if isinstance(first.get("message"), dict) else {}
    content = message.get("content")
    if isinstance(content, list):
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    return _clean(content if isinstance(content, str) else ""), first.get("finish_reason") == "length"


def _free(item: dict) -> bool:
    pricing = item.get("pricing") if isinstance(item.get("pricing"), dict) else {}
    architecture = item.get("architecture") if isinstance(item.get("architecture"), dict) else {}
    outputs = architecture.get("output_modalities")
    text_only = outputs == ["text"] if isinstance(outputs, list) else True
    return str(pricing.get("prompt")) == "0" and str(pricing.get("completion")) == "0" and text_only


def _version(model: str) -> tuple:
    found = re.search(r"\d+(?:\.\d+)*", model)
    numbers = tuple(int(n) for n in found.group().split(".")) if found else ()
    unstable = bool(re.search(r"preview|exp|beta|\d{2}-\d{2}", model))
    return numbers, not unstable, -len(model)


def pick_model(provider: str, models: list[str]) -> str:
    spec = ai_config.PROVIDERS[provider]
    for pattern in spec["prefer"]:
        matches = [m for m in models if re.search(pattern, m, re.I)]
        if matches:
            # Anthropic lists newest first; elsewhere prefer the newest stable version.
            return matches[0] if spec.get("ordered") else max(matches, key=_version)
    return models[0] if models else spec["fallback"]


def list_models(provider: str, key: str) -> list[str]:
    spec = ai_config.PROVIDERS[provider]
    if spec.get("auth_check"):
        # OpenRouter's model list is public, so validate the key separately.
        _provider_request(provider, "GET", spec["auth_check"], key, timeout=15)
    path = spec["models"] + ("?limit=100" if spec["style"] == "anthropic" else "")
    data = _provider_request(provider, "GET", path, key, timeout=20, limit=_MAX_LIST)
    models = []
    for item in data.get("data") if isinstance(data.get("data"), list) else []:
        if not isinstance(item, dict) or item.get("active") is False or not isinstance(item.get("id"), str):
            continue
        model = item["id"].removeprefix("models/")
        if not ai_config.valid_model(model) or _NOT_CHAT.search(model):
            continue
        if spec.get("free_only") and not _free(item):
            continue
        models.append(model)
    models = list(dict.fromkeys(models))
    return models if spec.get("ordered") else sorted(models)


# --------------------------------------------------------------------------- public API


def _base(data: dict) -> dict:
    if data["mode"] == "api":
        provider = data["provider"]
        label = ai_config.PROVIDERS[provider]["label"]
        model = ai_config.api_model(data, provider)
        return {"mode": "api", "provider": provider, "provider_label": label, "model": model, "label": f"{label} · {model}"}
    model = data["ollama_model"]
    return {"mode": "ollama", "provider": None, "provider_label": "Ollama", "model": model, "label": f"Local · {model}"}


def model_status(data: dict | None = None) -> dict:
    """What would answer the next question. API mode never calls the provider here."""
    data = data or ai_config.load()
    base = _base(data)
    if data["mode"] == "api":
        if not ai_config.api_key(data, data["provider"]):
            return {**base, "state": "needs_key", "detail": f"Add your {base['provider_label']} API key in PrepTrack AI settings, or switch back to Ollama."}
        return {**base, "state": "ready", "detail": f"Answers come from {base['provider_label']} using your key."}
    try:
        _verify_local(base["model"])
        return {**base, "state": "ready", "detail": "Local model ready"}
    except TutorIssue as exc:
        return {**base, "state": exc.state, "detail": str(exc)}


def probe() -> dict:
    """The Test connection button: checks the configured backend for real and lists its models."""
    data = ai_config.load()
    try:
        if data["mode"] == "ollama":
            models = ollama_models()
            status = model_status(data)
            if status["state"] == "missing_model" and models:
                status = {**status, "detail": f"{data['ollama_model']} is not installed. Installed models: {', '.join(models[:6])}."}
            return {"ok": status["state"] == "ready", "status": status, "models": models, "config": ai_config.public(data)}
        provider = data["provider"]
        spec = ai_config.PROVIDERS[provider]
        key = ai_config.api_key(data, provider)
        if not key:
            return {"ok": False, "status": model_status(data), "models": [], "config": ai_config.public(data)}
        models = list_models(provider, key)
        if not data["models"].get(provider) and models:
            data = ai_config.update({"model": pick_model(provider, models)})
        status = model_status(data)
        if models and not spec.get("free_only") and status["model"] not in models:
            status = {**status, "state": "missing_model", "detail": f"Your key works, but {status['model']} is not in your {spec['label']} model list. Pick another model."}
        else:
            status = {**status, "detail": f"Connected to {spec['label']}. Your key works."}
        return {"ok": status["state"] == "ready", "status": status, "models": models, "config": ai_config.public(data)}
    except TutorIssue as exc:
        return {"ok": False, "status": {**_base(data), "state": exc.state, "detail": str(exc)}, "models": [], "config": ai_config.public(data)}


def ask(question: str, history: list[dict]) -> dict:
    reading = library(question, limit=5)
    if not reading["topics"] and history and re.search(r"\b(it|this|that|more|another|example|complexity|why)\b", question, re.I):
        # Resolve short follow-ups such as 'another example?' using previous user turns.
        for turn in reversed(history):
            if turn["role"] == "user":
                reading = library(turn["content"], limit=5)
                if reading["topics"]:
                    break
    data = ai_config.load()
    status = model_status(data)
    result = {**reading, "status": status, "answer": None}
    if status["state"] != "ready":
        return result
    gate = _LOCAL if data["mode"] == "ollama" else _REMOTE
    if not gate.acquire(blocking=False):
        result["status"] = {**status, "state": "busy", "detail": "PrepTrack AI is answering another question. Try again when it finishes."}
        return result
    try:
        notes = "\n".join(f"{t['name']}: {t['summary']}" for t in reading["topics"])
        messages = _merge([{"role": "system", "content": _SYSTEM + ("\n\nRoadmap topics:\n" + notes if notes else "")},
                           *history, {"role": "user", "content": question}])
        if data["mode"] == "ollama":
            text, truncated = _ollama_chat(status["model"], messages)
        else:
            provider = data["provider"]
            key = ai_config.api_key(data, provider)
            if not data["models"].get(provider):
                # First question without a chosen model: pick a current one instead of a
                # possibly retired built-in default, and remember it.
                try:
                    models = list_models(provider, key)
                    if models:
                        data = ai_config.update({"model": pick_model(provider, models)})
                        status = result["status"] = model_status(data)
                except TutorIssue:
                    pass
            text, truncated = _api_chat(provider, key, status["model"], messages)
        if not text:
            raise TutorIssue("unavailable", f"{status['provider_label']} did not return an answer. Please try again.")
        result["answer"] = text + ("\n\n[Response limit reached. Ask me to continue.]" if truncated else "")
    except TutorIssue as exc:
        result["status"] = {**status, "state": exc.state, "detail": str(exc)}
    finally:
        gate.release()
    return result

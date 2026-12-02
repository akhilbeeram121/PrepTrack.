"""PrepTrack AI: a read-only interview tutor that answers through the learner's own API key.

Providers: FreeLLMAPI (a self-hosted router behind one unified key, with automatic model
routing) or a direct key for Gemini, Groq, OpenRouter, OpenAI or Anthropic. There are no
agent tools, URL fetching or shell. Only the question, a few recent chat turns and
roadmap topic summaries are sent; the learner's plan and progress never are.

Built-in providers are fixed HTTPS hosts. A FreeLLMAPI URL is chosen by the learner, so
every call resolves it again, rejects addresses it may not reach (any non-public address
when PrepTrack serves many learners), connects only to the vetted address and never
follows redirects.
"""
from __future__ import annotations

import ipaddress
import json
import re
import socket
from dataclasses import dataclass
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from threading import BoundedSemaphore, Lock
from urllib.parse import urlsplit

from . import ai_config, https
from .tutor_resources import library

_MAX_BODY = 1024 * 1024
_MAX_LIST = 4 * 1024 * 1024
# Model calls are slow: each learner gets one at a time and the server a few in total,
# so tutor requests can never occupy every web server thread.
_GLOBAL = BoundedSemaphore(6)
_ACTIVE: set[int] = set()
_ACTIVE_LOCK = Lock()
_THINK = re.compile(r"<think>.*?(?:</think>|\Z)\s*", re.S | re.I)
_SECRETISH = re.compile(r"\b(?:sk|gsk|sk-or|sk-ant|AIza|freellmapi)[\w-]{6,}")
_ROUTED = re.compile(r"[\w.:/@+-]{1,120}")
_NOT_CHAT = re.compile(r"embed|tts|whisper|transcri|audio|realtime|dall-e|imagen|image-|moderation|guard|veo|lyria|aqa|computer-use|video|speech", re.I)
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


@dataclass(frozen=True)
class _Target:
    scheme: str
    host: str
    port: int
    path: str
    custom: bool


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


# --------------------------------------------------------------------------- where a request goes


def _target(provider: str, data: dict) -> _Target:
    spec = ai_config.PROVIDERS[provider]
    if not spec.get("custom_url"):
        return _Target("https", spec["host"], 443, "", False)
    parts = urlsplit(ai_config.normalize_base_url(ai_config.base_url(data)))
    return _Target(parts.scheme, parts.hostname, parts.port or (443 if parts.scheme == "https" else 80), parts.path, True)


def _allowed(ip) -> bool:
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    if ai_config.multi_user():
        # A shared server must never be steered at its own network or cloud metadata.
        return ip.is_global and not ip.is_multicast
    # On your own computer FreeLLMAPI usually runs on localhost or your home network.
    return not (ip.is_link_local or ip.is_multicast or ip.is_unspecified or ip.is_reserved)


def _addresses(target: _Target) -> list[str]:
    label = f"{target.host}:{target.port}"
    try:
        infos = socket.getaddrinfo(target.host, target.port, type=socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError) as exc:
        raise TutorIssue("offline", f"Cannot find {target.host}. Check the FreeLLMAPI URL in PrepTrack AI settings.") from exc
    vetted = []
    for *_, sockaddr in infos:
        try:
            ip = ipaddress.ip_address(str(sockaddr[0]).split("%", 1)[0])
        except ValueError:
            continue
        if not _allowed(ip):
            raise TutorIssue("blocked_url", f"PrepTrack is not allowed to connect to {label}. "
                             + ("Use FreeLLMAPI's public https:// address." if ai_config.multi_user() else "Use localhost or your network address."))
        vetted.append(str(sockaddr[0]))
    if not vetted:
        raise TutorIssue("offline", f"Cannot find {target.host}. Check the FreeLLMAPI URL in PrepTrack AI settings.")
    return list(dict.fromkeys(vetted))


def _connection(target: _Target, timeout: int):
    if target.scheme == "https":
        conn = HTTPSConnection(target.host, target.port, timeout=timeout, context=https.context())
    else:
        conn = HTTPConnection(target.host, target.port, timeout=timeout)
    if target.custom:
        vetted = _addresses(target)

        def pinned(address, timeout=None, source_address=None):
            # TLS and the Host header still use the name; the socket only goes to vetted IPs.
            last: OSError | None = None
            for ip in vetted:
                try:
                    return socket.create_connection((ip, address[1]), timeout, source_address)
                except OSError as exc:
                    last = exc
            raise last or OSError("no address")

        conn._create_connection = pinned
    return conn


# --------------------------------------------------------------------------- API providers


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
        return TutorIssue("unavailable", f"{label} is having problems (HTTP {status}). Try again shortly.{suffix}")
    return TutorIssue("rejected", f"{label} rejected the request (HTTP {status}).{suffix}")


def _provider_request(provider: str, method: str, path: str, key: str, data: dict, body: dict | None = None, *,
                      timeout: int = 90, limit: int = _MAX_BODY) -> tuple[dict, str]:
    """JSON response plus the model FreeLLMAPI routed to (its X-Routed-Via header)."""
    spec = ai_config.PROVIDERS[provider]
    label = spec["label"]
    headers = {"Accept": "application/json", "User-Agent": "PrepTrack/1.0 (interview study planner)"}
    if spec["style"] == "anthropic":
        headers.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
    else:
        headers["Authorization"] = f"Bearer {key}"
    if provider == "openrouter":
        headers.update({"HTTP-Referer": "https://preptrack.local", "X-Title": "PrepTrack"})
    payload = None
    if body is not None:
        payload = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    try:
        target = _target(provider, data)
    except ValueError as exc:
        raise TutorIssue("blocked_url", f"{exc} Fix the FreeLLMAPI URL in PrepTrack AI settings.") from exc
    conn = None
    try:
        conn = _connection(target, timeout)
        # http.client never follows redirects, so a reply can't bounce the key elsewhere.
        conn.request(method, target.path + path, payload, headers)
        response = conn.getresponse()
        if response.status != 200:
            raise _http_issue(label, response.status, _provider_message(response.read(65536), key))
        routed = response.getheader("X-Routed-Via", "") or ""
        return _read_json(response, limit), routed if _ROUTED.fullmatch(routed) else ""
    except TutorIssue:
        raise
    except TimeoutError as exc:
        raise TutorIssue("timeout", f"{label} took too long to answer. Try again or choose a faster model.") from exc
    except (OSError, HTTPException) as exc:
        if target.custom:
            where = f"{target.scheme}://{target.host}:{target.port}{target.path}"
            raise TutorIssue("offline", f"Cannot reach FreeLLMAPI at {where}. Start it (Docker or the desktop app) "
                             "or fix the URL in PrepTrack AI settings.") from exc
        raise TutorIssue("offline", f"Cannot reach {label}. Check your internet connection.") from exc
    except (ValueError, RecursionError) as exc:
        raise TutorIssue("unavailable", f"{label} returned an unreadable response.") from exc
    finally:
        if conn is not None:
            conn.close()


def _api_chat(provider: str, key: str, model: str, messages: list[dict], data: dict) -> tuple[str, bool, str]:
    spec = ai_config.PROVIDERS[provider]
    if spec["style"] == "anthropic":
        body = {"model": model, "max_tokens": spec["max_tokens"], "system": messages[0]["content"], "messages": messages[1:]}
        reply, routed = _provider_request(provider, "POST", spec["chat"], key, data, body)
        blocks = reply.get("content")
        text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text") if isinstance(blocks, list) else ""
        return _clean(text), reply.get("stop_reason") == "max_tokens", routed
    body = {"model": model, "messages": messages, spec["tokens"]: spec["max_tokens"]}
    if spec["temperature"]:
        body["temperature"] = 0.35
    reply, routed = _provider_request(provider, "POST", spec["chat"], key, data, body)
    choices = reply.get("choices")
    first = choices[0] if isinstance(choices, list) and choices and isinstance(choices[0], dict) else {}
    message = first.get("message") if isinstance(first.get("message"), dict) else {}
    content = message.get("content")
    if isinstance(content, list):
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    return _clean(content if isinstance(content, str) else ""), first.get("finish_reason") == "length", routed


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


def list_models(provider: str, key: str, data: dict) -> list[str]:
    spec = ai_config.PROVIDERS[provider]
    if spec.get("auth_check"):
        # OpenRouter's model list is public, so validate the key separately.
        _provider_request(provider, "GET", spec["auth_check"], key, data, timeout=15)
    path = spec["models"] + ("?limit=100" if spec["style"] == "anthropic" else "")
    reply, _ = _provider_request(provider, "GET", path, key, data, timeout=20, limit=_MAX_LIST)
    models = [m["id"] for m in ai_config.AUTO_MODELS] if spec.get("custom_url") else []
    for item in reply.get("data") if isinstance(reply.get("data"), list) else []:
        if not isinstance(item, dict) or item.get("active") is False or not isinstance(item.get("id"), str):
            continue
        model = item["id"].removeprefix("models/")
        if not ai_config.valid_model(model) or _NOT_CHAT.search(model):
            continue
        if spec.get("free_only") and not _free(item):
            continue
        models.append(model)
    models = list(dict.fromkeys(models))
    if spec.get("ordered") or spec.get("custom_url"):
        return models
    return sorted(models)


# --------------------------------------------------------------------------- public API


def _base(data: dict) -> dict:
    provider = data["provider"]
    label = ai_config.PROVIDERS[provider]["label"]
    model = ai_config.api_model(data, provider)
    return {"provider": provider, "provider_label": label, "model": model, "label": f"{label} · {model}"}


def model_status(user, data: dict | None = None) -> dict:
    """What would answer the next question. Never calls the provider."""
    data = data or ai_config.load(user)
    base = _base(data)
    if not ai_config.api_key(data, data["provider"]):
        if data["provider"] == ai_config.FREELLMAPI:
            detail = "Install FreeLLMAPI, then paste its unified key (freellmapi-…) in PrepTrack AI settings."
        else:
            detail = f"Add your {base['provider_label']} API key in PrepTrack AI settings."
        return {**base, "state": "needs_key", "detail": detail}
    return {**base, "state": "ready", "detail": f"Answers come from {base['provider_label']} using your key."}


def probe(user) -> dict:
    """The Test connection button: checks the configured provider for real and lists its models."""
    data = ai_config.load(user)
    provider = data["provider"]
    spec = ai_config.PROVIDERS[provider]
    try:
        key = ai_config.api_key(data, provider)
        if not key:
            return {"ok": False, "status": model_status(user, data), "models": [], "config": ai_config.public(user, data)}
        models = list_models(provider, key, data)
        if not data["models"].get(provider) and models and not spec.get("custom_url"):
            data = ai_config.update(user, {"model": pick_model(provider, models)})
        status = model_status(user, data)
        if models and not spec.get("free_only") and status["model"] not in models:
            status = {**status, "state": "missing_model",
                      "detail": f"Your key works, but {status['model']} is not available from {spec['label']} right now. Pick another model"
                                + (" or Auto." if spec.get("custom_url") else ".")}
        else:
            status = {**status, "detail": f"Connected to {spec['label']}. Your key works."}
        return {"ok": status["state"] == "ready", "status": status, "models": models, "config": ai_config.public(user, data)}
    except TutorIssue as exc:
        return {"ok": False, "status": {**_base(data), "state": exc.state, "detail": str(exc)}, "models": [],
                "config": ai_config.public(user, data)}


def _acquire(user_id: int) -> bool:
    with _ACTIVE_LOCK:
        if user_id in _ACTIVE or not _GLOBAL.acquire(blocking=False):
            return False
        _ACTIVE.add(user_id)
        return True


def _release(user_id: int) -> None:
    with _ACTIVE_LOCK:
        _ACTIVE.discard(user_id)
        _GLOBAL.release()


def ask(user, question: str, history: list[dict]) -> dict:
    reading = library(question, limit=5)
    if not reading["topics"] and history and re.search(r"\b(it|this|that|more|another|example|complexity|why)\b", question, re.I):
        # Resolve short follow-ups such as 'another example?' using previous user turns.
        for turn in reversed(history):
            if turn["role"] == "user":
                reading = library(turn["content"], limit=5)
                if reading["topics"]:
                    break
    data = ai_config.load(user)
    status = model_status(user, data)
    result = {**reading, "status": status, "answer": None}
    if status["state"] != "ready":
        return result
    if not _acquire(user.pk):
        result["status"] = {**status, "state": "busy", "detail": "PrepTrack AI is answering another question. Try again when it finishes."}
        return result
    try:
        notes = "\n".join(f"{t['name']}: {t['summary']}" for t in reading["topics"])
        messages = _merge([{"role": "system", "content": _SYSTEM + ("\n\nRoadmap topics:\n" + notes if notes else "")},
                           *history, {"role": "user", "content": question}])
        provider = data["provider"]
        key = ai_config.api_key(data, provider)
        if not data["models"].get(provider) and not ai_config.PROVIDERS[provider].get("custom_url"):
            # First question without a chosen model: pick a current one instead of a
            # possibly retired built-in default, and remember it.
            try:
                models = list_models(provider, key, data)
                if models:
                    data = ai_config.update(user, {"model": pick_model(provider, models)})
                    status = result["status"] = model_status(user, data)
            except TutorIssue:
                pass
        text, truncated, routed = _api_chat(provider, key, status["model"], messages, data)
        if not text:
            raise TutorIssue("unavailable", f"{status['provider_label']} did not return an answer. Please try again.")
        result["answer"] = text + ("\n\n[Response limit reached. Ask me to continue.]" if truncated else "")
        if routed:
            result["status"] = {**result["status"], "routed_via": routed}
    except TutorIssue as exc:
        result["status"] = {**status, "state": exc.state, "detail": str(exc)}
    finally:
        _release(user.pk)
    return result

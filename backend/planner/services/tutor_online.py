"""Explicitly opted-in keyword search; never receives a learner's chat or plan."""
from __future__ import annotations

import gzip
import html
import json
import ssl
import sys
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
from io import BytesIO
from pathlib import Path
from urllib.parse import urlencode

from django.core.cache import cache

_HOST = "api.stackexchange.com"
_LIMIT = 128 * 1024
_BACKOFF = "tutor:stackoverflow:backoff"


def _request(query: str) -> dict:
    params = urlencode({"site": "stackoverflow", "q": query, "answers": 1, "sort": "relevance", "pagesize": 5})
    context = ssl.create_default_context()
    # Some python.org macOS installs have no bundled trust roots. Use the system
    # CA bundle in that case, never unverified TLS.
    if sys.platform == "darwin" and not context.cert_store_stats()["x509_ca"] and Path("/etc/ssl/cert.pem").is_file():
        context.load_verify_locations("/etc/ssl/cert.pem")
    conn = HTTPSConnection(_HOST, timeout=6, context=context)
    try:
        conn.request("GET", "/2.3/search/advanced?" + params, headers={
            "User-Agent": "PrepTrack/1.0 (local interview study planner)",
            "Accept": "application/json", "Accept-Encoding": "gzip",
        })
        response = conn.getresponse()
        if response.status in (429, 503):
            cache.set(_BACKOFF, True, 60)
        if response.status != 200:
            raise ValueError("search unavailable")
        raw = response.read(_LIMIT + 1)
        if len(raw) > _LIMIT:
            raise ValueError("oversize response")
        if response.getheader("Content-Encoding", "").lower() == "gzip":
            with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
                raw = stream.read(_LIMIT + 1)
        if len(raw) > _LIMIT:
            raise ValueError("oversize response")
        data = json.loads(raw)
        if not isinstance(data, dict) or not isinstance(data.get("items"), list):
            raise ValueError("not a list of results")
        return data
    finally:
        conn.close()


def search(query: str) -> tuple[list[dict], str]:
    key = "tutor:stackoverflow:" + sha256(query.casefold().encode()).hexdigest()
    saved = cache.get(key)
    if saved is not None:
        return saved, "" if saved else "No answered Stack Overflow questions matched those keywords."
    if cache.get(_BACKOFF):
        return [], "Stack Overflow is rate-limiting searches. Your local reading list is still available."
    try:
        data = _request(query)
        if type(data.get("backoff")) is int and data["backoff"] > 0:
            cache.set(_BACKOFF, True, data["backoff"])
        links = []
        for item in data["items"][:5]:
            if not isinstance(item, dict):
                continue
            qid, title, owner = item.get("question_id"), item.get("title"), item.get("owner")
            if type(qid) is int and qid > 0 and isinstance(title, str) and title.strip():
                links.append({"title": html.unescape(title)[:240], "kind": "Community Q&A", "site": "Stack Overflow",
                              "url": f"https://stackoverflow.com/questions/{qid}",
                              "author": html.unescape(str(owner.get("display_name", "")))[:100] if isinstance(owner, dict) else ""})
        cache.set(key, links, 300)
        return links, "" if links else "No answered Stack Overflow questions matched those keywords."
    except (ValueError, OSError, HTTPException, EOFError, RecursionError):
        return [], "Stack Overflow could not be reached. Your local reading list is still available."

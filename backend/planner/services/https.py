"""Verified TLS for outbound calls (AI providers and the question dataset download)."""
from __future__ import annotations

import ssl
from functools import lru_cache
from pathlib import Path

_BUNDLES = ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt")


@lru_cache(maxsize=1)
def context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    # Some python.org macOS builds start with an empty trust store. Load the system
    # bundle in that case; certificate verification is never disabled.
    if not ctx.cert_store_stats()["x509_ca"]:
        for bundle in _BUNDLES:
            if Path(bundle).is_file():
                ctx.load_verify_locations(bundle)
                break
    return ctx

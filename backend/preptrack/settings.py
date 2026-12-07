"""Django settings for PrepTrack.

Two ways to run it:

* Local mode (default): one learner on this computer, SQLite next to this file, the
  server bound to 127.0.0.1 only. There is no login; every state-changing API call
  must pass Django's CSRF check, ``ALLOWED_HOSTS`` blocks DNS rebinding and the API
  only accepts JSON bodies, so other websites open in your browser cannot drive it.
* Multi-user mode: set ``SUPABASE_URL`` (+ ``SUPABASE_ANON_KEY``). Every API call must
  carry a Supabase Auth access token, which is verified on each request, and every
  learner only ever sees their own plan. ``DATABASE_URL`` points at Postgres
  (for example Supabase's managed, backed-up Postgres).

Secrets come from the environment only. See ``.env.example`` in the project root.
"""

from __future__ import annotations

import datetime
import os
import re
import secrets
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit
from zoneinfo import ZoneInfo

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
# Company-tagged problems downloaded by `manage.py import_question_dataset`.
PREPTRACK_DATASET_PATH = Path(os.environ.get("PREPTRACK_DATASET_PATH") or BASE_DIR / ".dataset" / "company_questions.json")


def _env_flag(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_list(name: str) -> list[str]:
    return [item.strip() for item in os.environ.get(name, "").split(",") if item.strip()]


# --------------------------------------------------------------------------- sign-in mode

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", "").strip()
# Only for projects that still sign tokens with the legacy shared secret (HS256).
# Projects with asymmetric signing keys are verified through their public JWKS.
SUPABASE_JWT_SECRET = os.environ.get("SUPABASE_JWT_SECRET", "").strip()
# Server-only admin key: creates username accounts and resets passwords after a correct
# security answer. Never sent to the browser.
SUPABASE_SECRET_KEY = os.environ.get("SUPABASE_SECRET_KEY", "").strip()
# Learners sign in with a username; Supabase Auth stores it as <username>@<this domain>.
# ".invalid" is reserved (RFC 2606), so no email can ever be delivered to these addresses.
PREPTRACK_LOGIN_DOMAIN = "users.preptrack.invalid"
PREPTRACK_AUTH = "supabase" if SUPABASE_URL else "local"
if PREPTRACK_AUTH == "supabase":
    _parts = urlsplit(SUPABASE_URL)
    if _parts.scheme != "https" or not _parts.hostname or _parts.path or _parts.query or _parts.username:
        raise ImproperlyConfigured("SUPABASE_URL must look like https://<project-ref>.supabase.co")
    if not SUPABASE_ANON_KEY:
        raise ImproperlyConfigured("Set SUPABASE_ANON_KEY (the public anon/publishable key) together with SUPABASE_URL.")
    if not os.environ.get("DJANGO_SECRET_KEY"):
        raise ImproperlyConfigured("Multi-user mode needs DJANGO_SECRET_KEY in the environment (the same value on every server).")


def _load_secret_key() -> str:
    """Use DJANGO_SECRET_KEY if set, otherwise a random key persisted locally."""
    env_key = os.environ.get("DJANGO_SECRET_KEY")
    if env_key:
        return env_key
    key_file = BASE_DIR / ".secret_key"
    if key_file.exists():
        return key_file.read_text(encoding="utf-8").strip()
    key = secrets.token_urlsafe(50)
    key_file.write_text(key, encoding="utf-8")
    os.chmod(key_file, 0o600)
    return key


def _local_timezone_name() -> str:
    """Resolve the machine's IANA time zone so "today" matches your clock."""
    for candidate in (os.environ.get("PREPTRACK_TIMEZONE"), os.environ.get("TZ")):
        if candidate:
            try:
                ZoneInfo(candidate)
                return candidate
            except Exception:  # noqa: BLE001 - fall through to detection
                pass
    try:
        target = os.path.realpath("/etc/localtime")
        marker = "zoneinfo/"
        if marker in target:
            name = target.split(marker, 1)[1]
            ZoneInfo(name)
            return name
    except Exception:  # noqa: BLE001
        pass
    return "UTC"


SECRET_KEY = _load_secret_key()
DEBUG = _env_flag("PREPTRACK_DEBUG")

# Loopback only by default. ALLOWED_HOSTS also defeats DNS-rebinding attacks.
# Hosting platforms (Render) announce the public host name; use it unless hosts are set explicitly.
LOOPBACK_HOSTS = ["127.0.0.1", "localhost"]
PLATFORM_HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip().lower()
ALLOWED_HOSTS = _env_list("PREPTRACK_ALLOWED_HOSTS") or ([PLATFORM_HOST] if PLATFORM_HOST and PREPTRACK_AUTH == "supabase" else LOOPBACK_HOSTS)
if PREPTRACK_AUTH == "local" and any(host not in LOOPBACK_HOSTS for host in ALLOWED_HOSTS):
    # Local mode has no sign-in, so it must never answer for another host name.
    raise ImproperlyConfigured("Local mode only serves 127.0.0.1/localhost. Set SUPABASE_URL to enable sign-in first.")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "planner",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "planner.middleware.SecurityHeadersMiddleware",
    "planner.auth.MemberMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "preptrack.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "preptrack.wsgi.application"

LOCAL_DB_HOSTS = {"127.0.0.1", "localhost", "::1"}


def _database() -> dict:
    """SQLite by default; Postgres (e.g. Supabase) when DATABASE_URL is set."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        return {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": Path(os.environ.get("PREPTRACK_DB_PATH", BASE_DIR / "db.sqlite3")),
            "OPTIONS": {
                "timeout": 20,
                "transaction_mode": "IMMEDIATE",
                "init_command": "PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;",
            },
        }
    parts = urlsplit(url)
    if parts.scheme not in ("postgres", "postgresql") or not parts.hostname:
        raise ImproperlyConfigured("DATABASE_URL must look like postgresql://user:password@host:port/dbname")
    query = dict(parse_qsl(parts.query))
    # Managed databases are reached over TLS; only a database on this computer may skip it.
    sslmode = query.pop("sslmode", "") or ("prefer" if parts.hostname in LOCAL_DB_HOSTS else "require")
    if parts.hostname not in LOCAL_DB_HOSTS and sslmode not in ("require", "verify-ca", "verify-full"):
        raise ImproperlyConfigured("A remote DATABASE_URL must use sslmode=require (or verify-ca / verify-full).")
    options = {"sslmode": sslmode, "connect_timeout": 10}
    if query.get("sslrootcert"):
        # A relative path names a CA bundled with the app, e.g. preptrack/certs/supabase-root-2021-ca.crt.
        root = query["sslrootcert"]
        options["sslrootcert"] = root if root == "system" or Path(root).is_absolute() else str(BASE_DIR / root)
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(parts.path.lstrip("/")) or "postgres",
        "USER": unquote(parts.username or ""),
        "PASSWORD": unquote(parts.password or ""),
        "HOST": parts.hostname,
        "PORT": str(parts.port or 5432),
        # Works with Supabase's connection pooler (transaction mode): no server-side
        # cursors and no persistent connections. Django binds parameters client-side.
        "CONN_MAX_AGE": 0,
        "DISABLE_SERVER_SIDE_CURSORS": True,
        "OPTIONS": options,
    }


DATABASES = {"default": _database()}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = _local_timezone_name()
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATIC_ROOT.mkdir(exist_ok=True)
STATICFILES_DIRS = [FRONTEND_DIST] if FRONTEND_DIST.is_dir() else []
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

_HASHED_ASSET = re.compile(r"^assets/.+-[A-Za-z0-9_-]{8,}\.[A-Za-z0-9]+$")


def _immutable_file_test(path: str, url: str) -> bool:
    """Vite emits content-hashed file names under assets/, so cache them forever."""
    relative = url[len(STATIC_URL):] if url.startswith(STATIC_URL) else url
    return bool(_HASHED_ASSET.match(relative))


WHITENOISE_IMMUTABLE_FILE_TEST = _immutable_file_test

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    # JSON only: cross-site HTML forms cannot post JSON without a CORS preflight.
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_AUTHENTICATION_CLASSES": ["planner.auth.MemberAuthentication"],
    # Fail closed: every endpoint needs a verified learner unless it opts out explicitly.
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated", "planner.access.PaidFeature"],
    "UNAUTHENTICATED_USER": None,
    "EXCEPTION_HANDLER": "planner.exceptions.exception_handler",
    "DEFAULT_THROTTLE_RATES": {
        "tutor": "20/min", "billing": "20/min", "onboarding": "10/min", "auth": "10/min", "feedback": "5/min",
        # Sign-in relay to Supabase Auth, per client address (sign-ins, token refreshes, sign-outs).
        "auth_proxy": "90/min",
    },
}

# The Vite dev server (npm run dev) proxies /api to Django from these origins.
CSRF_TRUSTED_ORIGINS = ["http://127.0.0.1:5173", "http://localhost:5173", *_env_list("PREPTRACK_TRUSTED_ORIGINS"),
                        *([f"https://{PLATFORM_HOST}"] if PLATFORM_HOST and PREPTRACK_AUTH == "supabase" else [])]
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SAMESITE = "Lax"
SECURE_REFERRER_POLICY = "same-origin"
# Hosted (multi-user) mode runs behind the platform's HTTPS proxy: trust its scheme header,
# redirect plain http, and mark cookies secure. Local mode stays plain http on loopback.
if PREPTRACK_AUTH == "supabase":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SECURE_REDIRECT_EXEMPT = [r"^api/health/$"]
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SECURE_HSTS_INCLUDE_SUBDOMAINS = False
    USE_X_FORWARDED_HOST = False
X_FRAME_OPTIONS = "DENY"

# --------------------------------------------------------------------------- secrets for features

# Encrypts saved PrepTrack AI API keys (a Fernet key). Derived from SECRET_KEY when unset.
PREPTRACK_ENCRYPTION_KEY = os.environ.get("PREPTRACK_ENCRYPTION_KEY", "").strip()
# Razorpay keys for Pro checkout. Set them in the hosting environment (Render → Environment),
# never in git. They do nothing while the PrepTrack Pro switch below is off.
RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "").strip()
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "").strip()
RAZORPAY_WEBHOOK_SECRET = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "").strip()

# --------------------------------------------------------------------------- PrepTrack Pro switch
#
# OFF (None): every learner gets the whole app free. No trial, no plans, no prices, no payment
# screens or billing API anywhere, and nobody is told about Pro.
#
# ON: set it to the launch date and deploy, e.g.
#
#     PREPTRACK_PAYMENTS = "2027-03-01"
#
# From that day each learner has a 7-day free trial (learners who joined earlier get their 7
# days counted from the launch date, so nobody is locked out on launch day). After the trial
# the daily planner, smart schedule, progress, weekly assessments, interview questions and
# PrepTrack AI need a plan (₹77/month or ₹399/year); the dashboard, roadmap and Settings stay
# open. The lock itself only applies once the three RAZORPAY_* keys above are set, so learners
# can actually pay; until then the plans are shown but can't be bought and nothing is locked.
PREPTRACK_PAYMENTS: "2026-12-08" | None = os.environ.get("PREPTRACK_PAYMENTS", "").strip() or None
#str | None = None

if PREPTRACK_PAYMENTS not in (None, False, ""):
    try:
        datetime.date.fromisoformat(PREPTRACK_PAYMENTS)
    except (TypeError, ValueError):
        raise ImproperlyConfigured('PREPTRACK_PAYMENTS must be None (Pro off) or the launch date as "YYYY-MM-DD".') from None

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simple": {"format": "[{levelname}] {name}: {message}", "style": "{"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "simple"}},
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {"django.request": {"handlers": ["console"], "level": "WARNING", "propagate": False}},
}

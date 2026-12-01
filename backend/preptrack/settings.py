"""Django settings for PrepTrack.

PrepTrack is a local, single-user, zero-cost application:
- SQLite database stored next to this file (``db.sqlite3``).
- The server is only ever bound to the loopback interface (127.0.0.1).
- There is no login; instead every state-changing API call must pass Django's
  CSRF check, ``ALLOWED_HOSTS`` blocks DNS-rebinding, and the API only accepts
  JSON bodies, so other websites open in your browser cannot drive the API.
"""

from __future__ import annotations

import os
import re
import secrets
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
# Default local model. The tutor's Ollama socket always stays on loopback.
PREPTRACK_OLLAMA_MODEL = os.environ.get("PREPTRACK_OLLAMA_MODEL", "qwen2.5:3b").strip()
# PrepTrack AI mode, models and optional API keys: an owner-only file outside the
# database, never returned to the browser and never committed (see .gitignore).
PREPTRACK_AI_SETTINGS_PATH = Path(os.environ.get("PREPTRACK_AI_SETTINGS_PATH") or BASE_DIR / ".ai_settings.json")
# Company-tagged problems downloaded by `manage.py import_question_dataset`.
PREPTRACK_DATASET_PATH = Path(os.environ.get("PREPTRACK_DATASET_PATH") or BASE_DIR / ".dataset" / "company_questions.json")


def _env_flag(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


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

# Loopback only. ALLOWED_HOSTS also defeats DNS-rebinding attacks.
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]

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

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": Path(os.environ.get("PREPTRACK_DB_PATH", BASE_DIR / "db.sqlite3")),
        "OPTIONS": {
            "timeout": 20,
            "transaction_mode": "IMMEDIATE",
            "init_command": "PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;",
        },
    }
}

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
    "DEFAULT_AUTHENTICATION_CLASSES": ["planner.auth.LocalCsrfAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "UNAUTHENTICATED_USER": None,
    "EXCEPTION_HANDLER": "planner.exceptions.exception_handler",
}

# The Vite dev server (npm run dev) proxies /api to Django from these origins.
CSRF_TRUSTED_ORIGINS = ["http://127.0.0.1:5173", "http://localhost:5173"]
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SAMESITE = "Lax"
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simple": {"format": "[{levelname}] {name}: {message}", "style": "{"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "simple"}},
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {"django.request": {"handlers": ["console"], "level": "WARNING", "propagate": False}},
}

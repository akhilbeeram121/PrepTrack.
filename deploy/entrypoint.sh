#!/bin/sh
# Container start: apply migrations (through the session pooler when one is given), refresh
# the question dataset if it is older than a month, then serve on all container interfaces.
# The container itself is only reachable through the platform's HTTPS proxy.
set -eu
cd /app/backend

MIGRATE_URL="${MIGRATE_DATABASE_URL:-${DATABASE_URL:-}}"
echo "preptrack: applying migrations"
DATABASE_URL="$MIGRATE_URL" python manage.py migrate --noinput

if ! python manage.py import_question_dataset --if-older-than 30; then
  echo "preptrack: question dataset download failed; curated questions still work"
fi

PORT="${PORT:-8000}"
echo "preptrack: serving on port $PORT"
# Only the platform's HTTPS proxy can reach this container, so trust exactly one upstream hop
# for the X-Forwarded-Proto header (Django's SECURE_PROXY_SSL_HEADER reads it); every other
# forwarded header is still dropped.
exec waitress-serve --listen="0.0.0.0:$PORT" --threads="${WEB_THREADS:-6}" --ident=PrepTrack \
  --trusted-proxy='*' --trusted-proxy-count=1 --trusted-proxy-headers=x-forwarded-proto \
  --clear-untrusted-proxy-headers preptrack.wsgi:application

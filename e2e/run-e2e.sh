#!/usr/bin/env bash
# Runs the browser smoke test against a throwaway copy of the app on 127.0.0.1:8001.
# Your real data (backend/db.sqlite3, backend/.ai_settings.json, backend/.dataset/) is never touched.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCRATCH="$(mktemp -d)"
export PREPTRACK_DB_PATH="$SCRATCH/preptrack-e2e.sqlite3"
export PREPTRACK_AI_SETTINGS_PATH="$SCRATCH/ai-settings.json"
# A small synthetic question set, so the test needs no download.
export PREPTRACK_DATASET_PATH="$ROOT/e2e/fixtures/company_questions.json"

cd "$ROOT/frontend" && npm run build --silent
cd "$ROOT/backend"
.venv/bin/python manage.py migrate --noinput >/dev/null
.venv/bin/python manage.py seed_demo >/dev/null
.venv/bin/python manage.py collectstatic --noinput --clear >/dev/null
.venv/bin/waitress-serve --listen=127.0.0.1:8001 --threads=4 preptrack.wsgi:application >/dev/null 2>&1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null || true; rm -rf "$SCRATCH"' EXIT
sleep 2
cd "$ROOT/frontend" && BASE_URL=http://127.0.0.1:8001 node e2e/smoke.mjs

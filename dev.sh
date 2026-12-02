#!/usr/bin/env bash
# Development mode with hot reload: Django API on 127.0.0.1:8000, Vite UI on 127.0.0.1:5173.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Sign-in (Supabase) and database settings, if this computer has a private .env.
if [ -f "$ROOT/.env" ]; then set -a; . "$ROOT/.env"; set +a; fi
cd "$ROOT/backend"
[ -x .venv/bin/python ] || { python3 -m venv .venv && .venv/bin/pip install -r requirements.txt; }
DATABASE_URL="${MIGRATE_DATABASE_URL:-${DATABASE_URL:-}}" .venv/bin/python manage.py migrate --noinput >/dev/null
.venv/bin/python manage.py import_question_dataset --if-older-than 30 \
  || echo "Couldn't download the company-tagged questions (offline?). Curated questions still work."

PREPTRACK_DEBUG=1 .venv/bin/python manage.py runserver 127.0.0.1:8000 &
API_PID=$!
trap 'kill $API_PID 2>/dev/null || true' EXIT INT TERM

cd "$ROOT/frontend"
[ -d node_modules ] || npm install --no-audit --no-fund
echo "Open http://127.0.0.1:5173"
npm run dev

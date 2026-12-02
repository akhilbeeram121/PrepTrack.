#!/usr/bin/env bash
# PrepTrack: one-command local start (free, offline-friendly, loopback only).
#   ./start.sh            build if needed, then serve http://127.0.0.1:8000
#   PORT=8080 ./start.sh  use a different port
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Sign-in (Supabase) and database settings, if this computer has a private .env.
if [ -f "$ROOT/.env" ]; then set -a; . "$ROOT/.env"; set +a; fi
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"
PORT="${PORT:-8000}"
HOST="127.0.0.1"   # never exposed to your network

say() { printf "\033[1;33m▸\033[0m %s\n" "$*"; }

command -v python3 >/dev/null || { echo "Python 3.10+ is required (https://www.python.org/downloads/)."; exit 1; }
command -v npm >/dev/null || { echo "Node.js 20+ is required (https://nodejs.org/)."; exit 1; }

# 1. Python environment
if [ ! -x "$BACKEND/.venv/bin/python" ]; then
  say "Creating Python virtual environment"
  python3 -m venv "$BACKEND/.venv"
fi
REQ_HASH="$(shasum "$BACKEND/requirements.txt" | cut -d' ' -f1)"
if [ "$(cat "$BACKEND/.venv/.req-hash" 2>/dev/null || true)" != "$REQ_HASH" ]; then
  say "Installing Python packages"
  "$BACKEND/.venv/bin/python" -m pip install --quiet --upgrade pip
  "$BACKEND/.venv/bin/pip" install --quiet -r "$BACKEND/requirements.txt"
  echo "$REQ_HASH" > "$BACKEND/.venv/.req-hash"
fi

# 2. Frontend build (only when sources changed)
if [ ! -d "$FRONTEND/node_modules" ]; then
  say "Installing frontend packages"
  (cd "$FRONTEND" && npm install --no-audit --no-fund)
fi
if [ ! -f "$FRONTEND/dist/index.html" ] || [ -n "$(find "$FRONTEND/src" "$FRONTEND/index.html" -newer "$FRONTEND/dist/index.html" -print -quit)" ]; then
  say "Building the web app"
  (cd "$FRONTEND" && npm run build --silent)
fi

# 3. Database + static files
cd "$BACKEND"
say "Preparing the database"
DATABASE_URL="${MIGRATE_DATABASE_URL:-${DATABASE_URL:-}}" .venv/bin/python manage.py migrate --noinput >/dev/null
.venv/bin/python manage.py collectstatic --noinput --clear >/dev/null
# FAANG company-tagged questions: first run downloads them (about a minute), then monthly.
.venv/bin/python manage.py import_question_dataset --if-older-than 30 \
  || say "Couldn't download the company-tagged questions (offline?). Curated questions still work; it retries next start."

# 4. Serve on loopback only
URL="http://$HOST:$PORT"
say "PrepTrack is running at $URL  (press Ctrl+C to stop)"
( sleep 1.5; command -v open >/dev/null && open "$URL" ) >/dev/null 2>&1 &
exec .venv/bin/waitress-serve --listen="$HOST:$PORT" --threads=4 --ident=PrepTrack preptrack.wsgi:application

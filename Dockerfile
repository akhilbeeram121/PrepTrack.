# PrepTrack: one image that builds the React app and serves it with Django (Waitress).
# Used by the hosting platform (Koyeb). Local development keeps using start.sh / dev.sh.

# --- 1. Build the web app ---------------------------------------------------------------
FROM node:22-alpine AS web
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# --- 2. Python runtime ------------------------------------------------------------------
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

# Run as a non-root user.
RUN useradd --create-home --uid 10001 preptrack

COPY backend/requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt

COPY backend/ backend/
COPY --from=web /app/frontend/dist frontend/dist
COPY deploy/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh \
 && cd backend && DJANGO_SECRET_KEY=build-only-not-used-at-runtime python manage.py collectstatic --noinput --clear \
 && chown -R preptrack:preptrack /app

USER preptrack
WORKDIR /app/backend
EXPOSE 8000
# The platform checks /api/health/; the entrypoint migrates, then serves.
ENTRYPOINT ["/entrypoint.sh"]

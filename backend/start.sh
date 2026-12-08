#!/bin/sh
# Container start: bring the database schema up to date, seed roles/admin (safe to repeat), run the API.
set -e
alembic upgrade head
if [ -n "$TEXEYE_SEED_ADMIN_PASSWORD" ]; then
  if [ -n "$TEXEYE_SEED_DEMO_PASSWORD" ]; then python -m seed.seed --demo-accounts; else python -m seed.seed; fi
fi
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --forwarded-allow-ips="*"

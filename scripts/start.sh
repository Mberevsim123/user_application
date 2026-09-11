#!/usr/bin/env bash
set -euo pipefail

export FLASK_APP="${FLASK_APP:-wsgi:app}"
export GUNICORN_BIND="${GUNICORN_BIND:-0.0.0.0:${PORT:-5000}}"

echo "Running database migrations..."
flask db -d app/migrations upgrade
echo "Database migrations completed."

echo "Starting Gunicorn on ${GUNICORN_BIND}..."
exec gunicorn -c app/gunicorn.conf.py wsgi:app

#!/usr/bin/env bash
set -euo pipefail

export FLASK_APP="${FLASK_APP:-wsgi:app}"
export GUNICORN_BIND="${GUNICORN_BIND:-0.0.0.0:${PORT:-5000}}"

flask db -d app/migrations upgrade

exec gunicorn -c app/gunicorn.conf.py wsgi:app

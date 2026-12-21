#!/bin/bash
set -e

export PATH="/app/.venv/bin:$PATH"

python manage.py migrate --noinput

exec gunicorn coolreader.wsgi \
    --bind 0.0.0.0:8080 \
    --workers 2 \
    --threads 4 \
    --timeout 120 \
    --access-logfile -

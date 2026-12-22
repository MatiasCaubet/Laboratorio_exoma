#!/usr/bin/env bash
set -e
cd /opt/render/project/src/sistema/app
poetry run python manage.py migrate --noinput
poetry run python manage.py collectstatic --noinput
exec gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 60
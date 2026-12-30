#!/bin/sh
# Runs each time the live site starts.
set -e
python manage.py migrate --noinput
python manage.py check_ai_quality --reader rules > /dev/null

# Makes the admin login the first time. Later it already exists, so the error is ignored.
if [ -n "$DJANGO_SUPERUSER_EMAIL" ]; then
  python manage.py createsuperuser --noinput 2> /dev/null || true
fi

# One process with several threads fits in a free server's memory.
exec gunicorn config.wsgi --bind "0.0.0.0:${PORT:-8000}" --workers 1 --threads 8 --timeout 120

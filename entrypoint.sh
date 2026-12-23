#!/bin/sh
set -e

if [ "$1" = "granian" ] && [ -n "${POSTGRES_DB:-}" ]; then
    python manage.py migrate --noinput
fi

exec "$@"

#!/bin/sh
set -eu

# Only the default server command (gunicorn) gets the production start-up
# sequence: wait for the database, migrate, collectstatic, then start with the
# worker knobs. Any other command (for example `python manage.py shell`) is
# executed unchanged so one-off runs through this entrypoint work.
if [ "${1:-}" != "gunicorn" ]; then
  exec "$@"
fi

if [ "${DB_HOST:-}" ] && [ "${DB_PORT:-}" ]; then
  echo "Waiting for PostgreSQL at ${DB_HOST}:${DB_PORT}"
  python - <<'PY'
import os
import time

import psycopg2

host = os.environ.get("DB_HOST")
port = os.environ.get("DB_PORT")
name = os.environ.get("DB_NAME")
user = os.environ.get("DB_USER")
password = os.environ.get("DB_PASSWORD")

deadline = time.time() + int(os.environ.get("DB_WAIT_TIMEOUT", "60"))

while True:
    try:
        connection = psycopg2.connect(
            host=host,
            port=port,
            dbname=name,
            user=user,
            password=password,
        )
        connection.close()
        break
    except psycopg2.OperationalError:
        if time.time() >= deadline:
            raise
        time.sleep(2)
PY
fi

# Migrations run on start by default for backward compatibility. Operators who
# run `python manage.py migrate` as an explicit release step can set
# DJANGO_MIGRATE_ON_START=false (also accepts 0, no, off).
case "$(printf '%s' "${DJANGO_MIGRATE_ON_START:-true}" | tr '[:upper:]' '[:lower:]')" in
  false|0|no|off)
    echo "Skipping migrations (DJANGO_MIGRATE_ON_START=${DJANGO_MIGRATE_ON_START})"
    ;;
  *)
    python manage.py migrate --noinput
    ;;
esac

python manage.py collectstatic --noinput

exec "$@" \
  --workers "${GUNICORN_WORKERS:-3}" \
  --timeout "${GUNICORN_TIMEOUT:-120}" \
  --max-requests "${GUNICORN_MAX_REQUESTS:-1000}" \
  --max-requests-jitter "${GUNICORN_MAX_REQUESTS_JITTER:-100}"

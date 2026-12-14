#!/usr/bin/env bash
# Local runner for the formal-document screenshot chain, from nothing to PNG files and a manifest:
#   1. drops and recreates a throw-away PostgreSQL database named ims_capture_<suffix>;
#   2. migrates and seeds it with SYNTHETIC data (manage.py seed_document_capture);
#   3. starts the Django development server on 127.0.0.1:<port> and remembers its PID;
#   4. runs tools/dokumen-formal/tangkap-layar.mjs (Playwright) against it;
#   5. stops the server it started (by saved PID only) when the script exits.
#
# Usage (from the repository root or any worktree):
#   DB_PASSWORD=... DOCUMENT_CAPTURE_PASSWORD=... bash tools/dokumen-formal/jalankan-lokal.sh
#
# Everything is configured through environment variables; nothing machine specific is committed.
#   Required:
#     DB_PASSWORD                 PostgreSQL password for DB_USER (never printed).
#     DOCUMENT_CAPTURE_PASSWORD   Password given to every synthetic account (never printed or stored).
#   Optional:
#     CAPTURE_SUFFIX   database suffix, [a-z0-9_]+ (default "dok1"); database = ims_capture_<suffix>
#     DB_HOST          must be a loopback address (default 127.0.0.1)
#     DB_PORT          default 5432
#     DB_USER          default postgres
#     PYTHON           Python interpreter with backend/requirements.txt installed (default python3)
#     PSQL             psql binary (default psql)
#     NODE             runtime for the capture script (default node)
#     PORT             development server port (default 18080), bound to 127.0.0.1 only
#     CHROME_BIN       Chrome/Chromium executable for Playwright (default: Playwright's own build)
#     SCREENS_FILE     screen list (default docs/dokumen-formal/screens.json, else the bundled example)
#     OUT_DIR          screenshot folder (default docs/dokumen-formal/screenshots)
#     SKIP_CAPTURE=1   seed and serve only; keep the server up until interrupted (Ctrl-C)
#
# Guards: refuses non-loopback database hosts and any suffix that would not yield an ims_capture* name.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO"

CAPTURE_SUFFIX="${CAPTURE_SUFFIX:-dok1}"
DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-5432}"
DB_USER="${DB_USER:-postgres}"
PYTHON="${PYTHON:-python3}"
PSQL="${PSQL:-psql}"
NODE="${NODE:-node}"
PORT="${PORT:-18080}"
DB_NAME="ims_capture_${CAPTURE_SUFFIX}"

die() { echo "error: $*" >&2; exit 2; }

[[ "$CAPTURE_SUFFIX" =~ ^[a-z0-9_]+$ ]] || die "CAPTURE_SUFFIX must match [a-z0-9_]+"
[[ "$PORT" =~ ^[0-9]+$ ]] || die "PORT must be a number"
case "$DB_HOST" in
  127.0.0.1|localhost|::1) ;;
  *) die "DB_HOST must be a loopback address (got '$DB_HOST'); capture data must never touch a shared database" ;;
esac
: "${DB_PASSWORD:?DB_PASSWORD is required}"
: "${DOCUMENT_CAPTURE_PASSWORD:?DOCUMENT_CAPTURE_PASSWORD is required}"
for command_name in "$PYTHON" "$PSQL" "$NODE" curl; do
  command -v "$command_name" >/dev/null 2>&1 || die "command not found: $command_name"
done
if (exec 3<>"/dev/tcp/127.0.0.1/$PORT") 2>/dev/null; then
  die "port $PORT on 127.0.0.1 is already in use; set PORT to another value"
fi

SERVER_PID=""
SERVER_LOG="$(mktemp -t ims-capture-server.XXXXXX.log)"
cleanup() {
  if [[ -n "$SERVER_PID" ]]; then
    kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true
    echo "development server (pid $SERVER_PID) stopped"
  fi
  rm -f "$SERVER_LOG"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

# Settings for Django: loopback database, DEBUG on, capture switches on, local rate limits relaxed by the seeder.
export DJANGO_SECRET_KEY="local-capture-only-not-a-secret-${CAPTURE_SUFFIX}"
export DB_NAME DB_USER DB_HOST DB_PORT DB_PASSWORD
export DJANGO_DEBUG=True REDIS_URL= DOCUMENT_CAPTURE=1 DOCUMENT_CAPTURE_PASSWORD
export FEATURE_ALLOCATION_UI_ENABLED=True
export ALLOWED_HOSTS="localhost,127.0.0.1"

psql_admin() {
  PGPASSWORD="$DB_PASSWORD" "$PSQL" -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -v ON_ERROR_STOP=1 -q "$@"
}

echo "== database $DB_NAME on $DB_HOST:$DB_PORT (drop and create)"
psql_admin -d postgres -c "DROP DATABASE IF EXISTS \"$DB_NAME\"" -c "CREATE DATABASE \"$DB_NAME\""

cd "$REPO/backend"
echo "== migrate"
"$PYTHON" manage.py migrate --noinput -v 0
echo "== seed synthetic data"
"$PYTHON" manage.py seed_document_capture

echo "== start development server on 127.0.0.1:$PORT"
"$PYTHON" manage.py runserver "127.0.0.1:$PORT" --noreload >"$SERVER_LOG" 2>&1 &
SERVER_PID=$!
for _ in $(seq 1 60); do
  if curl -fs -o /dev/null "http://127.0.0.1:$PORT/login/"; then ready=1; break; fi
  kill -0 "$SERVER_PID" 2>/dev/null || { cat "$SERVER_LOG" >&2; die "development server exited early"; }
  sleep 1
done
[[ "${ready:-0}" = 1 ]] || { cat "$SERVER_LOG" >&2; die "development server did not become ready"; }
echo "server ready (pid $SERVER_PID)"

cd "$REPO"
if [[ "${SKIP_CAPTURE:-0}" = 1 ]]; then
  echo "SKIP_CAPTURE=1: serving at http://127.0.0.1:$PORT/ until interrupted"
  wait "$SERVER_PID"
  exit 0
fi

echo "== capture screenshots"
BASE_URL="http://127.0.0.1:$PORT" "$NODE" tools/dokumen-formal/tangkap-layar.mjs

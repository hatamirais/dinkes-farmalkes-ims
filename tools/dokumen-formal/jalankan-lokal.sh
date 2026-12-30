#!/usr/bin/env bash
# Local runner for the formal-document screenshot chain, from nothing to PNG files and a manifest:
#   1. drops and recreates a throw-away PostgreSQL database named ims_capture_<suffix>;
#   2. migrates and seeds it with SYNTHETIC data (manage.py seed_document_capture);
#   3. starts the Django development server on 127.0.0.1:<port> and remembers its PID;
#   4. resolves docs/dokumen-formal/screens.json against that database (manage.py build_capture_screens),
#      which writes tools/dokumen-formal/out/screens.<group>.json and the CSV upload fixtures;
#   5. runs tools/dokumen-formal/tangkap-layar.mjs (Playwright) once per group, then merges the group manifests
#      with tools/dokumen-formal/gabung-manifest.mjs;
#   6. stops the server it started (by saved PID only) when the script exits.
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
#     CAPTURE_GROUPS   space separated groups to capture, in order (default "inti gudang puskesmas")
#     ONLY             comma separated screen ids (UI-001,UI-002) to re-capture; needs exactly one group
#     PARTIAL=1        keep the screens that captured cleanly even when others fail (exit code stays 1)
#     REUSE_DB=1       skip drop, migrate and seed; reuse the already seeded database (faster iteration)
#     SCREENS_FILE     capture one explicit screen list instead of the groups (the bundled example works)
#     OUT_DIR          screenshot folder (default docs/dokumen-formal/screenshots)
#     PRIVATE_MEDIA_ROOT  folder for the synthetic receiving attachment (default tools/dokumen-formal/out/private-media-<suffix>)
#     SKIP_CAPTURE=1   seed and serve only; keep the server up until interrupted (Ctrl-C)
#
# Parallel runs: use a different CAPTURE_SUFFIX and PORT per run. Groups write different files
# (manifest.<group>.json and the PNG files of their own screens), so runs from different worktrees do not collide.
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
export PRIVATE_MEDIA_ROOT="${PRIVATE_MEDIA_ROOT:-$REPO/tools/dokumen-formal/out/private-media-${CAPTURE_SUFFIX}}"
CAPTURE_GROUPS="${CAPTURE_GROUPS:-inti gudang puskesmas}"
ONLY="${ONLY:-}"
if [[ -n "$ONLY" && -z "${SCREENS_FILE:-}" && "$(wc -w <<<"$CAPTURE_GROUPS")" -ne 1 ]]; then
  die "ONLY needs exactly one group in CAPTURE_GROUPS (got '$CAPTURE_GROUPS')"
fi

psql_admin() {
  PGPASSWORD="$DB_PASSWORD" "$PSQL" -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -v ON_ERROR_STOP=1 -q "$@"
}

cd "$REPO/backend"
mkdir -p "$PRIVATE_MEDIA_ROOT"
if [[ "${REUSE_DB:-0}" = 1 ]]; then
  echo "== REUSE_DB=1: keeping database $DB_NAME as it is"
else
  echo "== database $DB_NAME on $DB_HOST:$DB_PORT (drop and create)"
  psql_admin -d postgres -c "DROP DATABASE IF EXISTS \"$DB_NAME\"" -c "CREATE DATABASE \"$DB_NAME\""
  echo "== migrate"
  "$PYTHON" manage.py migrate --noinput -v 0
  echo "== seed synthetic data"
  "$PYTHON" manage.py seed_document_capture
fi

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

export BASE_URL="http://127.0.0.1:$PORT"
capture_args=()
[[ "${PARTIAL:-0}" = 1 ]] && capture_args+=(--partial)
[[ -n "$ONLY" ]] && capture_args+=(--only "$ONLY")
status=0

if [[ -n "${SCREENS_FILE:-}" ]]; then
  echo "== capture screenshots from $SCREENS_FILE"
  "$NODE" tools/dokumen-formal/tangkap-layar.mjs "${capture_args[@]}" || status=$?
else
  echo "== resolve screens against $DB_NAME"
  (cd "$REPO/backend" && "$PYTHON" manage.py build_capture_screens)
  for group in $CAPTURE_GROUPS; do
    echo "== capture group $group"
    OUTPUT_GROUP="$group" "$NODE" tools/dokumen-formal/tangkap-layar.mjs "${capture_args[@]}" || status=$?
  done
  if [[ -z "$ONLY" ]] || compgen -G "${OUT_DIR:-$REPO/docs/dokumen-formal/screenshots}/manifest.*.json" >/dev/null; then
    echo "== merge group manifests"
    "$NODE" tools/dokumen-formal/gabung-manifest.mjs || status=$?
  fi
fi
exit "$status"

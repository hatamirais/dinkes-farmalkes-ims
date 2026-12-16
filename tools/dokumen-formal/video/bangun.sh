#!/usr/bin/env bash
# Builds the IMS guide video series. Thin wrapper around bangun.mjs: sets defaults and checks Bun.
#   AWVD_DIR=/path/to/awvd tools/dokumen-formal/video/bangun.sh [options]   (see bangun.mjs --help)
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../../.." && pwd)"
export AWVD_DIR="${AWVD_DIR:-$ROOT/../awvd}"
export AWVD_SHERPA_BIN="${AWVD_SHERPA_BIN:-$HOME/awvd-tts/sherpa-onnx/bin/sherpa-onnx-offline-tts}"
export AWVD_MODEL_SUPERTONIC3="${AWVD_MODEL_SUPERTONIC3:-$HOME/awvd-tts/models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11}"
command -v bun >/dev/null 2>&1 || { echo "bangun.sh: bun is not installed" >&2; exit 1; }
exec bun "$HERE/bangun.mjs" "$@"

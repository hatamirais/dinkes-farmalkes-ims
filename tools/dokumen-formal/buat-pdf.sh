#!/usr/bin/env bash
# Builds the DRAFT user guide PDF and the SOP PDF into docs/dokumen-formal/keluaran/ and writes SHA256SUMS.
# Requirements: python3 (stdlib only), Google Chrome (headless, local files only), pdfinfo/pdftotext (poppler-utils).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
OUT="$ROOT/docs/dokumen-formal/keluaran"
PDFDIR="$ROOT/tools/dokumen-formal/pdf"

command -v python3 >/dev/null || { echo "ERROR: python3 not found" >&2; exit 1; }
command -v pdftotext >/dev/null || { echo "ERROR: pdftotext (poppler-utils) not found" >&2; exit 1; }

mkdir -p "$OUT"
rm -f "$OUT"/*.pdf "$OUT"/SHA256SUMS

python3 "$PDFDIR/panduan.py"
python3 "$PDFDIR/sop.py"

(cd "$OUT" && sha256sum -- *.pdf > SHA256SUMS)
echo "Done. Output in $OUT:"
ls -l "$OUT"

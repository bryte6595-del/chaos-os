#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ISO="${1:-$ROOT/output/chaos-os-1.0-amd64.iso}"

[ -f "$ISO" ] || { echo "ISO not found: $ISO" >&2; exit 1; }

MAX=$((3 * 1024 * 1024 * 1024))
SIZE=$(stat -c%s "$ISO")
echo "ISO_SIZE=$SIZE"
[ "$SIZE" -lt "$MAX" ] || { echo "ISO exceeds 3 GiB" >&2; exit 1; }

if command -v xorriso >/dev/null 2>&1; then
  xorriso -indev "$ISO" -pvd_info >/dev/null
  REPORT="$(xorriso -indev "$ISO" -report_el_torito as_mkisofs 2>&1)"
  printf '%s\n' "$REPORT"
  grep -Eq '(^|[[:space:]])-b[[:space:]]' <<<"$REPORT" || { echo "BIOS boot entry missing" >&2; exit 1; }
  grep -Eq '(^|[[:space:]])-e[[:space:]]' <<<"$REPORT" || { echo "UEFI boot entry missing" >&2; exit 1; }
fi

if command -v isoinfo >/dev/null 2>&1; then
  isoinfo -d -i "$ISO" | grep -E "El Torito|UEFI|EFI"
fi

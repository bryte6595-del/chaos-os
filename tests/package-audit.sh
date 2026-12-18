#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LIST="$ROOT/config/package-lists/chaos.list.chroot"

docker run --rm -v "$LIST:/packages.list:ro" debian:12 bash -c '
set -e
sed -i "s/ main/ main contrib non-free non-free-firmware/g" /etc/apt/sources.list.d/debian.sources
apt-get update -qq
fail=0
while IFS= read -r pkg; do
  pkg=$(echo "$pkg" | xargs)
  [ -z "$pkg" ] && continue
  case "$pkg" in \#*) continue ;; esac
  if apt-cache show "$pkg" >/dev/null 2>&1; then
    echo "OK $pkg"
  else
    echo "MISSING $pkg"
    fail=1
  fi
done </packages.list
exit "$fail"
'

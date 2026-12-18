#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE="chaos-os-builder"
CONTAINER="chaos-os-live-build"

mkdir -p "$ROOT/output"

docker info >/dev/null
docker build -t "$IMAGE" "$ROOT/build"

docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
docker run --rm --privileged \
  --name "$CONTAINER" \
  --dns 1.1.1.1 \
  --dns 8.8.8.8 \
  --add-host deb.debian.org:146.75.38.132 \
  --add-host security.debian.org:151.101.66.132 \
  -e DEBIAN_FRONTEND=noninteractive \
  -v "$ROOT:/build" \
  -v "$ROOT/output:/build/output" \
  "$IMAGE" bash -lc '
set -e
cd /build
rm -rf chroot cache binary.iso binary-hybrid.iso live-build-output
./config/auto/config
lb clean
lb config
lb build

mkdir -p /build/output
ISO=$(find /build -maxdepth 1 -type f -name "*.iso" -print -quit)
if [ -z "$ISO" ]; then
  echo "live-build did not produce an ISO" >&2
  exit 1
fi

cp -f "$ISO" /build/output/chaos-os-1.0-amd64.iso
cd /build/output
sha256sum chaos-os-1.0-amd64.iso > SHA256SUMS
'

echo "Built $(find "$ROOT/output" -name '*.iso' -printf '%p')"

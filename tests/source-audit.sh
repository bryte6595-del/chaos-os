#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
fail=0

while IFS= read -r -d '' script; do
  if ! bash -n "$script"; then
    echo "Shell syntax failure: $script"
    fail=1
  else
    echo "Shell syntax OK: $script"
  fi
done < <(find "$ROOT" -type f \( -name '*.sh' -o -name '*.hook.chroot' -o -path '*/auto/*' \) -print0)

python3 - <<'PY'
import ast
from pathlib import Path
root = Path("/root/chaos-os")
files = list(root.rglob("*.py"))
chaos_app = root / "config/includes.chroot/usr/bin/chaos-app"
if chaos_app.exists():
    files.append(chaos_app)
for path in files:
    if path.stat().st_mode & 0o111:
        try:
            text = path.read_text()
            ast.parse(text)
            print(f"Python syntax OK: {path}")
        except SyntaxError as exc:
            print(f"Python syntax failure: {path}: {exc}")
            raise
PY

exit "$fail"

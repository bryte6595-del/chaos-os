#!/usr/bin/env python3
"""Inspect the built live filesystem, not just the source configuration."""
import subprocess
import sys
import tempfile
from pathlib import Path

iso = Path(sys.argv[1]).resolve()
if not iso.is_file():
    raise SystemExit(f"ISO not found: {iso}")

with tempfile.TemporaryDirectory(prefix="chaos-image-audit-") as tmp:
    squash = Path(tmp) / "filesystem.squashfs"
    subprocess.run(
        ["xorriso", "-osirrox", "on", "-indev", str(iso),
         "-extract", "/live/filesystem.squashfs", str(squash)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    if not squash.is_file() or squash.stat().st_size == 0:
        raise SystemExit("FAIL: live filesystem.squashfs missing from ISO")

    listing = subprocess.run(
        ["unsquashfs", "-ll", str(squash)],
        check=True, capture_output=True, text=True,
    ).stdout

    required = [
        "usr/bin/calamares",
        "usr/bin/firefox-esr",
        "usr/bin/chromium",
        "usr/bin/geany",
        "etc/calamares/settings.conf",
        "etc/calamares/modules/partition.conf",
        "etc/calamares/modules/bootloader.conf",
        "etc/calamares/modules/unpackfs.conf",
    ]
    missing = [path for path in required if path not in listing]
    if missing:
        raise SystemExit("FAIL: live image is missing: " + ", ".join(missing))

    def image_file(path):
        return subprocess.run(
            ["unsquashfs", "-cat", str(squash), path],
            check=True, capture_output=True, text=True,
        ).stdout

    settings = image_file("etc/calamares/settings.conf")
    for module in ("partition", "mount", "unpackfs", "users", "bootloader", "umount"):
        if f"- {module}" not in settings and f"      - {module}" not in settings:
            raise SystemExit(f"FAIL: Calamares sequence is missing {module}")

    unpackfs = image_file("etc/calamares/modules/unpackfs.conf")
    if "/run/live/medium/live/filesystem.squashfs" not in unpackfs:
        raise SystemExit("FAIL: Calamares unpackfs source does not point to live media")

    print(f"PASS: inspected {squash.stat().st_size} byte live filesystem")
    print("PASS: Calamares, installer configs, browser and code editor are inside the image")

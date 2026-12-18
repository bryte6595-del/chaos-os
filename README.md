# CHAOS OS

CHAOS OS (Computing Without Limits) is a Debian 12-based, lightweight
x86-64 Linux distribution designed for older computers.

## Project layout

- `config/` - Debian Live/live-build configuration
- `branding/` - source branding and artwork
- `build/` - host and container build helpers
- `tests/` - ISO, package, source and boot validation
- `docs/` - architecture, hardware, build and release documentation

## Quick start

Requires Docker and at least 20 GB free disk space.

```bash
sudo ./build/build.sh
```

The resulting ISO is written to `output/`.

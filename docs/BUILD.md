# Building CHAOS OS

## Requirements

- Linux host
- Docker with the Docker daemon running
- At least 20 GB free disk space
- Network access for Debian packages

## Build

```bash
./build/build.sh
```

The ISO and SHA256SUMS are created in `output/`.

## Tests

```bash
./tests/source-audit.sh
./tests/package-audit.sh
./tests/iso-audit.sh
```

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

For a staged build with separate logs for bootstrap, desktop installation and
ISO assembly, run the **Build CHAOS OS ISO** workflow from the GitHub Actions
tab. On success, download the `chaos-os-amd64-iso` workflow artifact. The
workflow checks the ISO size and BIOS/UEFI boot entries before upload.

## Tests

```bash
./tests/source-audit.sh
./tests/package-audit.sh
./tests/iso-audit.sh
```

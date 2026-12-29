#!/usr/bin/env python3
"""Static preflight for the Calamares installer shipped in the live image."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CAL = ROOT / "config/includes.chroot/etc/calamares"
SETTINGS = CAL / "settings.conf"
PACKAGES = ROOT / "config/package-lists/chaos.list.chroot"

errors = []

def require(condition, message):
    if not condition:
        errors.append(message)

settings = SETTINGS.read_text(encoding="utf-8")
packages = {
    line.strip()
    for line in PACKAGES.read_text(encoding="utf-8").splitlines()
    if line.strip() and not line.lstrip().startswith("#")
}

require("branding: chaos" in settings, "Calamares branding must be set to 'chaos'")
require("prompt-install: true" in settings, "Calamares must ask before starting installation")
require("dont-chroot: false" in settings, "Calamares must install into the target system")

custom_modules = {
    "bootloader", "displaymanager", "fstab", "mount",
    "packages", "partition", "services-systemd", "unpackfs", "users",
}
module_dir = CAL / "modules"
for module in sorted(custom_modules):
    require(
        (module_dir / f"{module}.conf").is_file(),
        f"Missing Calamares module configuration: modules/{module}.conf",
    )

unpackfs = module_dir / "unpackfs.conf"
if unpackfs.is_file():
    unpack_text = unpackfs.read_text(encoding="utf-8")
    require(
        "/run/live/medium/live/filesystem.squashfs" in unpack_text,
        "unpackfs must use the live-build filesystem.squashfs source",
    )

partition_config = module_dir / "partition.conf"
if partition_config.is_file():
    partition_text = partition_config.read_text(encoding="utf-8")
    require("initialPartitioningChoice: none" in partition_text,
            "Disk erase must never be preselected by default")
    require("createHybridBootloaderLayout: true" in partition_text,
            "GPT erase layout must include BIOS boot and EFI system partitions")
    require('defaultFileSystemType: "ext4"' in partition_text,
            "Default installation filesystem must be ext4")
    require('mountPoint: "/boot/efi"' in partition_text,
            "UEFI EFI system partition must mount at /boot/efi")
    require('mountPoint: "/"' in partition_text,
            "Partition layout must define a root filesystem")

bootloader_config = module_dir / "bootloader.conf"
if bootloader_config.is_file():
    bootloader_text = bootloader_config.read_text(encoding="utf-8")
    require('efiBootLoader: "grub"' in bootloader_text,
            "EFI bootloader must be GRUB")
    require('efiBootloaderId: "debian"' in bootloader_text,
            "Debian GRUB EFI package requires the debian bootloader ID")
    require("installHybridGRUB: true" in bootloader_text,
            "GRUB must be installed for both BIOS and UEFI firmware")
    require("efiBootLoaderVar:" not in bootloader_text,
            "efiBootLoaderVar must not override the configured GRUB bootloader")

branding_desc = CAL / "branding/chaos/branding.desc"
require(branding_desc.is_file(), "Missing CHAOS Calamares branding descriptor")

required_packages = {
    "calamares", "calamares-settings-debian",
    "grub-pc-bin", "grub-efi-amd64-bin",
    "parted", "dosfstools", "e2fsprogs",
}
for package in sorted(required_packages):
    require(package in packages, f"Installer dependency missing from package list: {package}")

required_sequence = (
    "partition", "mount", "unpackfs", "initcpiocfg",
    "initcpio", "users", "displaymanager", "initramfs",
    "bootloader", "umount",
)
exec_match = re.search(
    r"(?ms)^  - exec:\s*\n(.*?)(?=^  - show:|\Z)", settings
)
require(exec_match is not None, "Calamares execution phase is missing")
exec_sequence = exec_match.group(1) if exec_match else ""
positions = []
for module in required_sequence:
    match = re.search(
        rf"^\s+- {re.escape(module)}\s*$", exec_sequence, re.MULTILINE
    )
    require(match is not None, f"Calamares execution sequence is missing module: {module}")
    if match:
        positions.append(match.start())

if len(positions) == len(required_sequence):
    require(
        positions == sorted(positions),
        "Calamares core install modules are not in the required execution order",
    )

if errors:
    print("CHAOS OS installer configuration audit FAILED:", file=sys.stderr)
    for error in errors:
        print(f" - {error}", file=sys.stderr)
    raise SystemExit(1)

print("CHAOS OS installer configuration audit passed.")
print(
    f"Validated {len(custom_modules)} custom module configs, "
    f"{len(required_packages)} installer packages, and "
    f"{len(required_sequence)} ordered installation stages."
)

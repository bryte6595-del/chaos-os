# CHAOS OS Test Report

## Initial state

### Executed 2026-12-18

- **Source audit:** passed. Shell syntax and `chaos-app` Python syntax checked.
- **Package audit:** passed. All 98 package-list entries resolve in Debian 12
  repositories with non-free and non-free-firmware enabled.
- **Live-build configuration:** executed. Debian 12 live-build accepted the
  configuration after removing unsupported and redundant installer flags.
- **Live desktop chroot:** package installation and the CHAOS hook completed
  successfully in a build run.

### Not completed

- ISO assembly was not completed. Repeated container and chroot repository
  resolution failures interrupted live-build at binary preparation.
- Calamares-only installer configuration was corrected to disable the separate
  Debian Installer branch.
- Explicit Docker DNS and fixed Debian repository host mappings were added to
  the build script, but the live-build chroot did not preserve reliable
  network resolution through repeated binary stages.
- Legacy BIOS boot, UEFI boot, live desktop, Calamares installation,
  HDD/SSD installation and physical hardware testing require a completed ISO
  and physical or virtual hardware.

No test result is reported as passed without a corresponding executed command.

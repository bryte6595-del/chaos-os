# Known Issues

- Physical hardware testing is not available in the automated build environment.
- Secure Boot compatibility has not been certified.
- Proprietary GPU and Wi-Fi support is not guaranteed.
- The optional Assistant is a local utility shell and does not provide AI inference.
- Docker package and ISO builds require privileged container access.
- Final ISO generation was interrupted by Debian repository resolution failures
  in live-build chroots. Explicit Docker DNS and fixed host mappings did not
  eliminate the failure. The source tree remains buildable and package-name
  validation passed.

# Known Issues

- Physical hardware testing is not available in the automated build environment.
- Secure Boot compatibility has not been certified.
- Proprietary GPU and Wi-Fi support is not guaranteed.
- The optional Assistant is a local utility shell and does not provide AI inference.
- Docker package and ISO builds require privileged container access.
- Final ISO generation was interrupted by transient Debian repository DNS
  resolution failures in the build container. The source tree remains buildable
  and package-name validation passed.

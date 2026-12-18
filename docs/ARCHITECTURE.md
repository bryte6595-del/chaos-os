# CHAOS OS Architecture

- **Base:** Debian 12 (bookworm), amd64
- **Desktop:** XFCE 4.18
- **Display manager:** LightDM
- **Installer:** Calamares
- **Live system:** Debian live-build with SquashFS and overlayfs
- **Audio:** PipeWire with PulseAudio compatibility
- **Networking:** NetworkManager and BlueZ/Blueman
- **Firewall:** UFW, enabled with deny-incoming defaults
- **Updates:** APT and CHAOS Update
- **Visual mode:** XFCE/Adwaita with reduced effects; no compositor-heavy effects are required
- **Recovery:** Live ISO, Timeshift, SMART tools, GParted and disk utilities

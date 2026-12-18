FROM debian:12

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    live-build debootstrap rsync xorriso mtools dosfstools \
    squashfs-tools grub-pc-bin grub-pc grub-efi-amd64-bin \
    grub-efi-ia32-bin parted gdisk isomd5sum gettext-base ca-certificates \
 && apt-get clean && rm -rf /var/lib/apt/lists/*

WORKDIR /build

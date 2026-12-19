#!/usr/bin/env bash
set -e

BUILD_DIR="latitude-os-build"
ISO_NAME="latitude-os"

echo "=== [1/5] Installing ISO build dependencies ==="
sudo apt-get update
sudo apt-get install -y live-build debootstrap xorriso squashfs-tools

echo "=== [2/5] Initializing Latitude OS workspace ==="
mkdir -p "$BUILD_DIR"
cd "$BUILD_DIR"

lb config \
  --distribution bookworm \
  --archive-areas "main contrib non-free-firmware" \
  --architectures amd64 \
  --debian-installer live \
  --iso-application "Latitude OS" \
  --iso-volume "LATITUDE_OS" \
  --bootappend-live "boot=live components quiet splash hostname=latitude"

echo "=== [3/5] Selecting desktop and system packages ==="
mkdir -p config/package-lists
cat << 'EOF' > config/package-lists/latitude.list.chroot
xfce4
xfce4-goodies
lightdm
network-manager-gnome
firefox-esr
python3
python3-tk
curl
git
EOF

echo "=== [4/5] Injecting Latitude OS branding & Updater App ==="
mkdir -p config/includes.chroot/etc
mkdir -p config/includes.chroot/usr/local/bin
mkdir -p config/includes.chroot/usr/share/applications

# Set initial OS version file
cat << 'EOF' > config/includes.chroot/etc/latitude-release
VERSION=1.0.0
CODENAME=Horizon
EOF

# Copy the Updater app into the ISO filesystem
cp ../latitude-updater.py config/includes.chroot/usr/local/bin/latitude-updater
chmod +x config/includes.chroot/usr/local/bin/latitude-updater

# Create an Applications Menu & Desktop entry for Latitude Updater
cat << 'EOF' > config/includes.chroot/usr/share/applications/latitude-updater.desktop
[Desktop Entry]
Name=Latitude Updater
Comment=Check for and install Latitude OS updates
Exec=/usr/local/bin/latitude-updater
Icon=system-software-update
Terminal=false
Type=Application
Categories=System;Settings;
EOF

echo "=== [5/5] Compiling bootable ISO image ==="
sudo lb build

mv live-image-amd64.hybrid.iso "../${ISO_NAME}.iso"
echo "Done! Bootable ISO created at: ${ISO_NAME}.iso"

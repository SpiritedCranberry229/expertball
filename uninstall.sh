#!/bin/sh
# Remove Expertball. The configuration in ~/.config/expertball is kept.
set -eu
[ "$(id -u)" -eq 0 ] || { echo "Run: sudo ./uninstall.sh" >&2; exit 1; }
rm -rf /usr/local/lib/expertball
rm -f /usr/local/bin/expertball /usr/share/applications/expertball.desktop \
    /etc/xdg/autostart/expertball-daemon.desktop \
    /usr/share/icons/hicolor/scalable/apps/expertball.svg \
    /etc/udev/rules.d/70-expertball.rules /etc/modules-load.d/expertball.conf
if command -v udevadm >/dev/null; then udevadm control --reload || true; fi
echo "Removed. If the service is still running, log out or restart to stop it."

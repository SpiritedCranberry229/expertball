#!/bin/sh
# Rimuove Expertball. La configurazione in ~/.config/expertball resta.
set -eu
[ "$(id -u)" -eq 0 ] || { echo "Esegui: sudo ./uninstall.sh" >&2; exit 1; }
rm -rf /usr/local/lib/expertball
rm -f /usr/local/bin/expertball /usr/share/applications/expertball.desktop \
    /etc/xdg/autostart/expertball-daemon.desktop \
    /usr/share/icons/hicolor/scalable/apps/expertball.svg \
    /etc/udev/rules.d/70-expertball.rules /etc/modules-load.d/expertball.conf
if command -v udevadm >/dev/null; then udevadm control --reload || true; fi
echo "Rimosso. Il servizio in esecuzione termina alla chiusura della sessione."

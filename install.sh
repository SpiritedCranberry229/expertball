#!/bin/sh
# Install Expertball for all users. Usage: sudo ./install.sh
set -eu
[ "$(id -u)" -eq 0 ] || { echo "Run: sudo ./install.sh" >&2; exit 1; }
cd "$(dirname "$0")"

if ! /usr/bin/python3 -c 'import evdev, PyQt6.QtWidgets' 2>/dev/null; then
    echo "Installing dependencies…"
    if command -v apt-get >/dev/null; then
        apt-get update && apt-get install -y python3-evdev python3-pyqt6
    elif command -v dnf >/dev/null; then
        dnf install -y python3-evdev python3-pyqt6
    elif command -v pacman >/dev/null; then
        pacman -S --needed --noconfirm python-evdev python-pyqt6
    elif command -v zypper >/dev/null; then
        zypper install -y python3-evdev python3-PyQt6
    else
        echo "Install python-evdev and PyQt6, then try again." >&2; exit 1
    fi
fi

lib=/usr/local/lib/expertball
rm -rf "$lib/expertball"
install -d "$lib/expertball" /usr/local/bin /usr/share/applications \
    /usr/share/icons/hicolor/scalable/apps /etc/xdg/autostart \
    /etc/udev/rules.d /etc/modules-load.d
install -m 644 expertball/*.py "$lib/expertball/"
cat > /usr/local/bin/expertball <<'SH'
#!/bin/sh
PYTHONPATH=/usr/local/lib/expertball exec /usr/bin/python3 -m expertball "$@"
SH
chmod 755 /usr/local/bin/expertball
install -m 644 data/expertball.desktop /usr/share/applications/
install -m 644 data/expertball-daemon.desktop /etc/xdg/autostart/
install -m 644 data/expertball.svg /usr/share/icons/hicolor/scalable/apps/
install -m 644 data/70-expertball.rules /etc/udev/rules.d/
echo uinput > /etc/modules-load.d/expertball.conf

modprobe uinput 2>/dev/null || true
if command -v udevadm >/dev/null; then
    udevadm control --reload || true
    udevadm trigger --subsystem-match=input --subsystem-match=misc || true
fi

echo "Done. Log out and back in, then open Expertball from the menu."
command -v xclip >/dev/null || command -v wl-copy >/dev/null ||
    echo "To insert text snippets, also install xclip (X11) or wl-clipboard (Wayland)."
command -v xprop >/dev/null ||
    echo "For application profiles on X11, install xprop (package x11-utils, xprop or xorg-xprop)."

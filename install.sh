#!/bin/sh
# Installa Expertball per tutti gli utenti. Uso: sudo ./install.sh
set -eu
[ "$(id -u)" -eq 0 ] || { echo "Esegui: sudo ./install.sh" >&2; exit 1; }
cd "$(dirname "$0")"

if ! /usr/bin/python3 -c 'import evdev, PyQt6.QtWidgets' 2>/dev/null; then
    echo "Installo le dipendenze…"
    if command -v apt-get >/dev/null; then
        apt-get update && apt-get install -y python3-evdev python3-pyqt6
    elif command -v dnf >/dev/null; then
        dnf install -y python3-evdev python3-pyqt6
    elif command -v pacman >/dev/null; then
        pacman -S --needed --noconfirm python-evdev python-pyqt6
    elif command -v zypper >/dev/null; then
        zypper install -y python3-evdev python3-PyQt6
    else
        echo "Installa python-evdev e PyQt6, poi riprova." >&2; exit 1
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

echo "Fatto. Esci e rientra nella sessione, poi apri «Expertball» dal menu."
command -v xclip >/dev/null || command -v wl-copy >/dev/null ||
    echo "Per inserire testi installa anche xclip (X11) o wl-clipboard (Wayland)."
command -v xprop >/dev/null ||
    echo "Per i profili per applicazione su X11 installa xprop (pacchetto x11-utils, xprop o xorg-xprop)."

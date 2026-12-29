"""Follow the focused application. Each watcher blocks and calls back with
the application class; it runs in its own thread."""
import json
import os
import re
import socket
import subprocess


def _lines(argv):
    with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          text=True, errors="replace") as proc:
        yield from proc.stdout


def watch_x11(callback):
    for line in _lines(["xprop", "-spy", "-root", "_NET_ACTIVE_WINDOW"]):
        match = re.search(r"window id # (0x[0-9a-f]+)", line)
        if not match or int(match[1], 16) == 0:
            callback(None)
            continue
        result = subprocess.run(["xprop", "-id", match[1], "WM_CLASS"], text=True,
                                capture_output=True, errors="replace")
        names = re.findall(r'"([^"]*)"', result.stdout)
        callback(names[-1] if names else None)


def watch_sway(callback):
    for line in _lines(["swaymsg", "-m", "-r", "-t", "subscribe", '["window"]']):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("change") == "focus":
            node = event.get("container") or {}
            callback(node.get("app_id")
                     or (node.get("window_properties") or {}).get("class"))


def watch_hyprland(callback):
    signature = os.environ["HYPRLAND_INSTANCE_SIGNATURE"]
    for base in (os.path.join(os.environ.get("XDG_RUNTIME_DIR", ""), "hypr"), "/tmp/hypr"):
        path = os.path.join(base, signature, ".socket2.sock")
        if os.path.exists(path):
            break
    with socket.socket(socket.AF_UNIX) as sock:
        sock.connect(path)
        for line in sock.makefile(encoding="utf-8", errors="replace"):
            if line.startswith("activewindow>>"):
                callback(line[len("activewindow>>"):].split(",", 1)[0].strip() or None)


def pick_watcher(env=os.environ):
    """The watcher for this session, or None when the desktop offers no way."""
    if env.get("SWAYSOCK"):
        return watch_sway
    if env.get("HYPRLAND_INSTANCE_SIGNATURE"):
        return watch_hyprland
    if env.get("XDG_SESSION_TYPE") == "wayland" or env.get("WAYLAND_DISPLAY"):
        return None
    return watch_x11 if env.get("DISPLAY") else None

"""Background service: grabs the trackball and re-emits transformed events."""
import collections
import errno
import fcntl
import json
import os
import selectors
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time

import evdev
from evdev import ecodes as e

from . import config as cfg
from . import i18n, ipc, windows
from .engine import DETENT, Engine
from .i18n import _

VENDOR = 0x047D
PRODUCTS = {0x1020, 0x8018, 0x8019}     # wired, USB receiver, Bluetooth
VIRTUAL_NAME = "Expertball virtual trackball"
RESCAN_S = 2.0


def log(*args):
    print("expertball:", *args, file=sys.stderr, flush=True)


def is_expert_mouse(vendor, product, name):
    return vendor == VENDOR and (product in PRODUCTS or "expert" in name.lower())


def _sysfs(node, attribute):
    with open(f"/sys/class/input/{node}/device/{attribute}", encoding="utf-8",
              errors="replace") as fh:
        return fh.read().strip()


def is_trackball_node(node):
    """Identify an event node from sysfs, without opening the device.

    Opening a USB input device can block for 50 ms or more in the kernel, which
    would freeze the pointer, so other devices must never be opened."""
    try:
        if not is_expert_mouse(int(_sysfs(node, "id/vendor"), 16),
                               int(_sysfs(node, "id/product"), 16), _sysfs(node, "name")):
            return False
        # Skip the companion keyboard and media key nodes: only the pointer has REL_X.
        return bool(int(_sysfs(node, "capabilities/rel").split()[-1], 16) & 1 << e.REL_X)
    except (OSError, ValueError, IndexError):
        return False


class Output:
    """One virtual device for both pointer and keyboard, so that the order
    between a modifier and a click or a scroll is always preserved."""

    def __init__(self):
        keys = [c for c in e.KEY if 0 < c < 249]
        keys += [e.BTN_LEFT, e.BTN_RIGHT, e.BTN_MIDDLE, e.BTN_SIDE,
                 e.BTN_EXTRA, e.BTN_FORWARD, e.BTN_BACK, e.BTN_TASK]
        rel = [e.REL_X, e.REL_Y, e.REL_WHEEL, e.REL_HWHEEL,
               e.REL_WHEEL_HI_RES, e.REL_HWHEEL_HI_RES]
        self.supported = set(keys)
        self.ui = evdev.UInput({e.EV_KEY: keys, e.EV_REL: rel}, name=VIRTUAL_NAME)
        self.detents = {e.REL_WHEEL: 0, e.REL_HWHEEL: 0}

    def key(self, code, value):
        if code in self.supported:
            self.ui.write(e.EV_KEY, code, value)
            self.ui.syn()

    def move(self, dx, dy):
        if dx:
            self.ui.write(e.EV_REL, e.REL_X, dx)
        if dy:
            self.ui.write(e.EV_REL, e.REL_Y, dy)
        self.ui.syn()

    def wheel(self, vertical, horizontal):
        self._axis(e.REL_WHEEL, e.REL_WHEEL_HI_RES, vertical)
        self._axis(e.REL_HWHEEL, e.REL_HWHEEL_HI_RES, horizontal)
        self.ui.syn()

    def _axis(self, legacy, hires, amount):
        if not amount:
            return
        self.ui.write(e.EV_REL, hires, amount)
        total = self.detents[legacy]
        total = amount if total * amount < 0 else total + amount
        steps = int(total / DETENT)
        self.detents[legacy] = total - steps * DETENT
        if steps:
            self.ui.write(e.EV_REL, legacy, steps)

    def close(self):
        self.ui.close()


class Source:
    """A physical trackball."""

    def __init__(self, device):
        self.device = device
        self.grabbed = False
        self.dropping = False
        rel = device.capabilities().get(e.EV_REL, [])
        self.hires = e.REL_WHEEL_HI_RES in rel

    def grab_when_idle(self):
        """Grabbing mid-click would leave the desktop with a stuck button."""
        if not self.grabbed and not self.device.active_keys():
            self.device.grab()
            self.grabbed = True

    def ungrab(self):
        if self.grabbed:
            self.grabbed = False
            self.device.ungrab()

    def translate(self, event):
        """Reduce both wheel flavours to high resolution units."""
        if event.type == e.EV_REL and event.code in (e.REL_WHEEL, e.REL_HWHEEL):
            if self.hires:
                return None
            code = e.REL_WHEEL_HI_RES if event.code == e.REL_WHEEL else e.REL_HWHEEL_HI_RES
            return event.type, code, event.value * DETENT
        return event.type, event.code, event.value


class Client:
    def __init__(self, sock):
        self.sock = sock
        self.buffer = b""
        self.subscribed = False


class Daemon:
    def __init__(self):
        self.selector = selectors.DefaultSelector()
        self.sources = {}
        self.clients = {}
        self.ignored = set()    # nodes already known not to be trackballs
        self.denied = False
        self.tasks = collections.deque()
        self.paused = False
        self.running = True
        self.config_error = None
        self.next_scan = 0.0
        self.text_lock = threading.Lock()
        try:
            config = cfg.load()
        except (cfg.ConfigError, OSError) as exc:
            log(_("configuration ignored:"), exc)
            self.config_error = str(exc)
            config = cfg.default_config()
        i18n.set_language(config["language"])
        self.out = Output()
        self.engine = Engine(self.out, config, self.run_action, self.broadcast)
        self.wake_r, self.wake_w = os.pipe()
        os.set_blocking(self.wake_r, False)
        os.set_blocking(self.wake_w, False)
        self.selector.register(self.wake_r, selectors.EVENT_READ, self._on_wake)
        self._listen()
        self.watcher = windows.pick_watcher()
        if self.watcher:
            threading.Thread(target=self._watch_windows, daemon=True).start()

    # --- plumbing ----------------------------------------------------------
    def _listen(self):
        path = ipc.socket_path()
        self.lock_file = open(path + ".lock", "w")
        try:
            fcntl.flock(self.lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise SystemExit(_("expertball: the service is already running"))
        if os.path.exists(path):
            os.unlink(path)
        self.server = socket.socket(socket.AF_UNIX)
        old = os.umask(0o177)
        try:
            self.server.bind(path)
        finally:
            os.umask(old)
        self.server.listen()
        self.server.setblocking(False)
        self.selector.register(self.server, selectors.EVENT_READ, self._on_accept)

    def post(self, func):
        """Run `func` in the main loop; safe from any thread."""
        self.tasks.append(func)
        try:
            os.write(self.wake_w, b"x")
        except BlockingIOError:
            pass

    def _on_wake(self):
        try:
            os.read(self.wake_r, 4096)
        except BlockingIOError:
            pass
        while self.tasks:
            self.tasks.popleft()()

    def _watch_windows(self):
        try:
            self.watcher(lambda app: self.post(lambda: self._set_app(app)))
            reason = _("finished")
        except Exception as exc:
            reason = exc
        log(_("active window tracking unavailable:"), reason)
        self.post(self._watcher_ended)

    def _watcher_ended(self):
        self.watcher = None
        self._set_app(None)
        self.broadcast(self.status())

    def _set_app(self, app):
        if app != self.engine.app:
            self.engine.set_app(app)
            self.broadcast({"event": "app", "app": app})

    # --- main loop ---------------------------------------------------------
    def loop(self):
        while self.running:
            now = time.monotonic()
            if now >= self.next_scan:
                self.next_scan = now + RESCAN_S
                self.scan()
            deadline = self.next_scan
            timer = self.engine.next_deadline()
            if timer is not None:
                deadline = min(deadline, timer)
            for key, _ in self.selector.select(max(0.0, deadline - time.monotonic())):
                key.data()
            self.engine.tick(time.monotonic())

    def close(self):
        self.engine.release_all()
        for path in list(self.sources):
            self.drop(path)
        self.out.close()
        self.server.close()
        try:
            os.unlink(ipc.socket_path())
        except FileNotFoundError:
            pass

    # --- devices -----------------------------------------------------------
    def scan(self):
        """Look for new trackballs. Runs while the pointer is moving: it must be
        quick, so every node is examined only once."""
        seen, denied, changed = set(), False, False
        for node in os.listdir("/dev/input"):
            path = "/dev/input/" + node
            if not node.startswith("event") or path in self.sources:
                continue
            try:
                info = os.stat(path)
            except OSError:
                continue
            identity = (path, info.st_ino, info.st_ctime_ns)
            if identity in self.ignored:
                seen.add(identity)
            elif not is_trackball_node(node):
                seen.add(identity)
            elif not os.access(path, os.R_OK | os.W_OK):
                denied = True       # udev may still be setting the permissions
            else:
                changed = self._attach(path) or changed
        self.ignored = seen
        for path, source in list(self.sources.items()):
            self._try_grab(path, source)
        if changed or denied != self.denied:
            self.denied = denied
            self.broadcast(self.status())

    def _attach(self, path):
        try:
            device = evdev.InputDevice(path)
        except OSError:
            return False
        log(_("connected:"), device.name, path)
        self.sources[path] = Source(device)
        self.selector.register(device.fd, selectors.EVENT_READ, lambda: self._on_device(path))
        return True

    def _try_grab(self, path, source):
        if self.paused or source.grabbed:
            return
        try:
            source.grab_when_idle()
        except OSError as exc:
            if exc.errno == errno.ENODEV:
                self.drop(path)
            elif exc.errno != errno.EBUSY:
                raise

    def drop(self, path):
        source = self.sources.pop(path)
        self.selector.unregister(source.device.fd)
        self.engine.release_all()
        try:
            source.device.close()
        except OSError:
            pass
        log(_("disconnected:"), path)
        self.broadcast(self.status())

    def _on_device(self, path):
        source = self.sources.get(path)
        if source is None:
            return
        now = time.monotonic()
        try:
            events = list(source.device.read())
        except BlockingIOError:
            return
        except OSError:
            self.drop(path)
            return
        if not source.grabbed:
            # The desktop is still receiving these events directly.
            self._try_grab(path, source)
            return
        for event in events:
            if event.type == e.EV_SYN and event.code == e.SYN_DROPPED:
                source.dropping = True
            elif source.dropping:
                if event.type == e.EV_SYN and event.code == e.SYN_REPORT:
                    source.dropping = False
                    self.engine.sync_buttons(source.device.active_keys(), now)
            else:
                translated = source.translate(event)
                if translated:
                    self.engine.feed(*translated, now)

    def set_paused(self, paused):
        self.paused = paused
        if paused:
            self.engine.release_all()
            for source in self.sources.values():
                source.ungrab()
        else:
            for path, source in list(self.sources.items()):
                self._try_grab(path, source)
        self.broadcast(self.status())

    # --- clients -----------------------------------------------------------
    def status(self):
        names = [s.device.name for s in self.sources.values()]
        return {"event": "status", "devices": names, "paused": self.paused,
                "app": self.engine.app, "app_tracking": self.watcher is not None,
                "no_permission": not names and self.denied,
                "config_error": self.config_error}

    def broadcast(self, message):
        for client in list(self.clients.values()):
            if client.subscribed:
                self._send(client, message)

    def _send(self, client, message):
        try:
            client.sock.sendall(ipc.encode(message))
        except OSError:     # gone, or not reading: never stall the pointer
            self._close_client(client)

    def _close_client(self, client):
        if self.clients.pop(client.sock, None):
            self.selector.unregister(client.sock)
            client.sock.close()
            if not any(c.subscribed for c in self.clients.values()):
                self.engine.learning = False

    def _on_accept(self):
        try:
            sock, _ = self.server.accept()
        except OSError:
            return
        sock.setblocking(False)
        client = self.clients[sock] = Client(sock)
        self.selector.register(sock, selectors.EVENT_READ, lambda: self._on_client(client))

    def _on_client(self, client):
        if client.sock not in self.clients:
            return
        try:
            data = client.sock.recv(4096)
        except BlockingIOError:
            return
        except OSError:
            data = b""
        client.buffer += data
        if not data or len(client.buffer) > 65536:
            self._close_client(client)
            return
        *lines, client.buffer = client.buffer.split(b"\n")
        for line in lines:
            try:
                command = json.loads(line)["cmd"]
            except (ValueError, KeyError, TypeError):
                command = None
            reply = self.command(command, client)
            self._send(client, reply)

    def command(self, command, client):
        if command == "subscribe":
            client.subscribed = True
        elif command == "reload":
            try:
                config = cfg.load()
                i18n.set_language(config["language"])
                self.engine.set_config(config)
                self.config_error = None
            except (cfg.ConfigError, OSError) as exc:
                self.config_error = str(exc)
        elif command in ("pause", "resume"):
            self.set_paused(command == "pause")
        elif command == "learn":
            self.engine.learning = True
        elif command == "learn_cancel":
            self.engine.learning = False
        elif command == "quit":
            self.running = False
        elif command != "status":
            return {"event": "error", "error": _("unknown command")}
        return self.status()

    # --- actions that need the desktop ----------------------------------------
    def run_action(self, action):
        kind = action["type"]
        if kind == "text":
            if action["text"]:
                threading.Thread(target=self._paste, args=(action,), daemon=True).start()
            return
        if kind == "open":
            argv = ["xdg-open", os.path.expanduser(action["target"])]
            empty = not action["target"]
        else:
            argv = ["/bin/sh", "-c", action["command"]]
            empty = not action["command"].strip()
        if empty:
            return
        try:
            process = subprocess.Popen(argv, stdin=subprocess.DEVNULL, start_new_session=True,
                                       cwd=os.path.expanduser("~"))
        except OSError as exc:
            log(_("could not start:"), exc)
            return
        threading.Thread(target=process.wait, daemon=True).start()

    def _paste(self, action):
        """Snippets go through the clipboard: it is the only way to type any
        character regardless of the keyboard layout."""
        if os.environ.get("WAYLAND_DISPLAY") and shutil.which("wl-copy"):
            copy, read = ["wl-copy"], ["wl-paste", "-n", "-t", "text"]
        elif shutil.which("xclip"):
            copy = ["xclip", "-selection", "clipboard"]
            read = copy + ["-o", "-t", "UTF8_STRING"]
        else:
            log(_("text snippets need wl-clipboard (Wayland) or xclip (X11)"))
            return

        def put(data):
            subprocess.run(copy, input=data, timeout=3, check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        with self.text_lock:
            try:
                old = subprocess.run(read, capture_output=True, timeout=3)
                put(action["text"].encode())
                time.sleep(0.05)
                keys = ["KEY_LEFTCTRL", "KEY_V"]
                if action["terminal"]:
                    keys.insert(1, "KEY_LEFTSHIFT")
                self.post(lambda: self.engine.tap(keys))
                time.sleep(0.4)
                if old.returncode == 0:
                    put(old.stdout)
            except (OSError, subprocess.SubprocessError) as exc:
                log(_("could not insert the text:"), exc)


def main():
    try:
        daemon = Daemon()
    except (evdev.UInputError, OSError) as exc:
        log(_("cannot create the virtual device:"), exc)
        log(_("check that the udev rules are installed, then log out and back in"))
        return 1

    def stop(*_):
        daemon.running = False
        daemon.post(lambda: None)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        daemon.loop()
    finally:
        daemon.close()
    return 0

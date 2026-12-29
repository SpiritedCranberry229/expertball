"""JSON-lines protocol on a private Unix socket."""
import json
import os
import socket

from .i18n import _


def socket_path():
    base = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    return os.path.join(base, "expertball.sock")


def encode(message):
    return (json.dumps(message, ensure_ascii=False) + "\n").encode()


def request(command, timeout=2.0, **extra):
    """Send one command and return its reply. OSError if there is no daemon."""
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(timeout)
        sock.connect(socket_path())
        sock.sendall(encode({"cmd": command, **extra}))
        line = sock.makefile("rb").readline()
        if not line:
            raise OSError(_("the service closed the connection"))
        return json.loads(line)

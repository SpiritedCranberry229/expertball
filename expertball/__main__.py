import argparse
import json
import sys

from . import __version__


def main():
    parser = argparse.ArgumentParser(
        prog="expertball", description="Configuratore per Kensington Expert Mouse")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("command", nargs="?", default="gui",
                        choices=["gui", "daemon", "status", "reload", "pause", "resume", "quit"],
                        help="gui (predefinito), daemon, oppure un comando per il servizio")
    command = parser.parse_args().command
    if command == "gui":
        from .gui import main as run
        return run()
    if command == "daemon":
        from .daemon import main as run
        return run()
    from . import ipc
    try:
        print(json.dumps(ipc.request(command), indent=2, ensure_ascii=False))
    except OSError as exc:
        print(f"expertball: servizio non raggiungibile ({exc})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

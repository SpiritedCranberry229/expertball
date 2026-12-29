import argparse
import json
import sys

from . import __version__, config, i18n
from .i18n import _


def main():
    try:
        i18n.set_language(config.load()["language"])
    except (config.ConfigError, OSError):
        pass    # the command itself reports it, in the default language
    parser = argparse.ArgumentParser(
        prog="expertball", description=_("Configuration tool for the Kensington Expert Mouse"))
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("command", nargs="?", default="gui",
                        choices=["gui", "daemon", "status", "reload", "pause", "resume", "quit"],
                        help=_("gui (default), daemon, or a command for the service"))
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
        print(_("expertball: cannot reach the service ({error})").format(error=exc),
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Configuration: defaults, validation, load/save."""
import copy
import fnmatch
import json
import os
import tempfile

BUTTONS = ("tl", "tr", "bl", "br")
CHORDS = {
    "top": ("tl", "tr"),
    "bottom": ("bl", "br"),
    "left": ("tl", "bl"),
    "right": ("tr", "br"),
}
MOUSE_BUTTONS = ("left", "right", "middle", "back", "forward")
DIRECTIONS = ("up", "down", "left", "right")
RING_MODES = ("vertical", "horizontal", "zoom", "volume", "off")
ACCELS = ("none", "low", "medium", "high")

# evdev code -> physical position, as the trackball reports it out of the box.
DEFAULT_CALIBRATION = {"272": "bl", "273": "br", "274": "tl", "275": "tr"}

DEFAULT_PROFILE = {
    "name": "Tutte le applicazioni",
    "match": [],
    "buttons": {
        "tl": {"type": "mouse", "button": "middle"},
        "tr": {"type": "mouse", "button": "back"},
        "bl": {"type": "mouse", "button": "left"},
        "br": {"type": "mouse", "button": "right"},
    },
    "chords": {name: {"type": "none"} for name in CHORDS},
    "pointer": {"speed": 1.0, "accel": "none", "slow_factor": 0.3},
    "ring": {"mode": "vertical", "speed": 1.0, "invert": False, "inertia": 0},
}

DEFAULT_CONFIG = {
    "version": 1,
    "chord_ms": 50,
    "calibration": DEFAULT_CALIBRATION,
    "profiles": [DEFAULT_PROFILE],
}


class ConfigError(ValueError):
    pass


def default_config():
    return copy.deepcopy(DEFAULT_CONFIG)


def config_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "expertball", "config.json")


def _dict(value, what):
    if not isinstance(value, dict):
        raise ConfigError(f"{what}: atteso un oggetto")
    return value


def _number(value, low, high, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
        raise ConfigError(f"{what}: atteso un numero")
    return min(high, max(low, value))


def _choice(value, choices, what):
    if value not in choices:
        raise ConfigError(f"{what}: valore non valido {value!r}")
    return value


def _string(value, what):
    if not isinstance(value, str):
        raise ConfigError(f"{what}: atteso un testo")
    return value


def normalize_action(action, what="azione"):
    kind = _dict(action, what).get("type")
    if kind in ("none", "drag_lock"):
        return {"type": kind}
    if kind in ("mouse", "double_click"):
        return {"type": kind,
                "button": _choice(action.get("button", "left"), MOUSE_BUTTONS, what)}
    if kind == "scroll":
        return {"type": kind, "dir": _choice(action.get("dir", "down"), DIRECTIONS, what)}
    if kind == "keys":
        keys = action.get("keys", [])
        if not isinstance(keys, list) or not all(
                isinstance(k, str) and k.startswith("KEY_") for k in keys):
            raise ConfigError(f"{what}: elenco di tasti non valido")
        return {"type": kind, "keys": keys}
    if kind == "text":
        return {"type": kind, "text": _string(action.get("text", ""), what),
                "terminal": bool(action.get("terminal", False))}
    if kind == "command":
        return {"type": kind, "command": _string(action.get("command", ""), what)}
    if kind == "open":
        return {"type": kind, "target": _string(action.get("target", ""), what)}
    if kind in ("slow", "axis", "ball_scroll"):
        return {"type": kind, "toggle": bool(action.get("toggle", False))}
    if kind == "ring":
        return {"type": kind, "toggle": bool(action.get("toggle", False)),
                "mode": _choice(action.get("mode", "horizontal"), RING_MODES, what)}
    raise ConfigError(f"{what}: tipo sconosciuto {kind!r}")


def normalize_profile(raw):
    raw = _dict(raw, "profilo")
    base = DEFAULT_PROFILE
    match = raw.get("match", [])
    if not isinstance(match, list) or not all(isinstance(m, str) for m in match):
        raise ConfigError("profilo: elenco delle applicazioni non valido")
    buttons = _dict(raw.get("buttons", {}), "buttons")
    chords = _dict(raw.get("chords", {}), "chords")
    pointer = {**base["pointer"], **_dict(raw.get("pointer", {}), "pointer")}
    ring = {**base["ring"], **_dict(raw.get("ring", {}), "ring")}
    return {
        "name": _string(raw.get("name", base["name"]), "nome del profilo"),
        "match": list(match),
        "buttons": {b: normalize_action(buttons.get(b, base["buttons"][b]), b)
                    for b in BUTTONS},
        "chords": {c: normalize_action(chords.get(c, {"type": "none"}), c)
                   for c in CHORDS},
        "pointer": {
            "speed": _number(pointer["speed"], 0.1, 5.0, "velocità del puntatore"),
            "accel": _choice(pointer["accel"], ACCELS, "accelerazione"),
            "slow_factor": _number(pointer["slow_factor"], 0.05, 1.0, "rallentamento"),
        },
        "ring": {
            "mode": _choice(ring["mode"], RING_MODES, "ghiera"),
            "speed": _number(ring["speed"], 0.1, 10.0, "velocità della ghiera"),
            "invert": bool(ring["invert"]),
            "inertia": _number(ring["inertia"], 0, 100, "inerzia"),
        },
    }


def normalize(raw):
    raw = _dict(raw, "configurazione")
    calibration = _dict(raw.get("calibration", DEFAULT_CALIBRATION), "calibrazione")
    if not all(isinstance(k, str) and k.isdigit() and v in BUTTONS
               for k, v in calibration.items()) \
            or sorted(calibration.values()) != sorted(BUTTONS):
        raise ConfigError("calibrazione non valida")
    profiles = raw.get("profiles", [DEFAULT_PROFILE])
    if not isinstance(profiles, list) or not profiles:
        raise ConfigError("serve almeno un profilo")
    return {
        "version": 1,
        "chord_ms": _number(raw.get("chord_ms", 50), 10, 300, "chord_ms"),
        "calibration": dict(calibration),
        "profiles": [normalize_profile(p) for p in profiles],
    }


def load(path=None):
    """Load the configuration; a missing file means defaults."""
    try:
        with open(path or config_path(), encoding="utf-8") as fh:
            raw = json.load(fh)
    except FileNotFoundError:
        return default_config()
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ConfigError(f"JSON non valido: {exc}") from exc
    return normalize(raw)


def save(config, path=None):
    path = path or config_path()
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    data = json.dumps(normalize(config), indent=2, ensure_ascii=False) + "\n"
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".expertball-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(data)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def profile_for(config, app):
    """First application profile matching `app`, else the global one."""
    if app:
        for profile in config["profiles"][1:]:
            if any(fnmatch.fnmatchcase(app.lower(), m.lower()) for m in profile["match"]):
                return profile
    return config["profiles"][0]

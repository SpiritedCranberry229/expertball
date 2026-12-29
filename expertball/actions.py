"""Catalogue of actions shown by the interface, and their descriptions.

Labels are in English here and translated when shown."""
from .i18n import _


def _keys(*names):
    return {"type": "keys", "keys": ["KEY_" + n for n in names]}


# (category, [(label, action)])
CATALOG = [
    ("Mouse", [
        ("Left click", {"type": "mouse", "button": "left"}),
        ("Right click", {"type": "mouse", "button": "right"}),
        ("Middle click", {"type": "mouse", "button": "middle"}),
        ("Page back", {"type": "mouse", "button": "back"}),
        ("Page forward", {"type": "mouse", "button": "forward"}),
        ("Double click", {"type": "double_click", "button": "left"}),
        ("Drag lock", {"type": "drag_lock"}),
    ]),
    ("Pointer and scrolling", [
        ("Slow pointer", {"type": "slow", "toggle": False}),
        ("Single-axis movement", {"type": "axis", "toggle": False}),
        ("Scroll with the ball", {"type": "ball_scroll", "toggle": False}),
        ("Change ring function", {"type": "ring", "mode": "horizontal", "toggle": False}),
        ("Scroll up", {"type": "scroll", "dir": "up"}),
        ("Scroll down", {"type": "scroll", "dir": "down"}),
        ("Scroll left", {"type": "scroll", "dir": "left"}),
        ("Scroll right", {"type": "scroll", "dir": "right"}),
    ]),
    ("Editing", [
        ("Copy", _keys("LEFTCTRL", "C")),
        ("Cut", _keys("LEFTCTRL", "X")),
        ("Paste", _keys("LEFTCTRL", "V")),
        ("Undo", _keys("LEFTCTRL", "Z")),
        ("Select all", _keys("LEFTCTRL", "A")),
        ("Save", _keys("LEFTCTRL", "S")),
        ("Find", _keys("LEFTCTRL", "F")),
        ("Enter", _keys("ENTER")),
        ("Delete", _keys("DELETE")),
        ("Esc", _keys("ESC")),
    ]),
    ("Windows and tabs", [
        ("Next window", _keys("LEFTALT", "TAB")),
        ("Close window", _keys("LEFTALT", "F4")),
        ("Super key (overview or menu)", _keys("LEFTMETA")),
        ("New tab", _keys("LEFTCTRL", "T")),
        ("Close tab", _keys("LEFTCTRL", "W")),
        ("Next tab", _keys("LEFTCTRL", "TAB")),
        ("Screenshot", _keys("SYSRQ")),
    ]),
    ("Multimedia", [
        ("Volume +", _keys("VOLUMEUP")),
        ("Volume −", _keys("VOLUMEDOWN")),
        ("Mute", _keys("MUTE")),
        ("Play / pause", _keys("PLAYPAUSE")),
        ("Next track", _keys("NEXTSONG")),
        ("Previous track", _keys("PREVIOUSSONG")),
    ]),
    ("Custom", [
        ("Keyboard shortcut…", {"type": "keys", "keys": []}),
        ("Insert text…", {"type": "text", "text": "", "terminal": False}),
        ("Open a file, folder or website…", {"type": "open", "target": ""}),
        ("Run a command…", {"type": "command", "command": ""}),
    ]),
    ("Other", [("No action", {"type": "none"})]),
]

RING_LABELS = {
    "vertical": "Vertical scrolling", "horizontal": "Horizontal scrolling",
    "zoom": "Zoom (Ctrl + scrolling)", "volume": "Volume", "off": "Off",
}

KEY_LABELS = {
    "LEFTCTRL": "Ctrl", "RIGHTCTRL": "Right Ctrl", "LEFTSHIFT": "Shift", "RIGHTSHIFT": "Right "
                                                                                     "Shift",
    "LEFTALT": "Alt", "RIGHTALT": "AltGr", "LEFTMETA": "Super", "RIGHTMETA": "Right Super",
    "ENTER": "Enter", "SPACE": "Space", "DELETE": "Del", "ESC": "Esc", "TAB": "Tab",
    "BACKSPACE": "Backspace", "UP": "↑", "DOWN": "↓", "LEFT": "←", "RIGHT": "→",
    "PAGEUP": "PgUp", "PAGEDOWN": "PgDn", "HOME": "Home", "END": "End",
}


def keys_label(keys):
    names = [k.removeprefix("KEY_") for k in keys]
    return " + ".join(_(KEY_LABELS.get(n, n.capitalize())) for n in names)


def find(action):
    """Catalogue entry that represents an action, as (label, template)."""
    items = [item for _category, group in CATALOG for item in group]
    for label, template in items:
        if template == action:
            return label, template
    if action["type"] == "keys":
        return next(i for i in items if i[1] == {"type": "keys", "keys": []})
    if action["type"] == "double_click":
        return next(i for i in items if i[1]["type"] == "double_click")
    return next(i for i in items if i[1]["type"] == action["type"])


def describe(action):
    kind = action["type"]
    if kind == "none":
        return "—"
    label, template = find(action)
    if kind == "keys":
        return _(label) if template["keys"] else keys_label(action["keys"]) or _("Empty "
                                                                                 "shortcut")
    if kind == "ring":
        return _("Ring: {mode}").format(mode=_(RING_LABELS[action["mode"]]).split(" (")[0].lower())
    value = {"text": "text", "open": "target", "command": "command"}.get(kind)
    if value:
        return action[value].strip().split("\n")[0] or _(label)
    return _(label)

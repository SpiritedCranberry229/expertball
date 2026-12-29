"""Catalogue of actions shown by the interface, and their descriptions."""


def _keys(*names):
    return {"type": "keys", "keys": ["KEY_" + n for n in names]}


# (category, [(label, action)])
CATALOG = [
    ("Mouse", [
        ("Clic sinistro", {"type": "mouse", "button": "left"}),
        ("Clic destro", {"type": "mouse", "button": "right"}),
        ("Clic centrale", {"type": "mouse", "button": "middle"}),
        ("Pagina indietro", {"type": "mouse", "button": "back"}),
        ("Pagina avanti", {"type": "mouse", "button": "forward"}),
        ("Doppio clic", {"type": "double_click", "button": "left"}),
        ("Blocco trascinamento", {"type": "drag_lock"}),
    ]),
    ("Puntatore e scorrimento", [
        ("Puntatore lento", {"type": "slow", "toggle": False}),
        ("Movimento su un solo asse", {"type": "axis", "toggle": False}),
        ("Scorri con la sfera", {"type": "ball_scroll", "toggle": False}),
        ("Cambia funzione della ghiera", {"type": "ring", "mode": "horizontal", "toggle": False}),
        ("Scorri su", {"type": "scroll", "dir": "up"}),
        ("Scorri giù", {"type": "scroll", "dir": "down"}),
        ("Scorri a sinistra", {"type": "scroll", "dir": "left"}),
        ("Scorri a destra", {"type": "scroll", "dir": "right"}),
    ]),
    ("Modifica", [
        ("Copia", _keys("LEFTCTRL", "C")),
        ("Taglia", _keys("LEFTCTRL", "X")),
        ("Incolla", _keys("LEFTCTRL", "V")),
        ("Annulla", _keys("LEFTCTRL", "Z")),
        ("Seleziona tutto", _keys("LEFTCTRL", "A")),
        ("Salva", _keys("LEFTCTRL", "S")),
        ("Trova", _keys("LEFTCTRL", "F")),
        ("Invio", _keys("ENTER")),
        ("Canc", _keys("DELETE")),
        ("Esc", _keys("ESC")),
    ]),
    ("Finestre e schede", [
        ("Finestra successiva", _keys("LEFTALT", "TAB")),
        ("Chiudi finestra", _keys("LEFTALT", "F4")),
        ("Tasto Super (panoramica o menu)", _keys("LEFTMETA")),
        ("Nuova scheda", _keys("LEFTCTRL", "T")),
        ("Chiudi scheda", _keys("LEFTCTRL", "W")),
        ("Scheda successiva", _keys("LEFTCTRL", "TAB")),
        ("Cattura schermo", _keys("SYSRQ")),
    ]),
    ("Multimedia", [
        ("Volume +", _keys("VOLUMEUP")),
        ("Volume −", _keys("VOLUMEDOWN")),
        ("Muto", _keys("MUTE")),
        ("Riproduci / pausa", _keys("PLAYPAUSE")),
        ("Brano successivo", _keys("NEXTSONG")),
        ("Brano precedente", _keys("PREVIOUSSONG")),
    ]),
    ("Personalizzate", [
        ("Scorciatoia da tastiera…", {"type": "keys", "keys": []}),
        ("Inserisci un testo…", {"type": "text", "text": "", "terminal": False}),
        ("Apri file, cartella o sito…", {"type": "open", "target": ""}),
        ("Esegui un comando…", {"type": "command", "command": ""}),
    ]),
    ("Altro", [("Nessuna azione", {"type": "none"})]),
]

RING_LABELS = {
    "vertical": "Scorrimento verticale", "horizontal": "Scorrimento orizzontale",
    "zoom": "Zoom (Ctrl + scorrimento)", "volume": "Volume", "off": "Disattivata",
}

KEY_LABELS = {
    "LEFTCTRL": "Ctrl", "RIGHTCTRL": "Ctrl dx", "LEFTSHIFT": "Maiusc", "RIGHTSHIFT": "Maiusc dx",
    "LEFTALT": "Alt", "RIGHTALT": "AltGr", "LEFTMETA": "Super", "RIGHTMETA": "Super dx",
    "ENTER": "Invio", "SPACE": "Spazio", "DELETE": "Canc", "ESC": "Esc", "TAB": "Tab",
    "BACKSPACE": "Backspace", "UP": "↑", "DOWN": "↓", "LEFT": "←", "RIGHT": "→",
    "PAGEUP": "Pag ↑", "PAGEDOWN": "Pag ↓", "HOME": "Inizio", "END": "Fine",
}


def keys_label(keys):
    names = [k.removeprefix("KEY_") for k in keys]
    return " + ".join(KEY_LABELS.get(n, n.capitalize()) for n in names)


def find(action):
    """Catalogue entry that represents an action, as (label, template)."""
    items = [item for _, group in CATALOG for item in group]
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
        return label if template["keys"] else keys_label(action["keys"]) or "Scorciatoia vuota"
    if kind == "ring":
        return "Ghiera: " + RING_LABELS[action["mode"]].split(" (")[0].lower()
    value = {"text": "text", "open": "target", "command": "command"}.get(kind)
    if value:
        return action[value].strip().split("\n")[0] or label
    return label

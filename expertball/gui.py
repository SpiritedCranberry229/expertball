"""Configuration window (PyQt6)."""
import copy
import json
import os
import socket
import subprocess
import sys

from evdev import ecodes
from PyQt6.QtCore import (QEvent, QLibraryInfo, QPointF, QRectF, QSocketNotifier, Qt, QTimer,
                          QTranslator, pyqtSignal)
from PyQt6.QtGui import (QBrush, QColor, QIcon, QPainter, QPainterPath, QPalette, QPen,
                         QRadialGradient)
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QMainWindow, QMessageBox,
    QPlainTextEdit, QPushButton, QSlider, QSpinBox, QTabWidget, QVBoxLayout, QWidget)

from . import actions, config as cfg, i18n, ipc
from .i18n import _

POSITIONS = {"tl": "top left", "tr": "top right",
             "bl": "bottom left", "br": "bottom right"}
CHORD_NAMES = {"top": "top two", "bottom": "bottom two",
               "left": "left two", "right": "right two"}
ACCEL_LABELS = [("none", "None"), ("low", "Low"), ("medium", "Medium"), ("high", "High")]
MODIFIERS = [("KEY_LEFTCTRL", "Ctrl"), ("KEY_LEFTSHIFT", "Shift"),
             ("KEY_LEFTALT", "Alt"), ("KEY_LEFTMETA", "Super")]
MODIFIER_KEYS = {"KEY_LEFTCTRL", "KEY_RIGHTCTRL", "KEY_LEFTSHIFT", "KEY_RIGHTSHIFT",
                 "KEY_LEFTALT", "KEY_RIGHTALT", "KEY_LEFTMETA", "KEY_RIGHTMETA"}


def key_name(scan_code):
    """evdev name of a Qt scan code (X keycodes are evdev codes plus 8)."""
    name = ecodes.KEY.get(scan_code - 8)
    if isinstance(name, (list, tuple)):
        name = name[0]
    return name


class TrackballView(QWidget):
    """Top view of the trackball; buttons and pairs can be selected."""
    selected = pyqtSignal(str)
    SIZE = 380

    def __init__(self):
        super().__init__()
        self.setMinimumSize(self.SIZE, self.SIZE)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(_("Trackball buttons"))
        self.current = "bl"
        self.hover = None
        self.pressed = set()
        self.profile = None

    def _shapes(self):
        """Clickable shapes in a 380x380 space, pairs first (drawn on top)."""
        body = QPainterPath()
        body.addRoundedRect(QRectF(10, 10, 360, 360), 48, 48)
        hole = QPainterPath()
        hole.addEllipse(QPointF(190, 190), 118, 118)
        shapes = {}
        for name, x, y in (("tl", 10, 10), ("tr", 193, 10), ("bl", 10, 193), ("br", 193, 193)):
            quarter = QPainterPath()
            quarter.addRect(QRectF(x, y, 177, 177))
            shapes[name] = quarter.intersected(body).subtracted(hole)
        pairs = {}
        for name, x, y in (("top", 190, 40), ("bottom", 190, 340),
                           ("left", 40, 190), ("right", 340, 190)):
            pill = QPainterPath()
            pill.addEllipse(QPointF(x, y), 17, 17)
            pairs[name] = pill
        return shapes, pairs

    def _scale(self):
        side = min(self.width(), self.height())
        return side / self.SIZE, (self.width() - side) / 2, (self.height() - side) / 2

    def _at(self, position):
        scale, left, top = self._scale()
        point = QPointF((position.x() - left) / scale, (position.y() - top) / scale)
        shapes, pairs = self._shapes()
        for name, path in [*pairs.items(), *shapes.items()]:
            if path.contains(point):
                return name
        return None

    def select(self, name):
        self.current = name
        self.update()
        self.selected.emit(name)

    def mousePressEvent(self, event):
        name = self._at(event.position())
        if name:
            self.select(name)

    def mouseMoveEvent(self, event):
        name = self._at(event.position())
        if name != self.hover:
            self.hover = name
            self.setCursor(Qt.CursorShape.PointingHandCursor if name
                           else Qt.CursorShape.ArrowCursor)
            self.setToolTip(slot_title(name) if name else "")
            self.update()

    def leaveEvent(self, _event):
        self.hover = None
        self.update()

    def keyPressEvent(self, event):
        order = ["tl", "top", "tr", "right", "br", "bottom", "bl", "left"]
        step = {Qt.Key.Key_Right: 1, Qt.Key.Key_Down: 1,
                Qt.Key.Key_Left: -1, Qt.Key.Key_Up: -1}.get(event.key())
        if step is None:
            super().keyPressEvent(event)
        else:
            self.select(order[(order.index(self.current) + step) % len(order)])

    def paintEvent(self, _event):
        if not self.profile:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        scale, left, top = self._scale()
        p.translate(left, top)
        p.scale(scale, scale)
        accent = self.palette().color(QPalette.ColorRole.Highlight)
        on_accent = self.palette().color(QPalette.ColorRole.HighlightedText)
        shapes, pairs = self._shapes()
        font = p.font()
        font.setPixelSize(12)
        p.setFont(font)
        for name, path in shapes.items():
            active = name == self.current
            color = QColor("#3a3d42")
            if active:
                color = accent
            elif name == self.hover:
                color = QColor("#4a4e55")
            if name in self.pressed:
                color = color.lighter(150)
            p.fillPath(path, color)
            x = 20 if name[1] == "l" else 250
            y = 28 if name[0] == "t" else 296
            p.setPen(on_accent if active else QColor("#f1f2f4"))
            p.drawText(QRectF(x, y, 110, 56),
                       int(Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap),
                       self._elide(actions.describe(self.profile["buttons"][name])))
        p.setPen(QPen(QColor("#1d1f22"), 2))
        p.setBrush(QColor("#6d727a"))
        p.drawEllipse(QPointF(190, 190), 112, 112)
        p.setPen(QPen(QColor("#878c95"), 2))
        for step in range(60):      # knurling of the ring
            p.save()
            p.translate(190, 190)
            p.rotate(step * 6)
            p.drawLine(0, -108, 0, -98)
            p.restore()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#1d1f22"))
        p.drawEllipse(QPointF(190, 190), 92, 92)
        shine = QRadialGradient(QPointF(160, 150), 120)
        shine.setColorAt(0, QColor("#b8474f"))
        shine.setColorAt(0.5, QColor("#7d1d28"))
        shine.setColorAt(1, QColor("#3d0b12"))
        p.setBrush(QBrush(shine))
        p.drawEllipse(QPointF(190, 190), 86, 86)
        for name, path in pairs.items():
            used = self.profile["chords"][name]["type"] != "none"
            active = name == self.current
            p.setBrush(accent if active else QColor("#e8eaed") if used else QColor("#5b6068"))
            p.setPen(QPen(QColor("#ffffff") if name == self.hover else QColor("#1d1f22"), 2))
            p.drawPath(path)
            p.setPen(on_accent if active else QColor("#1d1f22") if used else QColor("#f1f2f4"))
            p.drawText(path.boundingRect(), Qt.AlignmentFlag.AlignCenter, "1+2")
        if self.hasFocus():
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(accent, 2, Qt.PenStyle.DotLine))
            p.drawRoundedRect(QRectF(4, 4, 372, 372), 52, 52)

    @staticmethod
    def _elide(text):
        return text if len(text) <= 34 else text[:33] + "…"


def slot_title(name):
    if name in POSITIONS:
        return _("Button: {position}").format(position=_(POSITIONS[name]))
    return _("Pressed together: {buttons}").format(buttons=_(CHORD_NAMES[name]))


class KeyCapture(QLineEdit):
    captured = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setReadOnly(True)
        self.setPlaceholderText(_("Click here and press a key"))

    def event(self, event):
        # Tab and shortcuts must be captured, not used by the window.
        if event.type() == QEvent.Type.ShortcutOverride:
            event.accept()
            return True
        if event.type() == QEvent.Type.KeyPress:
            name = key_name(event.nativeScanCode())
            if name and name not in MODIFIER_KEYS:
                self.captured.emit(name)
            return True
        return super().event(event)


class ActionEditor(QWidget):
    changed = pyqtSignal(dict)

    def __init__(self):
        super().__init__()
        self.action = {"type": "none"}
        self.loading = False
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(0, 0, 0, 0)
        self.combo = QComboBox()
        self.combo.setMaxVisibleItems(24)
        self.combo.setAccessibleName(_("Action"))
        for category, items in actions.CATALOG:
            self.combo.addItem(_(category))
            row = self.combo.model().item(self.combo.count() - 1)
            row.setFlags(Qt.ItemFlag.NoItemFlags)
            font = row.font()
            font.setBold(True)
            row.setFont(font)
            for label, template in items:
                self.combo.addItem("   " + _(label), json.dumps(template))
        self.combo.currentIndexChanged.connect(self._picked)
        self.box.addWidget(self.combo)
        self.details = None

    def load(self, action):
        self.loading = True
        self.action = copy.deepcopy(action)
        template = actions.find(action)[1]
        self.combo.setCurrentIndex(self.combo.findData(json.dumps(template)))
        self._build_details()
        self.loading = False

    def _picked(self, _index):
        if self.loading or not self.combo.currentData():
            return
        self.action = json.loads(self.combo.currentData())
        self._build_details()
        self.changed.emit(copy.deepcopy(self.action))

    def _set(self, key, value):
        if self.action.get(key) != value:
            self.action[key] = value
            self.changed.emit(copy.deepcopy(self.action))

    def _build_details(self):
        if self.details:
            self.box.removeWidget(self.details)
            self.details.hide()
            self.details.deleteLater()
        self.details = QWidget()
        layout = QVBoxLayout(self.details)
        layout.setContentsMargins(0, 0, 0, 0)
        kind = self.action["type"]
        custom_keys = kind == "keys" and self.combo.currentData() == json.dumps(
            {"type": "keys", "keys": []})
        if custom_keys:
            self._keys_details(layout)
        elif kind == "keys":
            self._note(layout, _("Sends {keys}.").format(
                keys=actions.keys_label(self.action["keys"])))
        elif kind == "text":
            edit = QPlainTextEdit(self.action["text"])
            edit.setPlaceholderText(_("Text to insert"))
            edit.setMaximumHeight(120)
            edit.textChanged.connect(lambda: self._set("text", edit.toPlainText()))
            layout.addWidget(edit)
            terminal = QCheckBox(_("Paste with Ctrl + Shift + V (terminals)"))
            terminal.setChecked(self.action["terminal"])
            terminal.toggled.connect(lambda on: self._set("terminal", on))
            layout.addWidget(terminal)
            self._note(layout, _("The text goes through the clipboard, which is then restored "
                                 "if it held text. It is stored unencrypted: do not use it for "
                                 "passwords."))
        elif kind in ("command", "open"):
            key = "command" if kind == "command" else "target"
            edit = QLineEdit(self.action[key])
            edit.setPlaceholderText("gnome-calculator" if kind == "command"
                                    else _("https://… or ~/Documents"))
            edit.textChanged.connect(lambda text: self._set(key, text))
            layout.addWidget(edit)
        elif kind == "drag_lock":
            self._note(layout, _("The first click holds the left button down; the second one, "
                                 "or a left click, releases it."))
        if kind == "ring":
            combo = QComboBox()
            for mode, label in actions.RING_LABELS.items():
                combo.addItem(_(label), mode)
            combo.setCurrentIndex(combo.findData(self.action["mode"]))
            combo.currentIndexChanged.connect(lambda: self._set("mode", combo.currentData()))
            layout.addWidget(combo)
        if "toggle" in self.action:
            combo = QComboBox()
            combo.addItem(_("Only while held down"), False)
            combo.addItem(_("Switch on and off with each press"), True)
            combo.setCurrentIndex(int(self.action["toggle"]))
            combo.currentIndexChanged.connect(lambda: self._set("toggle", combo.currentData()))
            layout.addWidget(combo)
        self.box.addWidget(self.details)

    def _keys_details(self, layout):
        row = QHBoxLayout()
        keys = self.action["keys"]
        boxes = {}
        capture = KeyCapture()
        main = [k for k in keys if k not in dict(MODIFIERS)]

        def update():
            chosen = [k for k, _label in MODIFIERS if boxes[k].isChecked()] + main
            capture.setText(actions.keys_label(main))
            self._set("keys", chosen)

        def on_key(name):
            main[:] = [name]
            update()

        for name, label in MODIFIERS:
            box = boxes[name] = QCheckBox(_(label))
            box.setChecked(name in keys)
            box.toggled.connect(update)
            row.addWidget(box)
        row.addStretch()
        capture.setText(actions.keys_label(main))
        capture.captured.connect(on_key)
        layout.addLayout(row)
        layout.addWidget(capture)
        self._note(layout, _("Tick the modifiers, then press the main key. Letters follow "
                             "their position on the keyboard."))

    @staticmethod
    def _note(layout, text):
        label = QLabel(text)
        label.setWordWrap(True)
        layout.addWidget(label)


class ValueSlider(QWidget):
    """Slider with a readable value. `scale` slider units make 1.0."""
    changed = pyqtSignal(float)

    def __init__(self, low, high, scale, text, name):
        super().__init__()
        self.scale, self.text = scale, text
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(round(low * scale), round(high * scale))
        self.slider.setAccessibleName(name)
        self.label = QLabel()
        self.label.setMinimumWidth(90)
        row.addWidget(self.slider)
        row.addWidget(self.label)
        self.slider.valueChanged.connect(self._moved)

    def _moved(self, value):
        self.label.setText(self.text(value / self.scale))
        self.changed.emit(value / self.scale)

    def set(self, value):
        self.slider.blockSignals(True)
        self.slider.setValue(round(value * self.scale))
        self.slider.blockSignals(False)
        self.label.setText(self.text(self.slider.value() / self.scale))


class Link(QWidget):
    """Connection to the service, retried while it is not reachable."""
    message = pyqtSignal(dict)
    state = pyqtSignal(bool)

    def __init__(self, parent):
        super().__init__(parent)
        self.hide()
        self.sock = None
        self.notifier = None
        self.buffer = b""
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.connect_now)
        self.timer.start(1000)

    def connect_now(self):
        if self.sock:
            return
        sock = socket.socket(socket.AF_UNIX)
        sock.settimeout(1)
        try:
            sock.connect(ipc.socket_path())
            sock.sendall(ipc.encode({"cmd": "subscribe"}))
        except OSError:
            sock.close()
            self.state.emit(False)
            return
        self.sock = sock
        self.buffer = b""
        self.notifier = QSocketNotifier(sock.fileno(), QSocketNotifier.Type.Read, self)
        self.notifier.activated.connect(self._read)
        self.state.emit(True)

    def send(self, command):
        if self.sock:
            try:
                self.sock.sendall(ipc.encode({"cmd": command}))
            except OSError:
                self._lost()

    def _read(self, *_):
        try:
            data = self.sock.recv(65536)
        except OSError:
            data = b""
        if not data:
            self._lost()
            return
        *lines, self.buffer = (self.buffer + data).split(b"\n")
        for line in lines:
            self.message.emit(json.loads(line))

    def _lost(self):
        if self.sock:
            self.notifier.setEnabled(False)
            self.notifier.deleteLater()
            self.sock.close()
            self.sock = None
            self.state.emit(False)


class CalibrationDialog(QDialog):
    """Ask for the four buttons in turn and record their codes."""

    def __init__(self, parent, link):
        super().__init__(parent)
        self.setWindowTitle(_("Identify buttons"))
        self.link = link
        self.order = ["tl", "tr", "bl", "br"]
        self.codes = {}
        layout = QVBoxLayout(self)
        self.label = QLabel()
        self.label.setMinimumWidth(380)
        self.label.setWordWrap(True)
        layout.addWidget(self.label)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        link.message.connect(self._message)
        link.state.connect(self._state)
        self.finished.connect(self._done)
        self._ask()

    def _ask(self, note=""):
        position = _(POSITIONS[self.order[len(self.codes)]])
        self.label.setText(note + _("Press the <b>{position}</b> button ({number} of 4). Press "
                                    "Esc to cancel.").format(
            position=position, number=len(self.codes) + 1))
        self.link.send("learn")

    def _message(self, message):
        if message.get("event") != "learned":
            return
        code = str(message["code"])
        if code in self.codes:
            self._ask(_("This button has already been identified. "))
            return
        self.codes[code] = self.order[len(self.codes)]
        if len(self.codes) == 4:
            self.accept()
        else:
            self._ask()

    def _state(self, connected):
        if not connected:
            self.reject()

    def _done(self, _result):
        self.link.message.disconnect(self._message)
        self.link.state.disconnect(self._state)
        self.link.send("learn_cancel")


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Expertball")
        self.qt_translator = None
        self.status = {}
        self.connected = False
        self.recent = []
        self.index = 0
        self.slot = "bl"
        load_error = None
        try:
            self.config = cfg.load()
        except (cfg.ConfigError, OSError) as exc:
            load_error = str(exc)
            self.config = cfg.default_config()
        self._apply_language()
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(250)
        self.save_timer.timeout.connect(self.save)
        self.link = Link(self)
        self._build()
        self.link.message.connect(self._message)
        self.link.state.connect(self._link_state)
        self.link.connect_now()
        self._reload_profiles()
        if load_error:
            QTimer.singleShot(0, lambda: QMessageBox.warning(
                self, _("Cannot read the configuration"),
                _("{error}\n\nThe defaults are shown. The file stays as it is until you change "
                  "a setting:\n{path}").format(
                    error=load_error, path=cfg.config_path())))

    @property
    def profile(self):
        return self.config["profiles"][self.index]

    # --- construction -----------------------------------------------------
    def _build(self):
        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        bar = QHBoxLayout()
        bar.addWidget(QLabel(_("Settings for")))
        self.profiles = QComboBox()
        self.profiles.setMinimumWidth(240)
        self.profiles.setAccessibleName(_("Profile"))
        self.profiles.currentIndexChanged.connect(self._profile_picked)
        bar.addWidget(self.profiles)
        add = QPushButton(_("Add application…"))
        add.clicked.connect(self._add_profile)
        bar.addWidget(add)
        self.remove = QPushButton(_("Remove"))
        self.remove.clicked.connect(self._remove_profile)
        bar.addWidget(self.remove)
        bar.addStretch()
        outer.addLayout(bar)

        middle = QHBoxLayout()
        self.view = TrackballView()
        self.view.selected.connect(self._select_slot)
        middle.addWidget(self.view, 3)
        tabs = self.tabs = QTabWidget()
        tabs.setMinimumWidth(400)
        tabs.addTab(self._buttons_tab(), _("Buttons"))
        tabs.addTab(self._pointer_tab(), _("Pointer"))
        tabs.addTab(self._ring_tab(), _("Ring"))
        tabs.addTab(self._general_tab(), _("General"))
        middle.addWidget(tabs, 3)
        outer.addLayout(middle, 1)

        foot = QHBoxLayout()
        self.state = QLabel()
        self.state.setWordWrap(True)
        foot.addWidget(self.state, 1)
        self.service = QPushButton()
        self.service.clicked.connect(self._service_clicked)
        foot.addWidget(self.service)
        outer.addLayout(foot)

    def _buttons_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.slot_label = QLabel()
        font = self.slot_label.font()
        font.setBold(True)
        self.slot_label.setFont(font)
        layout.addWidget(self.slot_label)
        self.editor = ActionEditor()
        self.editor.changed.connect(self._action_changed)
        layout.addWidget(self.editor)
        layout.addStretch()
        hint = QLabel(_("Choose a button in the picture. The “1+2” circles assign an action to "
                        "two buttons pressed together."))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        return page

    def _pointer_tab(self):
        page = QWidget()
        form = QFormLayout(page)
        self.speed = ValueSlider(0.1, 5, 20, lambda v: f"{v:.2f}×",
                                 _("Pointer speed"))
        self.speed.changed.connect(lambda v: self._change("pointer", "speed", v))
        form.addRow(_("Speed"), self.speed)
        self.accel = QComboBox()
        for value, label in ACCEL_LABELS:
            self.accel.addItem(_(label), value)
        self.accel.currentIndexChanged.connect(
            lambda: self._change("pointer", "accel", self.accel.currentData()))
        form.addRow(_("Acceleration"), self.accel)
        self.slow = ValueSlider(0.05, 1, 100, lambda v: f"{v:.0%}", _("Reduced speed"))
        self.slow.changed.connect(lambda v: self._change("pointer", "slow_factor", v))
        form.addRow(_("“Slow pointer”"), self.slow)
        note = QLabel(_("These settings add to the desktop's own. To use only this "
                        "acceleration, turn off the one in your mouse settings."))
        note.setWordWrap(True)
        form.addRow(note)
        return page

    def _ring_tab(self):
        page = QWidget()
        form = QFormLayout(page)
        self.ring_mode = QComboBox()
        for value, label in actions.RING_LABELS.items():
            self.ring_mode.addItem(_(label), value)
        self.ring_mode.currentIndexChanged.connect(
            lambda: self._change("ring", "mode", self.ring_mode.currentData()))
        form.addRow(_("Function"), self.ring_mode)
        self.ring_speed = ValueSlider(0.1, 10, 10, lambda v: f"{v:.1f}×",
                                      _("Ring speed"))
        self.ring_speed.changed.connect(lambda v: self._change("ring", "speed", v))
        form.addRow(_("Speed"), self.ring_speed)
        self.inertia = ValueSlider(0, 100, 1, lambda v: f"{v:.0f}%" if v else _("Off"),
                                   _("Inertia"))
        self.inertia.changed.connect(lambda v: self._change("ring", "inertia", v))
        form.addRow(_("Inertia"), self.inertia)
        self.invert = QCheckBox(_("Reverse the scrolling direction"))
        self.invert.toggled.connect(lambda on: self._change("ring", "invert", on))
        form.addRow(self.invert)
        return page

    def _general_tab(self):
        page = QWidget()
        form = QFormLayout(page)
        self.language = QComboBox()
        for code, name in i18n.LANGUAGES.items():
            self.language.addItem(name, code)
        self.language.setCurrentIndex(self.language.findData(self.config["language"]))
        self.language.currentIndexChanged.connect(self._language_picked)
        # Both names, so that it can be found from either language.
        form.addRow("Language / Lingua", self.language)
        self.chord_ms = QSpinBox()
        self.chord_ms.setRange(10, 300)
        self.chord_ms.setSuffix(" ms")
        self.chord_ms.valueChanged.connect(self._chord_changed)
        form.addRow(_("Two-button press window"), self.chord_ms)
        self.calibrate = QPushButton(_("Identify buttons…"))
        self.calibrate.clicked.connect(self._calibrate)
        form.addRow(_("If the buttons are mixed up"), self.calibrate)
        row = QHBoxLayout()
        for label, slot in ((_("Import…"), self._import), (_("Export…"), self._export),
                            (_("Reset…"), self._reset)):
            button = QPushButton(label)
            button.clicked.connect(slot)
            row.addWidget(button)
        form.addRow(_("Configuration"), row)
        return page

    # --- state to widgets ----------------------------------------------------
    def _reload_profiles(self):
        self.index = min(self.index, len(self.config["profiles"]) - 1)
        self.profiles.blockSignals(True)
        self.profiles.clear()
        for index, profile in enumerate(self.config["profiles"]):
            self.profiles.addItem(profile["name"] if index else _("All applications"))
        self.profiles.setCurrentIndex(self.index)
        self.profiles.blockSignals(False)
        self._show_profile()

    def _show_profile(self):
        profile = self.profile
        self.remove.setEnabled(self.index > 0)
        self.view.profile = profile
        self.view.update()
        combos = ((self.accel, profile["pointer"]["accel"]),
                  (self.ring_mode, profile["ring"]["mode"]))
        for combo, value in combos:
            combo.blockSignals(True)
            combo.setCurrentIndex(combo.findData(value))
            combo.blockSignals(False)
        self.speed.set(profile["pointer"]["speed"])
        self.slow.set(profile["pointer"]["slow_factor"])
        self.ring_speed.set(profile["ring"]["speed"])
        self.inertia.set(profile["ring"]["inertia"])
        self.invert.blockSignals(True)
        self.invert.setChecked(profile["ring"]["invert"])
        self.invert.blockSignals(False)
        self.chord_ms.blockSignals(True)
        self.chord_ms.setValue(int(self.config["chord_ms"]))
        self.chord_ms.blockSignals(False)
        self._select_slot(self.slot)

    def _select_slot(self, name):
        self.slot = name
        self.view.current = name
        self.view.update()
        self.slot_label.setText(slot_title(name))
        self.editor.load(self._slot_group()[name])

    def _slot_group(self):
        return self.profile["buttons" if self.slot in POSITIONS else "chords"]

    # --- edits -----------------------------------------------------------------
    def _action_changed(self, action):
        self._slot_group()[self.slot] = action
        self.view.update()
        self.save_timer.start()

    def _change(self, group, key, value):
        self.profile[group][key] = value
        self.save_timer.start()

    def _chord_changed(self, value):
        self.config["chord_ms"] = value
        self.save_timer.start()

    def save(self):
        self.save_timer.stop()
        try:
            cfg.save(self.config)
        except (cfg.ConfigError, OSError) as exc:
            QMessageBox.critical(self, _("Could not save"), str(exc))
            return
        self.link.send("reload")

    def closeEvent(self, event):
        if self.save_timer.isActive():
            self.save()
        super().closeEvent(event)

    def _language_picked(self):
        self.config["language"] = self.language.currentData()
        self.save()
        # Not now: rebuilding destroys the combo box that is emitting this signal.
        QTimer.singleShot(0, self._rebuild)

    def _apply_language(self):
        """Translate our texts and, where Qt's own catalogue is installed, the
        standard buttons of its dialogs."""
        language = self.config["language"]
        i18n.set_language(language)
        app = QApplication.instance()
        if self.qt_translator:
            app.removeTranslator(self.qt_translator)
            self.qt_translator = None
        translator = QTranslator(self)
        folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
        if language != "en" and translator.load("qtbase_" + language, folder):
            app.installTranslator(translator)
            self.qt_translator = translator

    def _rebuild(self):
        tab = self.tabs.currentIndex()
        self._apply_language()
        self._build()
        self.tabs.setCurrentIndex(tab)
        self._reload_profiles()
        self._show_status()

    def _profile_picked(self, index):
        if index >= 0:
            self.index = index
            self._show_profile()

    def _add_profile(self):
        if self.connected and not self.status.get("app_tracking"):
            QMessageBox.information(
                self, _("Application profiles"),
                _("This session offers no way to know which window is active, so application "
                  "profiles will not switch on.\n\nThey work on X11, Sway and Hyprland."))
        name, ok = QInputDialog.getItem(
            self, _("Add application"),
            _("Application (choose a recently used one or type the window class; * matches any "
              "text):"), self.recent, 0, True)
        name = name.strip()
        if not ok or not name:
            return
        for index, profile in enumerate(self.config["profiles"]):
            if name.lower() in (m.lower() for m in profile["match"]):
                self.profiles.setCurrentIndex(index)
                return
        profile = copy.deepcopy(self.config["profiles"][0])
        profile.update(name=name, match=[name])
        self.config["profiles"].append(profile)
        self.index = len(self.config["profiles"]) - 1
        self._reload_profiles()
        self.save()

    def _remove_profile(self):
        answer = QMessageBox.question(self, _("Remove profile"),
                                      _("Remove the settings for “{name}”?").format(
                                          name=self.profile["name"]))
        if answer == QMessageBox.StandardButton.Yes:
            del self.config["profiles"][self.index]
            self.index = 0
            self._reload_profiles()
            self.save()

    def _calibrate(self):
        dialog = CalibrationDialog(self, self.link)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.config["calibration"] = dialog.codes
            self.save()

    def _import(self):
        path = QFileDialog.getOpenFileName(self, _("Import"), "", "JSON (*.json)")[0]
        if not path:
            return
        try:
            loaded = cfg.load(path)
        except (cfg.ConfigError, OSError) as exc:
            QMessageBox.critical(self, _("Could not import"), str(exc))
            return
        answer = QMessageBox.question(
            self, _("Import"), _("Replace the current configuration?\n\nA configuration can "
                               "contain commands to run: only import files you trust."))
        if answer == QMessageBox.StandardButton.Yes:
            self._replace(loaded)

    def _export(self):
        path = QFileDialog.getSaveFileName(
            self, _("Export"), "expertball.json", "JSON (*.json)")[0]
        if path:
            try:
                cfg.save(self.config, path)
            except OSError as exc:
                QMessageBox.critical(self, _("Could not export"), str(exc))

    def _reset(self):
        answer = QMessageBox.question(
            self, _("Reset"), _("Go back to the default settings? Application profiles will "
                                  "be deleted too."))
        if answer == QMessageBox.StandardButton.Yes:
            self._replace(cfg.default_config())

    def _replace(self, config):
        config["language"] = self.config["language"]    # a preference of the person
        self.config = config
        self.index = 0
        self._reload_profiles()
        self.save()

    # --- service -----------------------------------------------------------------
    def _message(self, message):
        kind = message.get("event")
        if kind == "status":
            self.status = message
            self._remember(message.get("app"))
            self._show_status()
        elif kind == "button":
            (self.view.pressed.add if message["down"]
             else self.view.pressed.discard)(message["pos"])
            self.view.update()
        elif kind == "app":
            self._remember(message["app"])

    def _remember(self, app):
        if app and app.lower() != "expertball":
            self.recent = [app] + [a for a in self.recent if a != app][:14]

    def _link_state(self, connected):
        self.connected = connected
        if not connected:
            self.view.pressed.clear()
            self.view.update()
        self._show_status()

    def _show_status(self):
        status = self.status
        ready = self.connected and bool(status.get("devices")) and not status.get("paused")
        self.calibrate.setEnabled(ready)
        self.service.setText(_("Start service") if not self.connected
                             else _("Resume") if status.get("paused") else _("Pause"))
        if not self.connected:
            text = _("The service is not running: settings have no effect.")
        elif status.get("config_error"):
            text = _("The service ignored the configuration: {error}").format(
                error=status["config_error"])
        elif status.get("paused"):
            text = _("Paused: the trackball is using its standard behaviour.")
        elif status.get("devices"):
            text = _("Connected: {devices}").format(devices=", ".join(status["devices"]))
        elif status.get("no_permission"):
            text = (_("Trackball found, but without permission to read it. Install the udev "
                      "rules (install.sh) and reconnect the device."))
        else:
            text = _("No Expert Mouse found: plug it in or pair it over Bluetooth.")
        self.state.setText(text)

    def _service_clicked(self):
        if self.connected:
            self.link.send("resume" if self.status.get("paused") else "pause")
            return
        env = dict(os.environ)
        package = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        env["PYTHONPATH"] = os.pathsep.join(filter(None, [package, env.get("PYTHONPATH")]))
        process = subprocess.Popen([sys.executable, "-m", "expertball", "daemon"], env=env,
                                   start_new_session=True, stdin=subprocess.DEVNULL)
        self.service.setEnabled(False)

        def check():
            self.service.setEnabled(True)
            if process.poll() not in (None, 0) and not self.connected:
                QMessageBox.critical(
                    self, _("Service not started"),
                    _("The service stopped right away. Usually it cannot access /dev/uinput: "
                      "run install.sh, then log out and back in.\n\nFor details, run "
                      "“expertball daemon” in a terminal."))
        QTimer.singleShot(1500, check)


def main():
    app = QApplication(["expertball"])
    app.setApplicationName("Expertball")
    app.setDesktopFileName("expertball")
    app.setWindowIcon(QIcon.fromTheme("expertball"))
    window = Window()
    window.resize(900, 560)
    window.show()
    return app.exec()

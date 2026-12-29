"""Input transformation. No I/O: time is passed in and output is injected,
so all the behaviour can be tested without hardware.

`out` must provide key(code, value), move(dx, dy) and wheel(vertical, horizontal)
where wheel amounts are high resolution units (120 = one detent).
"""
import math

from evdev import ecodes as e

from .config import CHORDS, profile_for

DETENT = 120
BUTTON_CODES = {"left": e.BTN_LEFT, "right": e.BTN_RIGHT, "middle": e.BTN_MIDDLE,
                "back": e.BTN_SIDE, "forward": e.BTN_EXTRA}
DIRECTIONS = {"up": (1, 0), "down": (-1, 0), "left": (0, -1), "right": (0, 1)}
ACCEL = {"none": 0.0, "low": 0.5, "medium": 1.0, "high": 2.0}
ACCEL_FULL_SPEED = 2.5     # counts per ms at which the extra gain peaks
BALL_COUNTS_PER_DETENT = 25
AXIS_DECIDE_COUNTS = 4
AXIS_IDLE_S = 0.3
REPEAT_DELAY_S, REPEAT_S = 0.35, 0.06
COAST_STEP_S = 0.012
COAST_MIN_START, COAST_STOP = 600.0, 60.0   # units per second


class Engine:
    def __init__(self, out, config, run=None, notify=None):
        self.out = out
        self.run = run or (lambda action: None)
        self.notify = notify or (lambda event: None)
        self.app = None
        self.held = {}        # position -> "pending" | "active" | "chord" | "swallowed"
        self.pending = {}     # position -> chord deadline
        self.active = {}      # position or chord name -> function that ends the action
        self.keys = {}        # output code -> number of holders
        self.locked = False
        self.learning = False
        self.toggled = set()
        self.holding = []
        self.ring_hold = []
        self.ring_toggle = None
        self.repeats = {}
        self.dx = self.dy = self.wheel_v = self.wheel_h = 0
        self.rest_x = self.rest_y = 0.0
        self.rest_v = self.rest_h = 0.0
        self.step_acc = 0.0
        self.last_motion = 0.0
        self.axis = None
        self.axis_x = self.axis_y = 0
        self.ring_last = None
        self.velocity = 0.0
        self.coast_at = None
        self.coast_mode = None
        self.set_config(config)

    # --- configuration -------------------------------------------------
    def set_config(self, config):
        self.config = config
        self.calibration = {int(k): v for k, v in config["calibration"].items()}
        self.set_app(self.app)

    def set_app(self, app):
        self.app = app
        self.profile = profile_for(self.config, app)
        self._stop_coast()

    # --- input -----------------------------------------------------------
    def feed(self, etype, code, value, now):
        if etype == e.EV_KEY and value != 2:
            self._button(code, bool(value), now)
        elif etype == e.EV_REL:
            if code == e.REL_X:
                self.dx += value
            elif code == e.REL_Y:
                self.dy += value
            elif code == e.REL_WHEEL_HI_RES:
                self.wheel_v += value
            elif code == e.REL_HWHEEL_HI_RES:
                self.wheel_h += value
        elif etype == e.EV_SYN and code == e.SYN_REPORT:
            self._flush(now)

    def _flush(self, now):
        dx, dy, wv, wh = self.dx, self.dy, self.wheel_v, self.wheel_h
        self.dx = self.dy = self.wheel_v = self.wheel_h = 0
        if dx or dy:
            self._motion(dx, dy, now)
        if wv:
            self._ring(wv, now)
        if wh:
            self._scroll(0, wh)

    def sync_buttons(self, codes, now):
        """Realign with the real state after the kernel dropped events."""
        down = {self.calibration[c] for c in codes if c in self.calibration}
        for pos in [p for p in self.held if p not in down]:
            self._release(pos, now)

    def release_all(self):
        """Drop everything that is held (device gone, pause, shutdown)."""
        self.pending.clear()
        for name in list(self.active):
            self.active.pop(name)()
        self.held.clear()
        self.repeats.clear()
        self.toggled.clear()
        self.ring_toggle = None
        self.locked = False
        self.dx = self.dy = self.wheel_v = self.wheel_h = 0
        self._stop_coast()
        for code in list(self.keys):
            self.keys.pop(code)
            self.out.key(code, 0)

    # --- timers ------------------------------------------------------------
    def next_deadline(self):
        times = list(self.pending.values()) + [r[0] for r in self.repeats.values()]
        if self.coast_at is not None:
            times.append(self.coast_at)
        return min(times, default=None)

    def tick(self, now):
        for pos in [p for p, t in self.pending.items() if t <= now]:
            self._activate(pos, now)
        for item in self.repeats.values():
            if item[0] <= now:
                self._scroll_dir(item[1])
                item[0] = now + REPEAT_S
        if self.coast_at is not None and self.coast_at <= now:
            self._coast(now)

    # --- buttons -----------------------------------------------------------
    def _button(self, code, down, now):
        pos = self.calibration.get(code)
        if down:
            self._stop_coast()
        if self.learning and down:
            self.learning = False
            self.held[pos or code] = "swallowed"
            self.notify({"event": "learned", "code": code})
            return
        if pos is None:
            if self.held.get(code) == "swallowed":
                del self.held[code]
            else:
                self._key(code, down)
            return
        self.notify({"event": "button", "pos": pos, "down": down})
        if down:
            self._press(pos, now)
        else:
            self._release(pos, now)

    def _press(self, pos, now):
        if pos in self.held:
            return
        in_chord = False
        for name, members in CHORDS.items():
            action = self.profile["chords"][name]
            if pos not in members or action["type"] == "none":
                continue
            other = members[0] if members[1] == pos else members[1]
            if other in self.pending:
                del self.pending[other]
                self.held[other] = self.held[pos] = "chord"
                self.active[name] = self._start(action, name, now)
                return
            in_chord = in_chord or other not in self.held
        self.held[pos] = "pending"
        if in_chord:
            self.pending[pos] = now + self.config["chord_ms"] / 1000
        else:
            self._activate(pos, now)

    def _activate(self, pos, now):
        self.pending.pop(pos, None)
        self.held[pos] = "active"
        self.active[pos] = self._start(self.profile["buttons"][pos], pos, now)

    def _release(self, pos, now):
        state = self.held.get(pos)
        if state == "pending":      # quick tap: do not lose the click
            self._activate(pos, now)
            state = "active"
        self.held.pop(pos, None)
        if state == "active":
            self.active.pop(pos)()
        elif state == "chord":      # the chord ends with the first release
            for name, members in CHORDS.items():
                if pos in members and name in self.active:
                    self.active.pop(name)()

    # --- actions -----------------------------------------------------------
    def _start(self, action, owner, now):
        """Begin an action and return the function that ends it."""
        kind = action["type"]
        nothing = lambda: None
        if kind == "mouse":
            code = BUTTON_CODES[action["button"]]
            if self.locked and code == e.BTN_LEFT:
                self._unlock()
                return nothing
            self._key(code, 1)
            return lambda: self._key(code, 0)
        if kind == "double_click":
            code = BUTTON_CODES[action["button"]]
            for value in (1, 0, 1, 0):
                self._key(code, value)
        elif kind == "drag_lock":
            if self.locked:
                self._unlock()
            else:
                self.locked = True
                self._key(e.BTN_LEFT, 1)
        elif kind == "scroll":
            self._scroll_dir(action["dir"])
            self.repeats[owner] = [now + REPEAT_DELAY_S, action["dir"]]
            return lambda: self.repeats.pop(owner, None)
        elif kind == "keys":
            codes = [e.ecodes[k] for k in action["keys"] if k in e.ecodes]
            for code in codes:
                self._key(code, 1)

            def release():
                for code in reversed(codes):
                    self._key(code, 0)
            return release
        elif kind in ("slow", "axis", "ball_scroll"):
            self.axis = None
            if action["toggle"]:
                self.toggled ^= {kind}
            else:
                self.holding.append(kind)
                return lambda: self.holding.remove(kind)
        elif kind == "ring":
            mode = action["mode"]
            if action["toggle"]:
                self.ring_toggle = None if self.ring_toggle == mode else mode
            else:
                self.ring_hold.append(mode)
                return lambda: self.ring_hold.remove(mode)
        elif kind in ("text", "command", "open"):
            self.run(action)
        return nothing

    def _unlock(self):
        self.locked = False
        self._key(e.BTN_LEFT, 0)

    def _key(self, code, down):
        """Several buttons may hold the same key: only edges are emitted."""
        count = self.keys.get(code, 0)
        if down:
            self.keys[code] = count + 1
            if count == 0:
                self.out.key(code, 1)
        elif count == 1:
            del self.keys[code]
            self.out.key(code, 0)
        elif count > 1:
            self.keys[code] = count - 1

    def tap(self, names):
        codes = [e.ecodes[n] for n in names]
        for code in codes:
            self._key(code, 1)
        for code in reversed(codes):
            self._key(code, 0)

    # --- ball --------------------------------------------------------------
    def _mode(self, name):
        return name in self.toggled or name in self.holding

    def _motion(self, dx, dy, now):
        elapsed = now - self.last_motion
        self.last_motion = now
        if self._mode("axis"):
            if elapsed > AXIS_IDLE_S:
                self.axis = None
            dx, dy = self._single_axis(dx, dy)
        if self._mode("ball_scroll"):
            unit = DETENT / BALL_COUNTS_PER_DETENT * self._ring_factor()
            self._scroll(-dy * unit, dx * unit)
            return
        pointer = self.profile["pointer"]
        gain = pointer["speed"]
        extra = ACCEL[pointer["accel"]]
        if extra:
            ms = min(50.0, max(1.0, elapsed * 1000))
            gain *= 1 + extra * min(1.0, math.hypot(dx, dy) / ms / ACCEL_FULL_SPEED)
        if self._mode("slow"):
            gain *= pointer["slow_factor"]
        self.rest_x += dx * gain
        self.rest_y += dy * gain
        out_x, out_y = int(self.rest_x), int(self.rest_y)
        self.rest_x -= out_x
        self.rest_y -= out_y
        if out_x or out_y:
            self.out.move(out_x, out_y)

    def _single_axis(self, dx, dy):
        if self.axis is None:
            self.axis, self.axis_x, self.axis_y = "?", 0, 0
        if self.axis == "?":
            self.axis_x += dx
            self.axis_y += dy
            dx, dy = self.axis_x, self.axis_y
            if abs(dx) + abs(dy) < AXIS_DECIDE_COUNTS:
                return 0, 0
            self.axis = "x" if abs(dx) >= abs(dy) else "y"
        return (dx, 0) if self.axis == "x" else (0, dy)

    # --- ring --------------------------------------------------------------
    def ring_mode(self):
        if self.ring_hold:
            return self.ring_hold[-1]
        return self.ring_toggle or self.profile["ring"]["mode"]

    def _ring_factor(self):
        ring = self.profile["ring"]
        return -ring["speed"] if ring["invert"] else ring["speed"]

    def _ring(self, amount, now):
        self.coast_at = None
        mode = self.ring_mode()
        if mode in ("zoom", "volume"):
            self._ring_steps(mode, amount)
        elif mode != "off":
            amount *= self._ring_factor()
            self._ring_scroll(mode, amount)
            self._track_velocity(mode, amount, now)

    def _ring_scroll(self, mode, amount):
        # Clockwise reports negative values: that scrolls down, or right.
        if mode == "vertical":
            self._scroll(amount, 0)
        else:
            self._scroll(0, -amount)

    def _ring_steps(self, mode, amount):
        if self.step_acc * amount < 0:
            self.step_acc = 0
        self.step_acc += amount
        while abs(self.step_acc) >= DETENT:
            sign = 1 if self.step_acc > 0 else -1
            self.step_acc -= sign * DETENT
            if mode == "zoom":
                self._key(e.KEY_LEFTCTRL, 1)
                self.out.wheel(sign * DETENT, 0)
                self._key(e.KEY_LEFTCTRL, 0)
            else:       # clockwise raises the volume, like a knob
                self.tap(["KEY_VOLUMEDOWN" if sign > 0 else "KEY_VOLUMEUP"])

    def _scroll(self, vertical, horizontal):
        self.rest_v += vertical
        self.rest_h += horizontal
        out_v, out_h = int(self.rest_v), int(self.rest_h)
        self.rest_v -= out_v
        self.rest_h -= out_h
        if out_v or out_h:
            self.out.wheel(out_v, out_h)

    def _scroll_dir(self, direction):
        vertical, horizontal = DIRECTIONS[direction]
        self.out.wheel(vertical * DETENT, horizontal * DETENT)

    # --- inertia -------------------------------------------------------------
    def _track_velocity(self, mode, amount, now):
        gap = now - self.ring_last if self.ring_last is not None else 1.0
        self.ring_last = now
        if gap > 0.2 or self.velocity * amount < 0:
            self.velocity = 0.0     # first detent or direction change: no speed yet
        else:
            instant = amount / max(gap, 0.008)
            self.velocity = 0.6 * instant + 0.4 * self.velocity
        if self.profile["ring"]["inertia"] and abs(self.velocity) >= COAST_MIN_START:
            self.coast_mode = mode
            self.coast_at = now + max(0.04, min(0.2, gap * 1.5))

    def _coast(self, now):
        tau = 0.1 + self.profile["ring"]["inertia"] / 100 * 0.9
        self._ring_scroll(self.coast_mode, self.velocity * COAST_STEP_S)
        self.velocity *= math.exp(-COAST_STEP_S / tau)
        if abs(self.velocity) < COAST_STOP:
            self._stop_coast()
        else:
            self.coast_at = now + COAST_STEP_S

    def _stop_coast(self):
        self.coast_at = None
        self.velocity = 0.0

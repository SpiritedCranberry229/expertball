import copy
import os
import sys

import pytest
from evdev import ecodes as e

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from expertball import actions, config as cfg  # noqa: E402
from expertball.engine import Engine  # noqa: E402

TL, TR, BL, BR = e.BTN_MIDDLE, e.BTN_SIDE, e.BTN_LEFT, e.BTN_RIGHT


class Out:
    def __init__(self):
        self.log = []

    def key(self, code, value):
        self.log.append(("key", code, value))

    def move(self, dx, dy):
        self.log.append(("move", dx, dy))

    def wheel(self, v, h):
        self.log.append(("wheel", v, h))


class Rig:
    def __init__(self, **changes):
        self.config = cfg.default_config()
        profile = self.config["profiles"][0]
        for group, values in changes.items():
            profile[group].update(values)
        self.out, self.t, self.ran, self.events = Out(), 100.0, [], []
        self.engine = Engine(self.out, cfg.normalize(self.config), self.ran.append,
                             self.events.append)

    def btn(self, code, value):
        self.engine.feed(e.EV_KEY, code, value, self.t)
        self.syn()

    def rel(self, code, value):
        self.engine.feed(e.EV_REL, code, value, self.t)

    def syn(self):
        self.engine.feed(e.EV_SYN, e.SYN_REPORT, 0, self.t)

    def move(self, dx, dy):
        self.rel(e.REL_X, dx)
        self.rel(e.REL_Y, dy)
        self.syn()

    def ring(self, amount):
        self.rel(e.REL_WHEEL_HI_RES, amount)
        self.syn()

    def wait(self, seconds):
        end = self.t + seconds
        while (d := self.engine.next_deadline()) is not None and d <= end:
            self.t = max(self.t, d)
            self.engine.tick(self.t)
        self.t = end

    def take(self):
        log, self.out.log = self.out.log, []
        return log


def click(code):
    return [("key", code, 1), ("key", code, 0)]


def test_default_buttons_pass_straight_through():
    rig = Rig()
    for code in (TL, TR, BL, BR):
        rig.btn(code, 1)
        rig.btn(code, 0)
        assert rig.take() == click(code)


def test_chord_replaces_single_buttons():
    rig = Rig(chords={"top": {"type": "keys", "keys": ["KEY_LEFTCTRL", "KEY_C"]}})
    rig.btn(TL, 1)
    assert rig.take() == []
    rig.wait(0.02)
    rig.btn(TR, 1)
    assert rig.take() == [("key", e.KEY_LEFTCTRL, 1), ("key", e.KEY_C, 1)]
    rig.btn(TR, 0)
    assert rig.take() == [("key", e.KEY_C, 0), ("key", e.KEY_LEFTCTRL, 0)]
    rig.btn(TL, 0)
    assert rig.take() == []


def test_chord_timeout_and_quick_tap_keep_the_click():
    rig = Rig(chords={"top": {"type": "drag_lock"}})
    rig.btn(TL, 1)
    rig.wait(0.06)
    assert rig.take() == [("key", TL, 1)]
    rig.btn(TR, 1)      # too late for the chord
    assert rig.take() == [("key", TR, 1)]
    rig.btn(TL, 0)
    rig.btn(TR, 0)
    rig.take()
    rig.btn(TL, 1)
    rig.btn(TL, 0)
    assert rig.take() == click(TL)
    rig.btn(BL, 1)      # not part of any chord: no delay
    assert rig.take() == [("key", BL, 1)]


def test_drag_lock_released_by_second_press_or_left_click():
    rig = Rig(buttons={"tr": {"type": "drag_lock"}})
    rig.btn(TR, 1)
    rig.btn(TR, 0)
    assert rig.take() == [("key", BL, 1)]
    rig.btn(TR, 1)
    rig.btn(TR, 0)
    assert rig.take() == [("key", BL, 0)]
    rig.btn(TR, 1)
    rig.btn(TR, 0)
    rig.btn(BL, 1)
    rig.btn(BL, 0)
    assert rig.take() == [("key", BL, 1), ("key", BL, 0)]


def test_two_buttons_holding_the_same_output():
    rig = Rig(buttons={"tl": {"type": "mouse", "button": "left"}})
    rig.btn(BL, 1)
    rig.btn(TL, 1)
    rig.btn(BL, 0)
    assert rig.take() == [("key", BL, 1)]
    rig.btn(TL, 0)
    assert rig.take() == [("key", BL, 0)]


def test_speed_keeps_fractions():
    rig = Rig(pointer={"speed": 0.25})
    for _ in range(8):
        rig.move(1, -1)
    log = rig.take()
    assert sum(m[1] for m in log) == 2 and sum(m[2] for m in log) == -2


def test_acceleration_only_boosts_fast_motion():
    rig = Rig(pointer={"accel": "high"})
    rig.move(1, 0)
    rig.t += 0.008
    rig.take()
    rig.move(100, 0)
    assert rig.take()[0][1] > 250
    rig.t += 0.05
    rig.move(10, 0)
    assert rig.take()[0][1] <= 12


def test_slow_pointer_hold_and_toggle():
    rig = Rig(buttons={"tl": {"type": "slow", "toggle": False},
                       "tr": {"type": "slow", "toggle": True}}, pointer={"slow_factor": 0.5})
    rig.btn(TL, 1)
    rig.move(10, 0)
    rig.btn(TL, 0)
    rig.move(10, 0)
    rig.btn(TR, 1)
    rig.btn(TR, 0)
    rig.move(10, 0)
    rig.btn(TR, 1)
    rig.btn(TR, 0)
    rig.move(10, 0)
    assert rig.take() == [("move", d, 0) for d in (5, 10, 5, 10)]


def test_single_axis():
    rig = Rig(buttons={"tl": {"type": "axis", "toggle": False}})
    rig.btn(TL, 1)
    rig.move(1, 1)
    rig.move(9, 2)
    rig.move(3, 8)
    log = rig.take()
    assert [m[2] for m in log] == [0] * len(log) and sum(m[1] for m in log) == 13


def test_ball_scroll_direction():
    rig = Rig(buttons={"tl": {"type": "ball_scroll", "toggle": False}})
    rig.btn(TL, 1)
    rig.move(0, -25)
    rig.move(25, 0)
    assert rig.take() == [("wheel", 120, 0), ("wheel", 0, 120)]


def test_ring_speed_invert_and_horizontal():
    rig = Rig(ring={"speed": 2, "invert": True},
              buttons={"tl": {"type": "ring", "mode": "horizontal", "toggle": False}})
    rig.ring(120)
    assert rig.take() == [("wheel", -240, 0)]
    rig.btn(TL, 1)
    rig.ring(120)
    assert rig.take() == [("wheel", 0, 240)]


def test_ring_volume_and_zoom():
    rig = Rig(ring={"mode": "volume"})
    rig.ring(-60)
    rig.ring(-60)
    assert rig.take() == click(e.KEY_VOLUMEUP)
    rig = Rig(ring={"mode": "zoom"})
    rig.ring(120)
    assert rig.take() == [("key", e.KEY_LEFTCTRL, 1), ("wheel", 120, 0),
                          ("key", e.KEY_LEFTCTRL, 0)]


def spin(rig, n=6):
    for _ in range(n):
        rig.ring(-120)
        rig.wait(0.02)


def test_inertia_coasts_decays_and_stops():
    rig = Rig(ring={"inertia": 50})
    spin(rig)
    rig.take()
    rig.wait(10)
    log = rig.take()
    assert len(log) > 20 and all(m[1] < 0 for m in log)
    assert abs(log[0][1]) > abs(log[-1][1])
    assert rig.engine.next_deadline() is None
    spin(rig)
    rig.btn(BL, 1)
    rig.take()
    rig.wait(1)
    assert rig.take() == []


def test_no_inertia_by_default_or_when_slow():
    rig = Rig()
    spin(rig)
    assert rig.engine.next_deadline() is None
    rig = Rig(ring={"inertia": 100})
    for _ in range(4):
        rig.ring(-120)
        rig.wait(0.5)
    assert len(rig.take()) == 4


def test_scroll_button_repeats_while_held():
    rig = Rig(buttons={"tl": {"type": "scroll", "dir": "down"}})
    rig.btn(TL, 1)
    rig.wait(0.5)
    rig.btn(TL, 0)
    n = len(rig.take())
    assert n >= 3
    rig.wait(1)
    assert rig.take() == []


def test_profile_change_mid_press_releases_the_original_action():
    rig = Rig()
    app = copy.deepcopy(rig.config["profiles"][0])
    app.update(name="F", match=["fire*"])
    app["buttons"]["bl"] = {"type": "keys", "keys": ["KEY_A"]}
    rig.config["profiles"].append(app)
    rig.engine.set_config(cfg.normalize(rig.config))
    rig.btn(BL, 1)
    rig.engine.set_app("Firefox")
    rig.btn(BL, 0)
    assert rig.take() == click(BL)
    rig.btn(BL, 1)
    rig.btn(BL, 0)
    assert rig.take() == click(e.KEY_A)


def test_release_all_leaves_nothing_down():
    rig = Rig(buttons={"tl": {"type": "drag_lock"}, "tr": {"type": "keys", "keys": ["KEY_A"]}})
    rig.btn(TL, 1)
    rig.btn(TR, 1)
    rig.take()
    rig.engine.release_all()
    assert sorted(rig.take()) == sorted([("key", BL, 0), ("key", e.KEY_A, 0)])
    rig.btn(TR, 0)
    assert rig.take() == []


def test_dropped_release_is_recovered():
    rig = Rig()
    rig.btn(BL, 1)
    rig.engine.sync_buttons([], rig.t)
    assert rig.take() == click(BL)


def test_learning_swallows_one_press():
    rig = Rig()
    rig.engine.learning = True
    rig.btn(e.BTN_EXTRA, 1)
    rig.btn(e.BTN_EXTRA, 0)
    assert rig.take() == [] and rig.events == [{"event": "learned", "code": e.BTN_EXTRA}]
    rig.btn(e.BTN_EXTRA, 1)
    rig.btn(e.BTN_EXTRA, 0)
    assert rig.take() == click(e.BTN_EXTRA)


def test_commands_are_delegated():
    action = {"type": "command", "command": "true"}
    rig = Rig(buttons={"tl": action})
    rig.btn(TL, 1)
    rig.btn(TL, 0)
    assert rig.ran == [action]


def test_config_roundtrip_and_rejection(tmp_path):
    path = str(tmp_path / "d" / "c.json")
    assert cfg.load(path) == cfg.default_config()
    cfg.save(cfg.default_config(), path)
    assert cfg.load(path) == cfg.default_config()
    for bad in ({"profiles": []}, {"calibration": {"1": "tl"}}, [],
                {"profiles": [{"buttons": {"tl": {"type": "boh"}}}]},
                {"profiles": [{"pointer": {"speed": "x"}}]}):
        with pytest.raises(cfg.ConfigError):
            cfg.normalize(bad)
    (tmp_path / "bad.json").write_text("{")
    with pytest.raises(cfg.ConfigError):
        cfg.load(str(tmp_path / "bad.json"))


def test_catalogue_is_valid():
    for _, items in actions.CATALOG:
        for label, action in items:
            assert cfg.normalize_action(action) == action
            assert actions.find(action)[0] == label
            assert actions.describe(action)
            assert all(k in e.ecodes for k in action.get("keys", []))

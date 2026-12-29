import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from expertball import daemon as d  # noqa: E402


def test_other_devices_are_examined_once_and_never_opened(monkeypatch, tmp_path):
    (tmp_path / "node").touch()
    real_stat = os.stat
    info = real_stat(tmp_path / "node")
    examined, opened = [], []
    monkeypatch.setattr(d.os, "listdir", lambda _p: ["event0", "event1", "mice"])
    monkeypatch.setattr(d.os, "stat", lambda _p, **_k: info)
    monkeypatch.setattr(d, "is_trackball_node", lambda n: examined.append(n))
    monkeypatch.setattr(d.evdev, "InputDevice", opened.append)
    service = d.Daemon.__new__(d.Daemon)
    service.sources, service.ignored, service.denied = {}, set(), False
    for _ in range(3):
        service.scan()
    assert examined == ["event0", "event1"] and opened == []

"""M9-S222r hot gate: outcomes on emitted rows and on the load's on/off history, with fakes."""
import json

import pytest

from bench import nd_genie, nd_s222 as S, nd_s222r as H
from tests.test_nd_s222 import REQS, FakeBoard


class FakeLoad:
    def __init__(self):
        self.log, self.state = [], False

    def on(self):
        self.state = True
        self.log.append("on")

    def off(self):
        self.state = False
        self.log.append("off")


class Chip:
    def __init__(self, temps):
        self.temps, self.i = list(temps), 0

    def read(self):
        c = self.temps[min(self.i, len(self.temps) - 1)]
        self.i += 1
        return {"cpu_max_c": c, "npu_max_c": None}


def gate(chip, warm, sleeps=None):
    load = FakeLoad()
    sl = (lambda s: sleeps.append(s)) if sleeps is not None else (lambda s: None)
    return H.HotGate(chip.read, warm, load, sleep=sl), load


def test_starts_only_between_85_and_98_with_the_load_off():
    warms = []
    g, load = gate(Chip([60, 80, 87]), warms.append)
    assert g()["cpu_max_c"] == 87 and len(warms) == 2 and not load.state
    assert "on" in load.log and load.log[-1] == "off"


def test_above_98_waits_until_95_not_just_98():
    sleeps = []
    g, load = gate(Chip([99, 97, 96, 94]), lambda c: pytest.fail("no warm-up above 85"), sleeps)
    assert g()["cpu_max_c"] == 94 and len(sleeps) == 3      # 97 and 96 are still cooling


def test_load_is_off_when_unreadable_and_gives_up():
    g, load = gate(Chip([None]), lambda c: None)
    load.on()
    with pytest.raises(S.NotHot):
        g()
    assert not load.state


def test_never_hot_stops_bounded_with_load_off():
    n = []
    g, load = gate(Chip([50]), n.append)
    with pytest.raises(S.NotHot):
        g()
    assert len(n) == S.MAX_WARM and not load.state


def test_poller_stops_the_load_at_85_during_a_warm_call(tmp_path):
    load = FakeLoad()
    load.on()
    import time

    class Slow(FakeBoard):
        def generate(self, tag):
            time.sleep(0.3)
            assert not load.state                       # the load is off before the warm call ends
            return super().generate(tag)
    calls = []
    w = H.make_single_warm(Slow(calls), REQS["requests"][0], str(tmp_path / "w.jsonl"), load, Chip([80, 86]).read, poll_s=0.05)
    w(80.0)
    assert len(calls) == 1 and "off" in load.log
    assert len(open(tmp_path / "w.jsonl").readlines()) == 1


def test_end_to_end_rows_start_hot(tmp_path):
    chip = Chip([40, 70, 86] + [90] * 100)
    warms = []
    g, load = gate(chip, warms.append)
    out = tmp_path / "x.jsonl"
    nd_genie.run(REQS, FakeBoard([]), "BH_X", 2, str(out), temp=g, temp_each_call=True)
    r = [json.loads(x) for x in open(out)]
    assert len(r) == 12 and all(85.0 <= x["start_cpu_c"] <= 98.0 for x in r) and not load.state


def test_load_commands_and_expiry():
    started, ran, now = [], [], [0.0]
    L = H.Load("S", popen=lambda c, **k: started.append(c), run=lambda c, **k: ran.append(c), clock=lambda: now[0])
    L.on(); L.on()
    assert len(started) == 4 and all("timeout 60 " in c[-1] for c in started)       # no second set while on
    now[0] = 61.0
    L.on()
    assert len(started) == 8                                                        # loops that ended are restarted
    L.off(); L.off()
    assert len(ran) == 1 and "pkill" in ran[0][-1]

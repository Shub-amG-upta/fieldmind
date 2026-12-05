"""M9-S222 hot gate: outcomes on the emitted rows, with a fake board and a fake chip."""
import json

import pytest

from bench import nd_genie, nd_s222 as H

REQS = {"requests": [{"id": f"P{i}", "raw": True, "prompt": f"q{i}"} for i in range(6)]}


class FakeBoard:
    config = "c.json"

    def __init__(self, calls):
        self.calls = calls

    def sha256(self, name):
        return "s"

    def push_prompt(self, t):
        return True

    def generate(self, tag):
        self.calls.append(tag)
        return 0, f"[BEGIN]:r[END]", ""

    def profile(self, tag):
        return {}


class Chip:
    """Cools 3 C per reading; a warm-up round heats by `gain`."""

    def __init__(self, c, gain):
        self.c, self.gain, self.seen = c, gain, []

    def read(self):
        self.seen.append(self.c)
        r = self.c
        self.c -= 3
        return {"cpu_max_c": r, "npu_max_c": None}

    def heat(self, c):
        self.c += self.gain


def go(tmp_path, chip, sleep=lambda s: None):
    calls, warms = [], []
    w = H.make_warm([FakeBoard(warms), FakeBoard(warms)], REQS["requests"][0], str(tmp_path / "w.jsonl"))

    def warm(c):
        w(c)
        chip.heat(c)
    out = tmp_path / "x.jsonl"
    nd_genie.run(REQS, FakeBoard(calls), "BH_X", 2, str(out), temp=H.HotGate(chip.read, warm, sleep=sleep), temp_each_call=True)
    rows = [json.loads(l) for l in open(out)]
    return rows, calls, warms, tmp_path / "w.jsonl"


def test_every_counted_call_starts_hot_and_warm_calls_are_kept_apart(tmp_path):
    rows, calls, warms, wf = go(tmp_path, Chip(40.0, 9.0))
    assert len(rows) == 12 and all(r["start_cpu_c"] >= 85.0 for r in rows)
    assert len(calls) == 12                                    # counted generate calls only
    w = [json.loads(l) for l in open(wf)]
    assert len(w) == len(warms) and len(w) % 2 == 0 and w and not any("reply" in x for x in w)


def test_above_103_waits_and_never_starts(tmp_path):
    slept = []
    rows, *_ = go(tmp_path, Chip(112.0, 9.0), sleep=lambda s: slept.append(s))
    assert all(r["start_cpu_c"] <= 103.0 for r in rows) and slept


def test_never_hot_stops_after_bounded_warm_ups(tmp_path):
    with pytest.raises(H.NotHot):
        go(tmp_path, Chip(60.0, 0.0))
    assert len([l for l in open(tmp_path / "w.jsonl")]) == 2 * H.MAX_WARM
    assert not [l for l in open(tmp_path / "x.jsonl")]


def test_unreadable_temperature_gives_up(tmp_path):
    g = H.HotGate(lambda: {"cpu_max_c": None}, lambda c: None, sleep=lambda s: None)
    with pytest.raises(H.NotHot):
        g()

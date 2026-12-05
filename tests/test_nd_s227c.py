"""M9-S227c (+ M9-S232's W arms): the runner on a fake board with a fake NPU watcher, and the scorer on what it wrote."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools" / "ndguard"))
from bench import nd_s227c as sc, nd_s227c_run as run

REQS = [{"id": f"T1400_s{i}", "prompt": f"p{i}", "raw": True} for i in range(6)]


class World:
    def __init__(self, vary=lambda c: False):
        self.vary, self.n, self.con, self.now, self.seen_two = vary, 0, False, 1000.0, False

    def call(self, board, req, tag, clock):
        c = {"slot": board, "id": req["id"], "con": self.con, "n": self.n}
        self.n += 1
        if self.con:
            self.seen_two = True
        return {"status": "ok", "reply": f"text {req['id']}" + (f" changed {c['n']}" if self.vary(c) else "")}


class FakeWatcher:
    """Fires when overlapping calls ran since the last look (what WatchedSharing reports), or always if `stuck`."""
    def __init__(self, world, stuck=False):
        self.world, self.stuck, self.started, self.stopped = world, stuck, False, False

    def start(self):
        self.started = True
        return self

    def stop(self):
        self.stopped = True

    def fired(self):
        two, self.world.seen_two = self.world.seen_two, False
        return "2 processes" if two or self.stuck else None


def go(tmp_path, arm, world, stuck=False):
    w = FakeWatcher(world, stuck)
    a = run.Arm(str(tmp_path), arm, REQS, {"A": "A", "B": "B"}, lambda: {"cpu_max_c": 50.0}, lambda: [], world.call,
                lambda s: None, lambda: world.now, watcher=w)
    o = a.overlap

    def overlap(*k):
        world.con = True
        try:
            return o(*k)
        finally:
            world.con = False
    a.overlap = overlap
    return a.run(), w


def everything(tmp_path, vary=lambda c: c["con"], probe_ok=True, per_arm=None):
    for arm in sc.ARMS:
        go(tmp_path, arm, World((per_arm or {}).get(arm, vary)))
    (tmp_path / "ndguard_commit.txt").write_text("abc clean\n")
    (tmp_path / "probe.json").write_text(json.dumps({"ok": probe_ok}))
    return sc.read(str(tmp_path))


def test_w_arm_switches_at_check_2_after_the_first_overlapping_block_and_runs_one_at_a_time_after(tmp_path):
    s, w = go(tmp_path, "W_a", World())
    ev = sc.load(str(tmp_path), "W_a", "events")
    assert [e["switched"] for e in ev] == [False, True] + [False] * 8
    assert ev[0]["trigger"] is None and ev[1]["trigger"] and ev[1]["remedy"] == "serialize_calls"
    rows = sc.load(str(tmp_path), "W_a", "1") + sc.load(str(tmp_path), "W_a", "2")
    assert {r["mode"] for r in rows if r["block"] == 0} == {"con"} and {r["mode"] for r in rows if r["block"] >= 1} == {"seq"}
    assert s["trigger_switches"] == 1 and w.started and w.stopped
    assert not (tmp_path / "W_a_canary.jsonl").exists()


def test_f_arm_counts_a_firing_watcher_as_a_trigger_false_alarm_and_never_switches_on_it(tmp_path):
    s, _ = go(tmp_path, "F", World(), stuck=True)
    assert s["trigger_false_alarms"] == 10 and s["trigger_switches"] == 0
    assert {r["mode"] for r in sc.load(str(tmp_path), "F", "1")} == {"seq"}


def test_f_arm_with_a_quiet_watcher_has_no_trigger_false_alarm(tmp_path):
    s, _ = go(tmp_path, "F", World())
    assert s["trigger_false_alarms"] == 0


def test_d_and_g_arms_do_not_start_the_watcher(tmp_path):
    for arm in ("D_a", "G1_a", "R_a"):
        (tmp_path / arm).mkdir()
        _, w = go(tmp_path / arm, arm, World())
        assert not w.started


def test_end_to_end_the_race_on_overlap_reads_guard_and_trigger_work(tmp_path):
    r = everything(tmp_path)
    assert r["invalid"] == [] and r["R4"] == "the default varies"
    assert r["guard"]["W_a"]["sw_check"] == 2 and r["guard"]["W_a"]["after_varying"] == 0
    assert r["R1_G1"] == "the guard works" and r["R1_W"] == "the guard works"
    assert r["R3W"].startswith("no trigger false alarms") and r["R5"] == "one process holds"


def test_one_changed_reference_call_of_four_is_tolerated(tmp_path):
    hot = lambda c: c["con"] or (c["id"] == "T1400_s1" and c["n"] == 7)   # one R_b call of prompt s1 changes
    r = everything(tmp_path, per_arm={"R_b": hot})
    assert r["invalid"] == [] and r["reference_calls_off_reference"] == 1


def test_two_changed_reference_calls_of_one_prompt_make_it_invalid(tmp_path):
    hot = lambda c: c["con"] or c["id"] == "T1400_s1"                    # both R_b calls of prompt s1 change
    r = everything(tmp_path, per_arm={"R_b": hot})
    assert any("V1" in x and "T1400_s1" in x for x in r["invalid"])


def test_missing_or_failed_probe_is_invalid(tmp_path):
    r = everything(tmp_path, probe_ok=False)
    assert any(x.startswith("V6") for x in r["invalid"])


def test_trigger_that_never_fires_reads_does_not_work(tmp_path):
    r = everything(tmp_path)
    for arm in ("W_a", "W_b"):
        for f in tmp_path.glob(f"{arm}_*.jsonl"):
            f.unlink()
        go(tmp_path, arm, World(lambda c: c["con"]))
    # replace W_b with a run whose watcher never sees two processes
    for f in tmp_path.glob("W_b_*.jsonl"):
        f.unlink()
    wd = World(lambda c: c["con"])
    a = run.Arm(str(tmp_path), "W_b", REQS, {"A": "A", "B": "B"}, lambda: {"cpu_max_c": 50.0}, lambda: [], wd.call,
                lambda s: None, lambda: wd.now, watcher=type("Blind", (), {"start": lambda s: s, "stop": lambda s: None, "fired": lambda s: None})())
    o = a.overlap
    a.overlap = lambda *k: (setattr(wd, "con", True), o(*k), setattr(wd, "con", False))[1]
    a.run()
    assert sc.read(str(tmp_path))["R1_W"] == "the guard does not work"


def test_probe_reads_ok_only_when_idle_is_zero_and_a_call_is_seen():
    import tempfile
    seq = iter([0, 1, 1, 0])
    with tempfile.TemporaryDirectory() as d:
        p = run.probe(d, lambda r: (__import__("time").sleep(0.05), {"status": "ok"})[1], REQS[0], lambda: [None] * next(seq, 0),
                      sleep=lambda s: __import__("time").sleep(0.02), poll_s=0)
        assert p["ok"] and p["idle"] == 0 and p["during_peak"] >= 1
        busy = iter([1, 1, 1, 1, 1, 1, 1, 1])
        q = run.probe(d, lambda r: (__import__("time").sleep(0.05), {"status": "ok"})[1], REQS[0], lambda: [None] * next(busy, 1),
                      sleep=lambda s: __import__("time").sleep(0.02), poll_s=0)
        assert not q["ok"]

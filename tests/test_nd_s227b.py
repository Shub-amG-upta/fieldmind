"""M9-S227b: the runner end to end on a fake board (its rows and events), and the scorer on what the runner wrote."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools" / "ndguard"))
from bench import nd_s227b as sc, nd_s227b_run as run

REQS = [{"id": f"T1400_s{i}", "prompt": f"p{i}", "raw": True} for i in range(6)]


class World:
    """Reply of a call: wrong when `vary(call)` says so; call = dict(slot, id, con, n)."""
    def __init__(self, vary=lambda c: False, fail=lambda c: False):
        self.vary, self.fail, self.n, self.con, self.now, self.max_open, self.open = vary, fail, 0, False, 1000.0, 0, 0

    def call(self, board, req, tag, clock):
        c = {"slot": board, "id": req["id"], "con": self.con, "n": self.n}
        self.n += 1
        if self.fail(c):
            raise TimeoutError("no link")
        return {"status": "ok", "reply": f"text {req['id']}" + (f" changed {c['n']}" if self.vary(c) else "")}


def go(tmp_path, arm, world, usb=lambda: []):
    a = run.Arm(str(tmp_path), arm, REQS, {"A": "A", "B": "B"}, lambda: {"cpu_max_c": 50.0}, usb, world.call, lambda s: None, lambda: world.now)
    o = a.overlap

    def overlap(*k):
        world.con = True
        try:
            return o(*k)
        finally:
            world.con = False
    a.overlap = overlap
    return a.run()


def rows(tmp_path, arm, name):
    return sc.load(str(tmp_path), arm, name)


def everything(tmp_path, vary=lambda c: c["con"], per_arm=None):
    for arm in sc.ARMS:
        go(tmp_path, arm, World((per_arm or {}).get(arm, vary)))
    (tmp_path / "ndguard_commit.txt").write_text("abc clean\n")
    return sc.read(str(tmp_path))


def test_default_arm_overlaps_every_call_and_covers_each_prompt_once_per_block(tmp_path):
    go(tmp_path, "D_a", World())
    for p in "12":
        rs = rows(tmp_path, "D_a", p)
        assert len(rs) == 60 and {r["mode"] for r in rs} == {"con"}
        for b in range(10):
            assert sorted(r["id"] for r in rs if r["block"] == b) == [r["id"] for r in REQS]
    assert all(a["id"] != b["id"] for a, b in zip(rows(tmp_path, "D_a", "1"), rows(tmp_path, "D_a", "2")))
    assert rows(tmp_path, "D_a", "events") == []


def test_reference_is_one_process(tmp_path):
    go(tmp_path, "R_a", World())
    assert len(rows(tmp_path, "R_a", "1")) == 12 and rows(tmp_path, "R_a", "2") == []
    assert {r["mode"] for r in rows(tmp_path, "R_a", "1")} == {"seq"}


def test_guard_switches_to_sequential_and_process_2_continues(tmp_path):
    go(tmp_path, "G1_a", World(lambda c: c["con"]))
    ev = rows(tmp_path, "G1_a", "events")
    assert [e["action"] for e in ev] == ["switch"] + ["go"] * 9 and ev[0]["canary_after_equal"] is True
    for p in "12":
        assert len(rows(tmp_path, "G1_a", p)) == 60 and {r["mode"] for r in rows(tmp_path, "G1_a", p)} == {"seq"}
    can = rows(tmp_path, "G1_a", "canary")
    assert [r["mode"] for r in can[:4]] == ["con", "con", "seq", "seq"] and {r["id"] for r in can} == {"T1400_s0"}
    assert len(rows(tmp_path, "G1_a", "load")) == 2


def test_no_switch_keeps_overlapping_and_switch_happens_once(tmp_path):
    go(tmp_path, "G3_a", World(lambda c: False))
    assert {r["mode"] for r in rows(tmp_path, "G3_a", "1")} == {"con"}
    assert len(rows(tmp_path, "G3_a", "canary")) == 60 == len(rows(tmp_path, "G3_a", "load"))
    assert {r["id"] for r in rows(tmp_path, "G3_a", "canary")} == {"T1400_s0", "T1400_s1", "T1400_s2"}
    s = go(tmp_path, "G1_b", World(lambda c: True))          # still varying after the remedy: logged, never a second switch
    assert s["switches"] == 1 and s["false_alarms"] == 9


def test_third_canary_alone_is_enough_to_switch(tmp_path):
    go(tmp_path, "G3_a", World(lambda c: c["con"] and c["slot"] == "A" and c["id"] == "T1400_s2"))
    ev = rows(tmp_path, "G3_a", "events")
    assert ev[0]["switched"] and ev[0]["canaries_differing"] == 1


def test_f_arm_is_one_process_and_never_switches(tmp_path):
    s = go(tmp_path, "F", World(lambda c: c["id"] == "T1400_s1"))
    assert s["switches"] == 0 and s["false_alarms"] == 10
    assert rows(tmp_path, "F", "2") == [] and {r["mode"] for r in rows(tmp_path, "F", "1")} == {"seq"}


def test_failed_and_empty_calls_have_no_record_and_do_not_kill_the_arm(tmp_path):
    s = go(tmp_path, "G1_a", World(fail=lambda c: c["n"] == 0))
    assert s["switches"] == 1 and len(rows(tmp_path, "G1_a", "1")) == 60
    assert run.rec({"status": "ok", "reply": "  "}) == {"status": "error", "tokens": []}


def test_usb_failure_marks_the_arm_cut_not_finished(tmp_path):
    w = World()
    assert go(tmp_path, "R_a", w, lambda: [w.now])["usb_failures"] == 1
    assert (tmp_path / "R_a.cut.json").exists() and not (tmp_path / "R_a.summary.json").exists()
    go(tmp_path, "R_b", w, lambda: [w.now - 500])            # a failure before the arm does not cut it
    assert (tmp_path / "R_b.summary.json").exists()


def test_gate_holds_until_cool(tmp_path):
    temps = iter([99.0, None, 80.1, 80.0] + [40.0] * 50)
    waits = []
    a = run.Arm(str(tmp_path), "R_a", REQS, {"A": "A", "B": "B"}, lambda: {"cpu_max_c": next(temps)}, call=World().call, sleep=waits.append)
    a.run()
    assert len(waits) == 3 and rows(tmp_path, "R_a", "1")[0]["start_cpu_c"] == 80.0


def test_reading_works(tmp_path):
    r = everything(tmp_path)
    assert r["invalid"] == [] and r["D_prompts_varying"] == {"D_a": 6, "D_b": 6} and r["R4"] == "the default varies"
    assert r["R1_G1"] == r["R1_G3"] == "the guard works" and r["R2"] == "no difference shown"
    assert r["R3"] == "no false alarms in 30 checks" and r["R5"] == "one process holds"
    g = r["guard"]["G1_a"]
    assert (g["sw_check"], g["exposure"], g["exposure_with_load"], g["after_calls"]) == (1, 0, 2, 120)


def test_process_2_changes_after_the_switch_count(tmp_path):
    bad = lambda c: c["con"] or (c["slot"] == "B" and c["id"] in ("T1400_s0", "T1400_s1", "T1400_s2"))
    r = everything(tmp_path, per_arm={"G1_a": bad})
    assert r["guard"]["G1_a"]["after_varying"] == 3 and r["guard"]["G1_a"]["after_varying_p1"] == 0
    assert r["R1_G1"] == "the guard does not work" and r["R1_G3"] == "the guard works"


def test_exposure_before_a_late_switch(tmp_path):
    # canary prompt repeats until the third check; block calls of s5 vary all along while overlapping
    first = {"k": 0}

    def vary(c):
        if c["slot"] == "A" and c["id"] == "T1400_s0":
            first["k"] += 1
            return c["con"] and first["k"] >= 7              # sends 1-2, block 0, sends, block 1 = 6 equal, then differ
        return c["con"] and c["slot"] == "A" and c["id"] == "T1400_s5"
    r = everything(tmp_path, per_arm={"G1_a": vary})
    g = r["guard"]["G1_a"]
    assert g["sw_check"] == 3 and g["exposure"] == 2 and r["R1_G1"] == "partial"


def test_default_repeats_gives_no_reading(tmp_path):
    r = everything(tmp_path, vary=lambda c: False)
    assert r["R4"] == "the default repeats" and r["R1_G1"].startswith("no reading")


@pytest.mark.parametrize("arm,name", [("D_a", "2"), ("G3_b", "1"), ("F", "events")])
def test_missing_rows_are_invalid(tmp_path, arm, name):
    everything(tmp_path)
    p = tmp_path / f"{arm}_{name}.jsonl"
    p.write_text("\n".join(p.read_text().splitlines()[:-1]) + "\n")
    assert arm in sc.read(str(tmp_path))["reading"]


def test_reference_must_agree_across_the_two_arms_and_be_answered(tmp_path):
    assert "T1400_s4" in everything(tmp_path, per_arm={"R_b": lambda c: c["id"] == "T1400_s4"})["reading"]
    p = tmp_path / "R_b_1.jsonl"
    p.write_text("".join(json.dumps({**json.loads(x), "reply": ""}) + "\n" for x in p.read_text().splitlines()))
    assert "not answered" in sc.read(str(tmp_path))["reading"]


def test_false_alarms_and_leak(tmp_path):
    r = everything(tmp_path, per_arm={"F": lambda c: c["id"] in ("T1400_s0", "T1400_s1")})
    assert r["R3"] == "false alarms: 20 of 30" and r["R5"] == "one process leaks"


def test_calls_in_the_switch_block_are_after_the_switch(tmp_path):
    r = everything(tmp_path, per_arm={"G1_a": lambda c: c["con"] or c["id"] == "T1400_s5"})    # s5 keeps varying, switch at check 1
    g = r["guard"]["G1_a"]
    assert (g["exposure"], g["after_varying"]) == (0, 1)


def test_a_failed_call_is_changed_even_with_the_right_text(tmp_path):
    everything(tmp_path)
    p = tmp_path / "F_1.jsonl"
    rs = [json.loads(x) for x in p.read_text().splitlines()]
    for r in rs[:2]:
        r["status"] = "error"
    p.write_text("".join(json.dumps(r) + "\n" for r in rs))
    assert sc.read(str(tmp_path))["F_prompts_varying"] == 2

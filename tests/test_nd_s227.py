"""Tests for the M9-S227 scorer (bench/nd_s227.py) and the runner's use of ndguard's policy. Outcomes, not formulas."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools" / "ndguard"))

from bench import nd_s227 as s
from bench import nd_s227_run as run
from ndguard import core

REF = {str(i): f"text{i}" for i in range(20)}


def _rows(blocks=10, change=None, ids=range(20)):
    """One process: blocks x 20 calls; change(block, id) -> True makes that call's text differ."""
    out = []
    for b in range(blocks):
        for i in ids:
            t = f"text{i}" + ("X" if change and change(b, i) else "")
            out.append({"id": str(i), "status": "ok", "reply": t, "block": b})
    return out


def _write(d, arm, p1, p2=None, ev=None, watchdog=False):
    for proc, rs in ((1, p1), (2, p2 or [])):
        with open(os.path.join(d, f"{arm}_{proc}.jsonl"), "w") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rs))
    if ev is not None:
        with open(os.path.join(d, f"{arm}.events.jsonl"), "w") as f:
            f.write("".join(json.dumps(e) + "\n" for e in ev))
    json.dump({"watchdog": watchdog}, open(os.path.join(d, f"{arm}.summary.json"), "w"))
    with open(os.path.join(d, f"{arm}.npu.tsv"), "w") as f:
        f.write(f"{arm}_1_b0\t1\t20\n")


def _ev(switch_at=None, canaries=1, differing_f=0):
    return [{"check": k, "block": k - 1, "canaries": canaries, "switched": k == switch_at,
             "canaries_differing": differing_f, "canary_after_equal": True if k == switch_at else None} for k in range(1, 11)]


def _arm_set(d, sw1=(2, 2), sw3=(1, 1), after_change=False, d_change=True, f_diff=0, watchdog_arm=None):
    _write(d, "R_a", _rows(2))
    _write(d, "R_b", _rows(2))
    vary = (lambda b, i: i < 5 and b % 2 == 0) if d_change else None
    for a in ("D_a", "D_b"):
        _write(d, a, _rows(change=vary), _rows(change=vary), watchdog=(a == watchdog_arm))
    for a, sw in (("G1_a", sw1[0]), ("G1_b", sw1[1]), ("G3_a", sw3[0]), ("G3_b", sw3[1])):
        eff = sw or s.NO_SWITCH
        ch = (lambda b, i, eff=eff: (b < eff - 1 and i == 3) or (after_change and b >= eff - 1 and i < 4))
        _write(d, a, _rows(change=ch), _rows(blocks=min(eff - 1, 10), change=ch), _ev(sw, 1 if a.startswith("G1") else 3))
    _write(d, "F", _rows(), ev=_ev(None, 3, f_diff))
    open(os.path.join(d, "ndguard_commit.txt"), "w").write("abc clean\n")


def test_guard_works(tmp_path):
    _arm_set(tmp_path)
    r = s.read(str(tmp_path))
    assert r["invalid"] == []
    assert r["R1_G1"] == "the guard works" and r["R1_G3"] == "the guard works"
    assert r["R4"] == "the default varies"
    assert r["R3"] == "no false alarms in 30 checks"
    assert r["R5"] == "one process holds"


def test_partial_when_switch_late(tmp_path):
    _arm_set(tmp_path, sw1=(3, 2))
    assert s.read(str(tmp_path))["R1_G1"] == "partial"


def test_does_not_work_when_never_switches(tmp_path):
    _arm_set(tmp_path, sw1=(None, 2))
    r = s.read(str(tmp_path))
    assert r["guard"]["G1_a"]["sw_check"] == s.NO_SWITCH
    assert r["R1_G1"] == "the guard does not work"


def test_does_not_work_when_variation_continues_after_switch(tmp_path):
    _arm_set(tmp_path, after_change=True)
    r = s.read(str(tmp_path))
    assert r["guard"]["G1_a"]["after_varying"] == 4
    assert r["R1_G1"] == "the guard does not work"


def test_three_canaries_earlier(tmp_path):
    _arm_set(tmp_path, sw1=(3, 2), sw3=(1, 2))
    assert s.read(str(tmp_path))["R2"] == "3 canaries detect earlier"
    _arm_set(tmp_path, sw1=(1, 2), sw3=(2, 2))
    assert s.read(str(tmp_path))["R2"] == "3 canaries do not help"


def test_exposure_counts_changes_before_switch(tmp_path):
    _arm_set(tmp_path, sw1=(3, 2))
    g = s.read(str(tmp_path))["guard"]["G1_a"]
    assert g["exposure"] == 4      # prompt 3 changed in blocks 0 and 1, in both processes


def test_default_repeats_gives_no_reading(tmp_path):
    _arm_set(tmp_path, d_change=False)
    r = s.read(str(tmp_path))
    assert r["R4"] == "the default repeats"
    assert r["R1_G1"].startswith("no reading")


def test_false_alarms_counted(tmp_path):
    _arm_set(tmp_path, f_diff=1)
    assert s.read(str(tmp_path))["R3"] == "false alarms: 10 of 30"


def test_invalid_when_references_disagree(tmp_path):
    _arm_set(tmp_path)
    _write(tmp_path, "R_b", _rows(2, change=lambda b, i: i == 7))
    assert s.read(str(tmp_path))["reading"].startswith("no reading: invalid")


def test_invalid_on_watchdog(tmp_path):
    _arm_set(tmp_path, watchdog_arm="D_b")
    assert "V6" in s.read(str(tmp_path))["reading"]


def test_runner_uses_ndguard_policy_on_text():
    # the runner's record keeps only the reply text: equal texts with different scores are "equal"
    a = {"status": "ok", "tokens": [{"text": "same"}]}
    b = {"status": "ok", "tokens": [{"text": "same"}]}
    c = {"status": "ok", "tokens": [{"text": "other"}]}
    p = core.Policy()
    assert p.check(a, b) == "go" and p.check(a, c) == "switch"
    f = core.Policy(capped=True)
    assert f.check(a, c) == "logged" and f.false_alarms == 1
    assert run.CANARY1 == ["8"] and run.CANARY3 == ["8", "11", "19"] and run.BLOCKS == 10


def test_process2_calls_are_exposure_not_after(tmp_path):
    # process 2 ran ahead of process 1 (blocks 0-4) before it was stopped at check 2; its changed calls count before the switch
    _arm_set(tmp_path)
    p1 = _rows(change=lambda b, i: b < 1 and i == 3)
    p2 = _rows(blocks=5, change=lambda b, i: i in (3, 6, 9, 12))
    _write(tmp_path, "G1_a", p1, p2, _ev(2, 1))
    g = s.read(str(tmp_path))["guard"]["G1_a"]
    assert g["after_varying"] == 0
    assert g["exposure"] == 1 + 20


def test_default_partly_when_one_arm_varies(tmp_path):
    _arm_set(tmp_path)
    _write(tmp_path, "D_b", _rows(), _rows())
    assert s.read(str(tmp_path))["R4"] == "partly"


def test_one_process_leaks(tmp_path):
    _arm_set(tmp_path)
    _write(tmp_path, "F", _rows(change=lambda b, i: b == 4 and i in (1, 2)), ev=_ev(None, 3, 0))
    r = s.read(str(tmp_path))
    assert r["F_prompts_varying"] == 2 and r["R5"] == "one process leaks"

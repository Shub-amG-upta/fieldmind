"""M9-S172 margin-law scorer (bench/nd_s172.py) on synthetic calls drawn from a known law."""
import math
import random

from bench import nd_s172 as S

TRUE = (0.5, 1.2, 4.0)     # a, b per 10 °C, c per 100 µs


def synth(seed=1, law=TRUE, flat=False):
    rnd = random.Random(seed); out = {}
    for a in S.W_ARMS_A + S.W_ARMS_B:
        w = S.WAIT[S.cls_of(a)]; pts = []
        for i in range(300):
            T = 40 + 45 * (1 - math.exp(-i / 60))              # warms from 40 to ~85 °C
            p = 0.4 if flat else S._p(law, T, w)
            pts.append((T, w, int(rnd.random() < p)))
        out[a] = pts
    return out


VALID = {"C_fixes": True, "W0_varies": True, "threads_ok": True, "flags_ok": True, "temps_matched": True}


def test_fit_recovers_the_law_and_holds_forward():
    r = S.read(synth(), VALID)
    f = r["fit_on_a"]
    assert abs(f["b_per_10C"] - TRUE[1]) < 0.4 and abs(f["c_per_100us"] - TRUE[2]) < 0.8
    assert r["reading"] == "the margin law holds forward" and r["n_predicted"] >= 3


def test_fails_when_b_arms_follow_another_law():
    a = synth()
    b = synth(seed=2, law=(0.5, 1.2, -4.0))                  # waits make it worse in pass b
    pts = {k: (a[k] if k in S.W_ARMS_A else b[k]) for k in a}
    assert S.read(pts, VALID)["reading"] == "the margin law fails forward"


def test_no_temperature_or_wait_effect_fails_on_signs():
    assert S.read(synth(flat=True), VALID)["reading"] == "the margin law fails forward"


def test_validity_gate():
    for k in VALID:
        v = dict(VALID); v[k] = False
        assert S.read(synth(), v)["reading"] == "no reading"


def test_times_temperatures_and_reference():
    rows = [{"latency_ms": 1000}, {"latency_ms": 2000}, {"latency_ms": 500}]
    assert S.call_times(rows, 100.0) == [100.0, 101.0, 103.0]
    assert S.temp_at([100.0, 103.0, 200.0], [(99.0, 50.0), (104.0, 55.0)]) == [50.0, 55.0, None]
    import pytest
    r1 = [{"id": 0, "status": "ok", "tokens": [1]}] * 4; r2 = [{"id": 0, "status": "ok", "tokens": [2]}] * 4
    with pytest.raises(ValueError):
        S.reference([r1, r2])
    ref = S.reference([r1, r1])
    rows = [{"id": 0, "status": "ok", "tokens": [1]}, {"id": 0, "status": "ok", "tokens": [1]},
            {"id": 0, "status": "ok", "tokens": [1]}, {"id": 0, "status": "ok", "tokens": [9]}]
    assert S.points(rows, [60.0] * 4, ref, 30) == [(60.0, 30, 0), (60.0, 30, 1)]


def test_flags_and_env():
    log100 = "nd line: ND_LINE=out bits=256 (..)\nnd s171: ND_HMX_KEEPHVX=(unset) ND_LINE_US=100 wait_us=100 bits=6553600\n"
    log0 = "nd line: ND_LINE=(unset) bits=0 (..)\nnd s171: ND_HMX_KEEPHVX=(unset) ND_LINE_US=(unset) wait_us=100 bits=0\n"
    assert S.flags_ok(log100, "W100_a") and not S.flags_ok(log100, "W30_a") and not S.flags_ok(log100, "W0_b")
    assert S.flags_ok(log0, "W0_a") and S.flags_ok(log0, "C_b") and not S.flags_ok(log0, "W60_b")
    from bench import board
    for a in S.ARMS:
        e = S.env_of(a)
        if e:
            cmd = board.lane_command("npu", "x.gguf", nd_env=e.split())
            assert all(x + " " in cmd for x in e.split())


def test_fit_uses_pass_a_only():
    a = synth(); b = synth(seed=3, law=(2.0, 0.2, 1.0))
    pts = {k: (a[k] if k in S.W_ARMS_A else b[k]) for k in a}
    want = S.fit([p for k in S.W_ARMS_A for p in a[k]])
    got = S.read(pts, VALID)["fit_on_a"]
    assert abs(got["b_per_10C"] - round(want[1], 3)) < 1e-9 and abs(got["c_per_100us"] - round(want[2], 3)) < 1e-9


def test_driver_runs_the_registered_arms_in_order():
    import re
    from pathlib import Path
    src = Path(__file__).resolve().parents[1].joinpath("results/nd/run_m9_s172.sh").read_text()
    specs = re.findall(r'"([A-Z0-9]+_[ab]) (cap|\d+)"', src)
    assert tuple(a for a, _ in specs) == S.ARMS
    assert all((v == "cap") == (S.cls_of(a) == "C") and (v == "cap" or int(v) == S.WAIT[S.cls_of(a)]) for a, v in specs)
    assert "reps=15" in src and "reps=5" in src


def test_reading_at_two_three_and_one_predicted_arms():
    # the registered rule: holds if >= 3 of 4 pass-b arms are predicted, fails if <= 1, else partly (signs positive)
    a, good, bad = synth(), synth(seed=2), synth(seed=3, law=(-3.0, 1.2, 4.0))     # bad: fewer changes than the law says
    def reading(good_arms):
        pts = {k: (a[k] if k in S.W_ARMS_A else (good[k] if k in good_arms else bad[k])) for k in a}
        r = S.read(pts, VALID)
        return r["n_predicted"], r["reading"]
    assert reading(("W100_b", "W60_b")) == (2, "partly")
    assert reading(("W100_b", "W60_b", "W30_b")) == (3, "the margin law holds forward")
    assert reading(("W100_b",)) == (1, "the margin law fails forward")

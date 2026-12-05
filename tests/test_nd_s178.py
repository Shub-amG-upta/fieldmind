"""M9-S178 scorer (bench/nd_s178.py): outcomes of score() on synthetic arms."""
import random

from bench import nd_s178 as S

LANE = "hwinfo: threads 4\n"


def row(pid, lp, top=None):
    t = {"id": 1, "logprob": lp, "top": top or {"1": lp, "2": lp - 1.0}}
    return {"id": pid, "status": "ok", "tokens": [t], "reply": "r%s" % lp, "latency_ms": 3000}


def arm(n, p_change, n_prompts_varying=20, seed=1, shift=0.0):
    """n calls over 20 prompts; on the first n_prompts_varying prompts a call changes with probability p_change (unique record)."""
    rnd = random.Random(seed); out = []
    for i in range(n):
        pid = str(i % 20)
        ch = int(pid) < n_prompts_varying and rnd.random() < p_change
        lp = -0.5 - 0.001 * (i + 1) - shift if ch else -0.5
        out.append(row(pid, lp))
    return out


def build(d4=(0.5, 20), d8=(0.5, 20), c4=(0.0, 0), c8=(0.0, 0), seed=1):
    rows = {}
    for a in S.ARMS:
        kind, q = a[0], a[1]
        p, k = {"D4": d4, "D8": d8, "C4": c4, "C8": c8}[kind + q]
        rows[a] = arm(100, p, k, seed=seed + S.ARMS.index(a))
    return rows, {a: LANE for a in S.ARMS}


def test_both_vary_fix_holds_no_effect():
    r = S.score(*build(), threads=4)
    assert r["Q4_0"]["R1"] == "varies" and r["Q8_0"]["R1"] == "varies"
    assert r["Q4_0"]["R2"] == "the fix holds" and r["Q8_0"]["R2"] == "the fix holds"
    assert r["R3"]["reading"] == "no format effect shown"


def test_q8_changes_less_and_more():
    assert S.score(*build(d8=(0.1, 20)), threads=4)["R3"]["reading"] == "Q8_0 changes less often"
    assert S.score(*build(d4=(0.1, 20)), threads=4)["R3"]["reading"] == "Q8_0 changes more often"


def test_r1_edges_three_prompts_vary_one_is_repeatable():
    assert S.score(*build(d8=(1.0, 3)), threads=4)["Q8_0"]["R1"] == "varies"
    assert S.score(*build(d8=(1.0, 2)), threads=4)["Q8_0"]["R1"] == "partly"
    assert S.score(*build(d8=(1.0, 1)), threads=4)["Q8_0"]["R1"] == "repeatable"


def test_fix_leak_needs_two_prompts():
    rows, lanes = build()
    rows["C8_a"] = arm(100, 1.0, 2, seed=5)          # 2 prompts vary in one fix arm -> the fix record is not unique: invalid
    assert S.score(rows, lanes, threads=4)["reading"].startswith("no reading: invalid")


def test_threads_gate():
    rows, lanes = build()
    assert S.score(rows, lanes, threads=6)["reading"].startswith("no reading: invalid (threads_ok")
    lanes6 = {a: "hwinfo: threads 6\n" for a in S.ARMS}
    assert not S.score(rows, lanes6, threads=6)["reading"].startswith("no reading")


def test_changed_is_counted_against_its_own_format():
    rows, lanes = build(d4=(0.0, 0), d8=(0.0, 0))
    # Q8_0's fix record differs from Q4_0's for every prompt; D8 equals C8, so no D8 call is "changed"
    for a in ("C8_a", "C8_b", "D8_a", "D8_b"):
        rows[a] = [row(r["id"], -0.7) for r in rows[a]]
    r = S.score(rows, lanes, threads=4)
    assert r["Q8_0"]["changed"][0] == 0 and r["Q4_0"]["changed"][0] == 0


def test_alpha_edge_on_both_sides():
    r = S.score(*build(d8=(0.38, 20)), threads=4)                 # p about 0.018
    assert 0.001 < r["R3"]["p_two_sided"] < 0.05 and r["R3"]["reading"] == "Q8_0 changes less often"
    r = S.score(*build(d8=(0.40, 20)), threads=4)                 # p about 0.052
    assert 0.05 < r["R3"]["p_two_sided"] < 0.2 and r["R3"]["reading"] == "no format effect shown"

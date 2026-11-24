"""M9-S175 / M9-S176 scorer (bench/nd_s175.py): frozen margin law vs frozen wait-only model, and the three secondaries."""
import math
import random

from bench import nd_s175 as M

FZ = {"law_v75": {"a": 0.8, "b_per_10C": 2.0, "c_per_100us": 5.9}, "wait_only_v75": {"a": 3.2, "c_per_100us": 5.1}}
ARMS = {"W0": 0, "W30": 30, "W60": 60, "W100": 100}


def synth(law, seed=1, n=300):
    rnd = random.Random(seed); out = {}
    for name, w in ARMS.items():
        for side in ("a", "b"):
            pts = []
            for i in range(n):
                T = 45 + 45 * (1 - math.exp(-i / 60)) + rnd.uniform(-2, 2)
                pts.append((T, w, int(rnd.random() < M.S._p(law, T, w))))
            out[f"{name}_{side}"] = pts
    return out


def test_holds_when_calls_follow_the_frozen_law():
    r = M.primary(synth((0.8, 2.0, 5.9)), FZ)
    assert r["reading"] == "the margin law holds" and r["law"]["auc"] >= 0.8


def test_fails_when_heat_works_the_other_way():
    r = M.primary(synth((0.8, -2.0, 5.9)), FZ)     # hotter calls change LESS: the law ranks worse than the wait alone
    assert r["reading"] == "the margin law fails"


def test_auc_floor_gives_partly():
    fz = {"law_v75": {"a": 0.0, "b_per_10C": 0.3, "c_per_100us": 0.3}, "wait_only_v75": {"a": 0.0, "c_per_100us": 0.1}}
    r = M.primary(synth((0.0, 0.3, 0.3)), fz)       # law is right but weak: better than wait-only, AUC well below 0.8
    assert r["law"]["auc"] < M.AUC_MIN and r["reading"] == "partly"


def test_auc_ties_and_order():
    assert M.auc([1.0, 1.0], [0, 1]) == 0.5
    assert M.auc([0.1, 0.9], [0, 1]) == 1.0 and M.auc([0.9, 0.1], [0, 1]) == 0.0
    assert M.auc([0.5], [1]) is None


def test_s1_share_of_known_alternatives():
    tok = lambda ids: {"id": 0, "tokens": [{"id": i} for i in ids]}
    ref = {0: M.tok_rec(tok([1, 2]))}
    known = {"v75:0": [M.tok_rec(tok([1, 3]))]}
    rows = [tok([1, 2]), tok([1, 3]), tok([1, 3]), tok([9, 9])]   # one unchanged, two known, one new
    r = M.s1_alternatives(rows, ref, known)
    assert (r["changed_answers"], r["seen_before"], r["reading"]) == (3, 2, "repeatable")
    r = M.s1_alternatives(rows + [tok([8, 8]), tok([7, 7])], ref, known)
    assert r["reading"] == "not repeatable"


def test_s2_needs_15_prompts_below_one():
    by = {p: {"W0": [1.0] * 3, "W60": [0.8] * 3} for p in range(15)}
    by.update({p: {"W0": [1.0] * 3, "W60": [1.2] * 3} for p in range(15, 20)})
    assert M.s2_size(by)["reading"] == "the wait shrinks the disturbance"
    by[14] = {"W0": [1.0] * 3, "W60": [1.1] * 3}
    assert M.s2_size(by)["reading"] == "not shown"
    by[14] = {"W0": [1.0] * 2, "W60": [0.5] * 3}             # under MIN_CHANGED: prompt not counted
    assert M.s2_size(by)["prompts"] == 19


def test_s3_latency_effect_and_its_absence():
    rnd = random.Random(3)
    def recs(effect):
        out = []
        for g in range(60):
            for i in range(10):
                c = int(rnd.random() < 0.5); T = 60 + rnd.uniform(-5, 5)
                out.append((g, T, i, c, 3000 * math.exp(0.002 * (T - 60) + effect * c + rnd.gauss(0, 0.02))))
        return out
    assert M.s3_latency(recs(0.02))["reading"] == "changed calls are slower"
    assert M.s3_latency(recs(0.0))["reading"] == "not shown"


def test_frozen_file_is_the_s172_pass_a_fit():
    fz = M.frozen()
    assert abs(fz["law_v75"]["a"] - 0.800) < 0.001 and abs(fz["law_v75"]["b_per_10C"] - 1.997) < 0.001
    assert abs(fz["law_v75"]["c_per_100us"] - 5.911) < 0.001
    assert fz["wait_only_v75"]["c_per_100us"] > 0 and len(fz["known_alternatives"]) > 10


def test_better_brier_but_worse_ranking_is_only_partly():
    # no heat effect in the data; the frozen law adds a wrong heat term (ranks worse than the wait alone) but is better calibrated
    fz = {"law_v75": {"a": 0.8, "b_per_10C": -0.5, "c_per_100us": 5.9}, "wait_only_v75": {"a": 3.2, "c_per_100us": 5.1}}
    r = M.primary(synth((0.8, 0.0, 5.9)), fz)
    assert r["law"]["brier"] < r["wait_only"]["brier"] and r["law"]["auc"] >= M.AUC_MIN
    assert r["law"]["auc"] < r["wait_only"]["auc"] and r["reading"] == "partly"


def test_s3_small_positive_effect_below_t2_is_not_shown():
    rnd = random.Random(1); out = []
    for g in range(60):
        for i in range(10):
            c = int(rnd.random() < 0.5); T = 60 + rnd.uniform(-5, 5)
            out.append((g, T, i, c, 3000 * math.exp(0.002 * (T - 60) + 0.001 * c + rnd.gauss(0, 0.02))))
    r = M.s3_latency(out)
    assert r["changed_pct"] > 0 and r["t"] < 2 and r["reading"] == "not shown"


def test_chip_picks_its_own_frozen_law():
    fz = dict(FZ); fz["law_v79"] = {"a": 0.8, "b_per_10C": -2.0, "c_per_100us": 5.9}; fz["wait_only_v79"] = FZ["wait_only_v75"]
    pts = synth((0.8, 2.0, 5.9))
    assert M.primary(pts, fz, "v75")["reading"] == "the margin law holds"
    assert M.primary(pts, fz, "v79")["reading"] == "the margin law fails"

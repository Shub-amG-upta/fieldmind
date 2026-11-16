"""bench.gate_stage1: the primary rule of reports/gate_stage1_prereg.md, on fake arms (no board, no runs)."""
from __future__ import annotations

from bench import gate_stage1 as G


def arm(acc_by_ep: dict, plant="boiler", ticks=20, diag=10, wall=100.0):
    out = {}
    for e, acc in acc_by_ep.items():
        k = round(acc * ticks)
        out[e] = {"plant": plant, "recs": [{"agent": 1.0 if i < k else 0.0} for i in range(ticks)],
                  "diag": diag, "ver": 1, "wall": wall, "npu_cpu": wall / 2}
    return out


EPS = [f"e{i}" for i in range(10)]


def test_equal_arms_keep_accuracy():
    a = arm({e: 0.6 for e in EPS})
    r = G.score(a, arm({e: 0.6 for e in EPS}, diag=4, wall=50.0))
    assert r["primary"]["diff"] == 0.0 and r["reading"] == "the gate keeps accuracy"
    assert r["cost"]["calls_removed"] == 0.6 and r["cost"]["wall_saved"] == 0.5
    assert r["cost"]["energy_saved_J"] == round(60 * G.J_PER_CALL, 1)


def test_a_clear_drop_costs_accuracy():
    r = G.score(arm({e: 0.8 for e in EPS}), arm({e: 0.6 for e in EPS}))
    assert r["primary"]["diff"] == -0.2 and r["reading"] == "the gate costs accuracy"


def test_a_drop_near_the_bar_is_undetermined():
    # C is 0.05 lower on half the episodes, equal on the rest: mean -0.025, interval straddles -0.02
    c = {e: (0.55 if i % 2 else 0.6) for i, e in enumerate(EPS)}
    r = G.score(arm({e: 0.6 for e in EPS}), arm(c))
    lo, hi = r["primary"]["ci95"]
    assert lo < -0.02 <= hi and r["reading"] == "undetermined"


def test_a_small_drop_whose_interval_stays_above_the_bar_keeps():
    c = {e: (0.55 if i == 0 else 0.6) for i, e in enumerate(EPS)}      # -0.005 on average
    r = G.score(arm({e: 0.6 for e in EPS}), arm(c))
    assert r["primary"]["ci95"][0] >= -0.02 and r["reading"] == "the gate keeps accuracy"


def test_only_paired_episodes_count():
    a = arm({e: 0.6 for e in EPS} | {"only_in_A": 0.0})
    c = arm({e: 0.6 for e in EPS} | {"only_in_C": 1.0})
    r = G.score(a, c)
    assert r["paired_episodes"] == 10 and r["unpaired"] == ["only_in_A", "only_in_C"]
    assert r["primary"]["diff"] == 0.0


def test_ticks_are_pooled_not_episode_means():
    # one long episode at 1.0 and one short one at 0.0: pooled over ticks, not averaged per episode
    a = arm({"long": 1.0}, ticks=30) | arm({"short": 0.0}, ticks=10)
    c = arm({"long": 1.0}, ticks=30) | arm({"short": 1.0}, ticks=10)
    r = G.score(a, c)
    assert r["primary"]["A"] == 0.75 and r["primary"]["C"] == 1.0 and r["primary"]["diff"] == 0.25


def test_bootstrap_is_fixed_by_the_seed():
    c = {e: (0.5 if i % 3 else 0.6) for i, e in enumerate(EPS)}
    r1 = G.score(arm({e: 0.6 for e in EPS}), arm(c))
    r2 = G.score(arm({e: 0.6 for e in EPS}), arm(c))
    assert r1["primary"]["ci95"] == r2["primary"]["ci95"]


def sarm(by_ep: dict, diag=0):
    """by_ep: episode -> list of (agent, regime) per tick."""
    return {e: {"plant": "boiler", "diag": diag, "ver": 0, "wall": 1.0, "npu_cpu": 1.0,
                "recs": [{"tick": t, "agent": ag, "regime": rg} for t, (ag, rg) in enumerate(ticks)]}
            for e, ticks in by_ep.items()}


def test_secondary_unsure_ticks_follow_arm_C_regime():
    # C right on its unsure ticks, D wrong there; both right on clear ticks
    c = sarm({e: [(1.0, "tie")] * 5 + [(1.0, "clear")] * 15 for e in EPS}, diag=3)
    d = sarm({e: [(0.0, "clear")] * 5 + [(1.0, "clear")] * 15 for e in EPS})
    r = G.secondary(c, d, c, d)
    assert r["D_vs_C_unsure"]["ticks"] == 50 and r["D_vs_C_unsure"]["diff"] == -1.0
    assert r["D_vs_C_unsure"]["reading"] == "the LLM beats the code trick"
    assert r["D_vs_C_all"]["diff"] == -0.25


def test_secondary_trick_matches_when_equal():
    c = sarm({e: [(1.0, "weak")] * 10 for e in EPS}, diag=3)
    b = sarm({e: [(1.0, "weak")] * 10 for e in EPS})
    r = G.secondary(c, b, c, sarm({e: [(1.0, "clear")] * 10 for e in EPS}))
    assert r["D_vs_C_unsure"]["diff"] == 0.0 and r["D_vs_C_unsure"]["reading"] == "the code trick matches the LLM"


def test_secondary_drops_invalid_B_or_D_runs():
    c = sarm({e: [(1.0, "tie")] * 4 for e in EPS}, diag=3)
    d = sarm({e: [(1.0, "tie")] * 4 for e in EPS}) | sarm({"e0": [(0.0, "tie")] * 4}, diag=2)   # e0's D asked the model
    b = sarm({e: [(1.0, "tie")] * 4 for e in EPS})
    r = G.secondary(c, b, c, d)
    assert r["invalid_runs"]["D"] == ["e0"] and r["episodes"] == 9 and r["D_vs_C_unsure"]["diff"] == 0.0

"""M9-S167 plan and scoring (bench/nd_s167.py)."""
from bench import nd_s167 as S
from bench import nd_s125_129 as P


def test_plan_is_80_blocks_balanced_fixed_and_new():
    p = S.plan()
    assert len(p) == 80 and p.count("C") == 40 and p.count("H") == 40
    assert p == S.plan()                       # deterministic
    assert p[:30] != P.plan()                  # not M9-S125 / S150's order
    assert " ".join(p[:12]) == "H C H H C C H H H C C H"   # the order fixed at registration (seed 167)


def _rows(n_blocks, odd_by_kind, plan):
    """12 calls per block over 12 prompt ids; a block of kind k makes its first odd_by_kind[k] calls differ (uniquely) from the mode."""
    rows = [{"id": "w", "status": "ok", "tokens": [{"id": 1, "logprob": -0.5}]} for _ in range(2)]
    blocks = []
    for b in range(n_blocks):
        kind = plan[b]
        blocks.append((b, kind, 40.0))
        for i in range(12):
            lp = -0.5 - 0.001 * (b + 1) if i < odd_by_kind[kind] else -0.5   # each odd call unique: the mode stays -0.5
            rows.append({"id": str(i), "status": "ok", "tokens": [{"id": 1, "logprob": lp}]})
    return rows[2:], blocks


def test_score_reads_heat_when_h_blocks_vary_more_and_not_otherwise():
    plan = S.plan()
    rows, blocks = _rows(80, {"H": 5, "C": 1}, plan)
    r = S.score(rows, blocks)
    assert r["reading"] == "heat causes it" and r["complete"] and r["H"]["odd"] > r["C"]["odd"]
    rows, blocks = _rows(80, {"H": 1, "C": 1}, plan)
    assert S.score(rows, blocks)["reading"] == "no heat effect"


def test_incomplete_run_is_flagged():
    rows, blocks = _rows(50, {"H": 5, "C": 1}, S.plan())
    assert S.score(rows, blocks)["complete"] is False


def test_secondary_counts_only_the_first_four_calls_of_each_block():
    plan = S.plan()
    rows, blocks = _rows(80, {"H": 4, "C": 0}, plan)        # every odd call sits in calls 1-4 of an H block
    r = S.score_first(rows, blocks)
    assert r["H"]["odd"] > 0 and r["C"]["odd"] == 0 and r["p_one_sided"] < 0.05
    assert r["H"]["calls"] + r["C"]["calls"] <= 80 * 4
    rows, blocks = _rows(80, {"H": 0, "C": 0}, plan)
    late = [dict(x) for x in rows]
    assert S.score_first(late, blocks)["H"]["odd"] == 0


def test_alpha_edges_both_sides_of_p_005():
    # outcome test of the registered 0.05 cut: p between 0.05 and 0.5 must read "no heat effect"; p just under 0.05 must read heat
    plan = S.plan()
    rows, blocks = _rows(12, {"H": 4, "C": 3}, plan)
    r = S.score(rows, blocks)
    assert 0.05 < r["p_one_sided"] < 0.5 and r["reading"] == "no heat effect"
    rows, blocks = _rows(24, {"H": 3, "C": 2}, plan)
    r = S.score(rows, blocks)
    assert 0.04 < r["p_one_sided"] < 0.05 and r["reading"] == "heat causes it"

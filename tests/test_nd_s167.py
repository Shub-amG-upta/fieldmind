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

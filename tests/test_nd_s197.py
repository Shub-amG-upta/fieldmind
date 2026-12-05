"""M9-S197 (H2) plan and scorer on synthetic blocks: outcomes, not formulas."""
from bench import nd_s197 as S

LANE = "hwinfo: threads 4, x\noffloaded 29/29 layers to GPU\nHTP0 model buffer size = 1700.0 MiB\n"


def rows_for(plan, odd_w, odd_r):
    """One row per call; within each block, the first `odd` calls of the kind get a non-modal token."""
    rows = []
    for b, k in enumerate(plan):
        n_odd = odd_w if k == "W" else odd_r
        for i in range(12):
            tok = 9 if (i < n_odd and b > 0) else 7
            rows.append({"id": f"p{i}", "status": "ok", "tokens": [{"id": tok, "logprob": -0.1}]})
    return rows


def blocks_for(plan, tw=70.0, tr=50.0):
    return [(b, k, tw if k == "W" else tr) for b, k in enumerate(plan)]


def test_plan_is_fixed_and_balanced():
    p = S.plan()
    assert len(p) == 30 and p.count("W") == 15 and p.count("R") == 15
    assert " ".join(p[:6]) == "W W R R W R"


def test_heat_effect_read():
    p = S.plan()
    out = S.score(rows_for(p, 4, 0), blocks_for(p), LANE, 4)
    assert all(out["validity"].values())
    assert out["reading"] == "heat causes it with rest time held equal"
    out = S.score(rows_for(p, 1, 1), blocks_for(p), LANE, 4)
    assert out["reading"] == "no heat effect at equal rest"


def test_manipulation_check():
    p = S.plan()
    out = S.score(rows_for(p, 4, 0), blocks_for(p, tw=57.9, tr=50.0), LANE, 4)
    assert out["reading"] == "no reading: the heater did not separate the conditions"
    assert S.score(rows_for(p, 4, 0), blocks_for(p, tw=58.0, tr=50.0), LANE, 4)["validity"]["heater_separates"]


def test_incomplete_blocks_and_lane():
    p = S.plan()
    rows = rows_for(p, 4, 0)
    for b in (3, 7, 11, 20):
        rows[b * 12]["status"] = "error"
    out = S.score(rows, blocks_for(p), LANE, 4)
    assert not out["validity"]["blocks_complete"] and out["reading"].startswith("no reading: invalid")
    out = S.score(rows_for(p, 4, 0), blocks_for(p), LANE.replace("29/29", "28/29"), 4)
    assert not out["validity"]["threads_and_layers"]
    out = S.score(rows_for(p, 4, 0), blocks_for(p), LANE, 6)
    assert not out["validity"]["threads_and_layers"]

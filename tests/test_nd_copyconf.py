"""bench.nd_copyconf (#56): belief parsing, bins, line-1 share per bin and the reading."""
from __future__ import annotations

from bench import nd_copyconf as C


def req(i, conf, target="RCA-01"):
    return {"id": str(i), "prompt": f"x\nWORLD MODEL: belief (from code): RCA-01 {conf}, RCA-02 0.1\n",
            "target": target, "evidence_tick": "40", "tick_s": "30.0", "onset_s": "600.0"}


def row(i, line, order="original"):
    return {"label": "m", "id": str(i), "ordering": order, "status": "ok", "reply": f'{{"r":[[{line},[1]]]}}',
            "cases": "{'1': 'RCA-01', '2': 'RCA-02'}"}


def test_belief_and_bins():
    assert C.belief(req(0, 0.98)["prompt"]) == ("RCA-01", 0.98)
    assert [C.bin_of(x) for x in (0.32, 0.6, 0.89, 0.9, 0.98)] == ["low", "mid", "mid", "high", "high"]
    assert C.rank1('{"r":[]}') is None and C.rank1("bad") is None and C.rank1('{"r":[[2,[1]]]}') == 2


def test_line1_share_and_exact_right_per_bin():
    doc = {"requests": [req(0, 0.3), req(1, 0.3), req(2, 0.95)]}
    s = C.score(doc, [row(0, 1), row(1, 2), row(2, 1), row(2, 2, "shuffle_a")])
    o = s["m"]["original"]
    assert o["low"]["n"] == 2 and o["low"]["line1"] == 0.5 and o["low"]["right"] == 0.5
    assert o["high"]["line1"] == 1.0 and o["high"]["line1_is_belief_top"] == 1.0
    assert s["m"]["shuffled"]["high"]["line1"] == 0.0


def test_reading_needs_separated_intervals_and_enough_calls():
    hi = {"n": 400, "line1_lo": 0.95, "line1_hi": 0.99}
    assert C.reading({"low": {"n": 40, "line1_lo": 0.5, "line1_hi": 0.8}, "high": hi}) == "copies more when confident"
    assert C.reading({"low": {"n": 40, "line1_lo": 0.8, "line1_hi": 0.96}, "high": hi}) == "no confidence effect"
    assert C.reading({"low": {"n": 10, "line1_lo": 0.1, "line1_hi": 0.3}, "high": hi}) == "too few low-confidence calls"

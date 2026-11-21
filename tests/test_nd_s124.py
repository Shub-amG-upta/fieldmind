"""M9-S124 scorer (bench/nd_s124.py) on synthetic rows with known outcomes."""
from bench import nd_s124 as S


def rows(recs):
    """recs: list of (prompt id, token-id list) in call order."""
    return [{"id": p, "call": i, "status": "ok", "latency_ms": 1.0,
             "tokens": [{"id": t, "logprob": -0.1, "top": {str(t): -0.1}} for t in toks]} for i, (p, toks) in enumerate(recs)]


W = [("w", [9]), ("w", [9])]          # the 2 set-aside calls


def test_first_occurrence_odd_is_separated():
    r = rows(W + [("a", [5]), ("b", [1]), ("a", [1]), ("b", [1]), ("a", [1])])     # a's first call differs, later agree
    s = S.file_score(r)
    assert s["odd"] == 1 and s["odd_first_occurrence"] == 1 and s["odd_not_first"] == 0
    r2 = rows(W + [("a", [1]), ("a", [1]), ("a", [5]), ("a", [1])])               # a later call differs
    assert S.file_score(r2)["odd_not_first"] == 1


def test_readings():
    hold = S.file_score(rows(W + [("a", [1])] * 200))
    vary = S.file_score(rows(W + [("a", [1]), ("a", [2])] * 100))
    r = S.reading({"D1": [hold], "D2": [vary, vary], "F2": [hold, hold]})
    assert r["a_two_vs_one"]["reading"] == "two processes raise the variation" and r["a_two_vs_one"]["p_one_sided"] < 1e-6
    assert r["b_fix"]["reading"] == "the fix holds with two processes"
    r = S.reading({"D1": [vary], "D2": [vary, hold], "F2": [hold, vary]})
    assert r["a_two_vs_one"]["reading"] == "no difference" and r["b_fix"]["reading"] == "the fix breaks with two processes"

"""bench.nd_reference (M9-50): reference records, position-wise logprob deltas, first divergence and the reading."""
from __future__ import annotations

from bench import nd_reference as R


def tok(i, lp):
    return {"id": i, "logprob": lp, "top": {}}


def row(pid, toks, reply="x"):
    return {"id": pid, "status": "ok", "tokens": toks, "reply": reply}


def test_compare_stops_at_the_first_differing_token_and_skips_nulls():
    a = [tok(1, -0.1), tok(31, None), tok(2, -0.5), tok(3, -1.0)]
    b = [tok(1, -0.3), tok(31, None), tok(2, -0.5), tok(4, -2.0)]
    c = R.compare(a, b)
    assert c["first_diff"] == 3 and not c["same"] and c["nulls"] == 1
    assert [round(x, 6) for x in c["deltas"]] == [0.2, 0.0]
    assert R.compare(a, a)["same"] and R.compare(a, a)["deltas"] == [0.0, 0.0, 0.0]


def test_reference_is_the_most_common_record_after_the_warmup():
    good, odd = [tok(1, -0.1)], [tok(1, -0.2)]
    rows = [row("p", odd), row("p", odd)] + [row("p", good)] * 3 + [row("p", odd)]
    assert R.references(rows)["p"]["tokens"] == good


def test_reading_compares_the_6_thread_drift_with_the_backend_gap():
    ref3 = [tok(1, -0.10), tok(2, -0.20)]
    cpu = [tok(1, -0.15), tok(2, -0.25)]                     # backend gap 0.05 per position
    small = [tok(1, -0.11), tok(2, -0.21)]                   # drift 0.01
    large = [tok(1, -0.40), tok(2, -0.60)]                   # drift 0.30 / 0.40
    n3 = [row("p", ref3)] * 5
    c = [row("p", cpu)] * 5
    assert R.analyse(c, n3, [row("p", small)] * 5)["reading"] == "within the backend gap"
    res = R.analyse(c, n3, [row("p", large)] * 5)
    assert res["reading"] == "larger than the backend gap"
    assert res["n6_vs_n3_reference"]["calls_differing_tokens"] == 3      # 5 calls, first 2 set aside
    assert res["n3_reference_vs_cpu_reference"]["prompts_differing_tokens"] == 1

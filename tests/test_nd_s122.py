"""M9-S122 (bench/nd_hazard/s122.py): sources, the AUC reading P5, and the v2 change probability, on known inputs."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bench", "nd_hazard"))
import s122 as S  # noqa: E402


def test_sources_join_32_in_file_order():
    doc = {"requests": [{"id": i, "prompt": f"q{i}"} for i in range(70)]}
    out = S.sources(doc)["requests"]
    assert len(out) == 2 and out[0]["from_ids"] == list(range(32)) and out[1]["from_ids"][0] == 32
    assert out[0]["prompt"].startswith("q0\n\nq1\n\n")


def test_auc_exact_and_none():
    assert S.auc([0.9, 0.1, 0.5], [1, 0, 0]) == 1.0
    assert S.auc([0.2, 0.2], [1, 0]) == 0.5
    assert S.auc([0.3], [1]) is None


def _rows(pid, n, recs, session="LA"):
    return [{"id": pid, "length": n, "session": session, "rep": i, "status": "ok",
             "tokens": [{"id": t, "logprob": -0.1, "top": {str(t): -0.1, "999": -3.0}} for t in r]} for i, r in enumerate(recs)]


def test_p5_reads_which_prompts_change():
    # two prompts at one length: 'a' varies (first 2 calls of the session set aside), 'b' never does
    rows = (_rows("a", 480, [[1], [1], [1], [2], [1], [2]]) + _rows("b", 480, [[5], [5], [5], [5], [5], [5]]))
    good = {"per_prompt": {"a": {"p": 0.4, "length": 480}, "b": {"p": 0.01, "length": 480}}}
    bad = {"per_prompt": {"a": {"p": 0.01, "length": 480}, "b": {"p": 0.4, "length": 480}}}
    assert abs(S.auc_within(good, rows)["mean"] - 16 / 17) < 1e-12   # 4 changed pairs of a; 2 unchanged of a (ties), 15 of b
    assert abs(S.auc_within(bad, rows)["mean"] - 1 / 17) < 1e-12
    prm = {"baseline_constant": 0.1, "baseline_lookup": {str(n): 0.1 for n in S.LENGTHS}}
    assert S.score(prm, good, rows)["P5_which"] == "pass" and S.score(prm, bad, rows)["P5_which"] == "fail"


def test_p_change_rises_with_garbage_and_smaller_gaps():
    th = [-6.0, 1.0, -3.5, 0.1, 0.3, 1.0]
    clean = S.p_change({"theta": th, "garbage": None}, 1000, [1.0, 1.0])
    tie = S.p_change({"theta": th, "garbage": None}, 1000, [0.01, 1.0])
    garb = S.p_change({"theta": th, "garbage": [-2.0, 0.0]}, 1000, [1.0, 1.0])
    assert tie > clean and garb > clean
    assert abs(garb - (1 - (1 - 1 / (1 + np.exp(2.0))) ** 2 * (1 - clean))) < 1e-12

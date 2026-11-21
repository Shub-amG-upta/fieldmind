"""M9-S116 scoring and prediction (bench/nd_hazard/s116.py), on synthetic rows whose outcomes are known by construction."""
import json
import math
import os
import sys

import pytest

pytest.importorskip("scipy")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bench", "nd_hazard"))
import s116  # noqa: E402

PRM = {"pi": [-6.0, 0.9], "t": [-4.0, 0.35, 0.15, math.log(1.5)], "garbage": None,
       "baseline_constant": 0.5, "baseline_lookup": {str(n): 0.5 for n in s116.LENGTHS}}


def tok(i, gap=0.5):
    return {"id": i, "logprob": -0.1, "top": {str(i): -0.1, "x": -0.1 - gap}}


def call(pid, n, sess, rep, ids, gap=0.5, reply="r"):
    return {"id": pid, "length": n, "session": sess, "rep": rep, "status": "ok", "reply": reply,
            "tokens": [tok(i, gap) for i in ids]}


def session(sess, prompts, reps, differ):
    """prompts: {pid: n}; differ(pid, rep) -> True if that call's tokens differ from the prompt's usual record."""
    rows = []
    for rep in range(reps):
        for pid, n in prompts.items():
            rows.append(call(pid, n, sess, rep, [1, 2, 9] if differ(pid, rep) else [1, 2, 3]))
    return rows


def test_sources_join_six_prompts_in_file_order():
    doc = {"requests": [{"id": i, "prompt": f"p{i}"} for i in range(14)]}
    out = s116.sources(doc)["requests"]
    assert [r["from_ids"] for r in out] == [list(range(0, 6)), list(range(6, 12))]
    assert out[1]["prompt"] == "\n\n".join(f"p{i}" for i in range(6, 12))


def test_pairs_set_the_sessions_first_two_rows_aside_and_count_differences():
    # 1 prompt, 4 calls; the first call differs, and it is one of the 2 set-aside rows -> no differing pair remains
    rows = [call("a", 480, "S", r, [1, 9] if r == 0 else [1, 2]) for r in range(4)]
    assert [d for _, _, d in s116.pairs(rows)] == [0]          # rows 3 and 4 only
    rows = [call("a", 480, "S", r, [1, 9] if r == 3 else [1, 2]) for r in range(5)]
    assert sorted(d for _, _, d in s116.pairs(rows)) == [0, 1, 1]  # calls 3,4,5: (3,4) same, (3,5) (4,5) differ


def test_prediction_rises_as_gaps_shrink_and_with_length_and_garbage():
    small = s116.p_change(PRM, 2500, [0.01])
    big = s116.p_change(PRM, 2500, [1.0])
    assert small > 10 * big
    assert s116.p_change(PRM, 2500, [0.05]) > s116.p_change(PRM, 480, [0.05]) > 0
    assert s116.p_change(PRM, 2500, [0.05] * 16) > s116.p_change(PRM, 2500, [0.05])
    g = dict(PRM, garbage=[-3.0, 0.0])                            # gamma = 0.047 per run
    p0 = s116.p_change(PRM, 480, [1.0])                          # noise term alone
    assert s116.p_change(g, 480, [1.0]) == pytest.approx(1 - (1 - 1 / (1 + math.exp(3))) ** 2 * (1 - p0), abs=1e-9)


def test_reference_prefers_rep1_then_rep0_and_skips_garbage():
    r0, r1 = call("a", 480, "R", 0, [1]), call("a", 480, "R", 1, [1])
    assert s116.reference([r0, r1]) is r1
    r1g = dict(r1, reply="@@@@")
    assert s116.reference([r0, r1g]) is r0
    r0g = dict(r0, tokens=[{"id": 1, "logprob": float("nan"), "top": {}}])
    assert s116.reference([r0g, r1g]) is None
    pred = s116.predict(PRM, [r0g, r1g, call("b", 480, "R", 1, [1])])
    assert pred["excluded"] == ["a"] and list(pred["per_prompt"]) == ["b"]


def _arm(rate_pattern, pred_p):
    prompts = {f"T{n}_s{k}": n for n in s116.LENGTHS for k in range(8)}
    rows = session("LA", prompts, 5, rate_pattern) + session("LB", prompts, 5, rate_pattern)
    pred = {"per_prompt": {pid: {"length": n, "p": pred_p(pid)} for pid, n in prompts.items()}}
    return s116.score(PRM, pred, rows)


def test_score_passes_when_the_prediction_matches_and_fails_when_it_is_far_off():
    # every prompt: rep 4 differs -> per session 4 of the 10 kept pairs differ (except the 2 set-aside rows' prompts)
    differ = lambda pid, rep: rep == 4                                    # noqa: E731
    good = _arm(differ, lambda pid: 0.4)
    assert abs(good["obs"] - 0.4) < 0.01 and good["P1_rate"] == "pass" and good["P2_shape"] == "pass"
    far = _arm(differ, lambda pid: 0.1)
    assert far["P1_rate"] == "fail" and far["P2_shape"] == "fail"
    # the law beats both baselines (0.5) only when it is closer than they are
    assert good["P3_skill"] == "pass" and _arm(differ, lambda pid: 0.95)["P3_skill"] == "fail"


def test_reading_orders_arms_and_headline():
    a = {"pred": 0.2, "obs": 0.25, "P1_rate": "pass"}
    b = {"pred": 0.05, "obs": 0.04, "P1_rate": "fail"}
    r = s116.reading({"D": a, "T3": b})
    assert r["P4_order"] == "pass" and r["headline"].startswith("partly")
    r = s116.reading({"D": a, "T3": dict(b, obs=0.3)})
    assert r["P4_order"] == "fail"


def test_cli_predict_writes_hashes_and_time(tmp_path):
    p = tmp_path / "params.json"; p.write_text(json.dumps({"settings": {"x": PRM}}))
    ref = tmp_path / "R.jsonl"; ref.write_text(json.dumps(call("b", 480, "R", 1, [1])) + "\n")
    out = tmp_path / "pred.json"
    s116.main(["predict", str(p), "x", str(ref), "--out", str(out)])
    d = json.loads(out.read_text())
    assert d["params_sha256"] == s116.sha(str(p)) and d["ref_sha256"] == s116.sha(str(ref)) and d["written_laptop_time"]

"""bench.nd_length_sweep (M9-S38): request building, pass order and the pre-registered trend reading, with fakes."""
from __future__ import annotations

import json

import pytest

from bench import nd_length_sweep as L


def fake_post(n_tokens=2700):
    def post(url, path, payload, timeout=120.0):
        if path == "/apply-template":
            return {"prompt": "<t>" + payload["messages"][0]["content"]}
        return {"tokens": list(range(n_tokens))}
    return post


def test_prepare_refuses_sources_shorter_than_the_longest_length():
    doc = {"requests": [{"id": i, "prompt": f"p{i}"} for i in range(3)]}
    assert [s["n_tokens"] for s in L.prepare(doc, "u", post=fake_post())["sources"]] == [2700] * 3
    with pytest.raises(ValueError):
        L.prepare(doc, "u", post=fake_post(n_tokens=2499))


def test_run_cuts_to_each_length_in_pass_order(tmp_path):
    prep = {"sources": [{"source": 0, "ids": list(range(3000))}]}
    seen = []

    def caller(url, ids):
        seen.append(len(ids))
        return {"status": "ok", "tokens": [{"id": 1, "logprob": -0.1, "top": {}}]}
    L.run(prep, "u", "LB", "B", 1, str(tmp_path / "b.jsonl"), "m", "b", caller=caller)
    assert seen == L.LENGTHS[::-1]
    assert json.loads((tmp_path / "b.jsonl").read_text().splitlines()[0])["length"] == L.LENGTHS[-1]


def synth(session, share_of, reps=5, n_pos=10):
    rows, k = [], 0
    for rep in range(reps):
        for T in L.LENGTHS:
            for s in range(2):
                same = round(share_of(T) * n_pos)
                rows.append({"id": f"T{T}_s{s}", "length": T, "session": session, "rep": rep, "status": "ok", "_order": k,
                             "tokens": [{"id": 7, "logprob": -1.0 if p < same else -1.0 - 0.001 * (rep + 1), "top": {}}
                                        for p in range(n_pos)]})
                k += 1
    return rows


def test_trend_readings():
    up = lambda T: min(1.0, T / 2500)                                                 # noqa: E731
    down = lambda T: max(0.0, 1 - T / 2500)                                           # noqa: E731
    flat = lambda T: 0.5                                                              # noqa: E731
    assert L.analyse(synth("LA", up) + synth("LB", up))["reading"] == "longer prompts are more repeatable"
    assert L.analyse(synth("LA", down) + synth("LB", down))["reading"] == "longer prompts are less repeatable"
    assert L.analyse(synth("LA", flat) + synth("LB", flat))["reading"] == "incomplete"   # constant share: no tau
    assert L.analyse(synth("LA", up) + synth("LB", down))["reading"] == "undetermined"
    assert L.analyse(synth("LA", up))["reading"] == "incomplete"


def test_no_trend_needs_small_tau_in_both_passes():
    # a share that goes up then down across length: tau near zero
    hump = lambda T: 1.0 - abs(T - 700) / 2500                                        # noqa: E731
    a = L.analyse(synth("LA", hump) + synth("LB", hump))
    t = a["passes"]["LA"]["tau_length_share"]
    assert abs(t) < 0.20 and a["reading"] == "no length trend"


def test_a_moderate_trend_reads_as_a_trend_at_the_registered_bar():
    by_len = dict(zip(sorted(L.LENGTHS), [0.1, 0.3, 0.2, 0.5, 0.4, 0.6, 0.3, 0.7, 0.8, 0.5, 0.9, 1.0]))
    a = L.analyse(synth("LA", by_len.get) + synth("LB", by_len.get))
    t = a["passes"]["LA"]["tau_length_share"]
    assert 0.40 <= t < 0.95 and a["reading"] == "longer prompts are more repeatable"


def test_the_first_two_calls_of_a_session_are_set_aside():
    rows = synth("LA", lambda T: 1.0) + synth("LB", lambda T: 1.0)
    first = L.LENGTHS[0]
    for r in rows:
        if r["session"] == "LA" and r["_order"] < 2:
            r["tokens"] = [t | {"logprob": -5.0} for t in r["tokens"]]
    assert L.analyse(rows)["passes"]["LA"]["share_by_length"][str(first)] == 1.0

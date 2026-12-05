"""bench.nd_shape_run (task #3 part 2): request building, pass order and the pre-registered reading, with fakes."""
from __future__ import annotations

import json
import os

import pytest

from bench import nd_shape as S
from bench import nd_shape_run as R


def fake_post(n_tokens=900):
    calls = []

    def post(url, path, payload, timeout=120.0):
        calls.append((path, payload))
        if path == "/apply-template":
            return {"prompt": "<tmpl>" + payload["messages"][0]["content"]}
        if path == "/tokenize":
            return {"tokens": list(range(n_tokens))}
        raise AssertionError(path)
    return post, calls


def test_prepare_uses_the_servers_template_and_tokenizer_and_refuses_short_sources():
    post, calls = fake_post()
    doc = {"requests": [{"id": i, "prompt": f"p{i}"} for i in range(6)]}
    prep = R.prepare(doc, "u", post=post, expected={})
    assert [s["source"] for s in prep["sources"]] == [0, 1, 2, 3] and prep["sources"][0]["n_tokens"] == 900
    assert calls[0] == ("/apply-template", {"messages": [{"role": "user", "content": "p0"}]})
    assert calls[1] == ("/tokenize", {"content": "<tmpl>p0", "add_special": True})
    with pytest.raises(ValueError):
        R.prepare(doc, "u", post=fake_post(n_tokens=200)[0], expected={})
    with pytest.raises(ValueError, match="differ"):
        R.prepare(doc, "u", post=fake_post(n_tokens=723)[0])          # default: the chat endpoint's 722 for source 0


def test_body_sends_token_ids_greedy_without_cache():
    b = R.body([1, 2, 3])
    assert b["prompt"] == [1, 2, 3] and b["temperature"] == 0.0 and b["cache_prompt"] is False
    assert b["n_probs"] == 20 and b["n_predict"] == R.N_PREDICT


def test_run_cuts_each_source_to_the_length_and_pass_b_is_reversed(tmp_path):
    prep = {"sources": [{"source": s, "ids": list(range(1000 * s, 1000 * s + 300))} for s in (0, 1)]}
    seen = []

    def caller(url, ids):
        seen.append(len(ids))
        return {"status": "ok", "tokens": [{"id": 1, "logprob": -0.5, "top": {}}]}
    R.run(prep, "u", "SB", "B", 1, str(tmp_path / "b.jsonl"), "m", "b", caller=caller)
    assert seen[::2] == list(R.LENGTHS)[::-1] and seen[0] == seen[1]
    rows = [json.loads(x) for x in (tmp_path / "b.jsonl").read_text().splitlines()]
    assert rows[0]["id"] == f"T{list(R.LENGTHS)[-1]}_s0" and rows[1]["id"] == f"T{list(R.LENGTHS)[-1]}_s1"


def synth(session, share_of, reps=5, n_pos=10):
    """Rows whose per-length bit-identical share is share_of(T): the first round(share*n_pos) positions identical
    across calls, the rest with a call-dependent logprob."""
    rows, k = [], 0
    for rep in range(reps):
        for T in R.LENGTHS:
            for s in range(2):
                same = round(share_of(T) * n_pos)
                toks = [{"id": 7, "logprob": -1.0 if p < same else -1.0 - 0.001 * (rep + 1), "top": {}}
                        for p in range(n_pos)]
                rows.append({"id": f"T{T}_s{s}", "length": T, "session": session, "rep": rep, "status": "ok",
                             "tokens": toks, "_order": k})
                k += 1
    return rows


def test_reading_supported_contradicted_uninformative():
    up = lambda T: min(1.0, 0.3 + R.LENGTHS[T] / 60)                              # noqa: E731  share rises with lead
    down = lambda T: max(0.0, 0.95 - R.LENGTHS[T] / 60)                           # noqa: E731
    a = R.analyse(synth("SA", up) + synth("SB", up))
    assert a["reading"] == "supported" and a["passes"]["SA"]["tau_lead_share"] > 0.9
    assert R.analyse(synth("SA", down) + synth("SB", down))["reading"] == "contradicted"
    assert R.analyse(synth("SA", lambda T: 1.0) + synth("SB", up))["reading"] == "uninformative"
    assert R.analyse(synth("SA", up) + synth("SB", down))["reading"] == "undetermined"
    assert R.analyse(synth("SA", up))["reading"] == "incomplete"


def test_the_first_two_calls_of_a_session_are_set_aside():
    rows = synth("SA", lambda T: 1.0) + synth("SB", lambda T: 1.0)
    first = list(R.LENGTHS)[0]
    for r in rows:                                     # make only the first 2 calls of SA differ
        if r["session"] == "SA" and r["_order"] < 2:
            r["tokens"] = [t | {"logprob": -5.0} for t in r["tokens"]]
    assert R.analyse(rows)["passes"]["SA"]["share_by_length"][str(first)] == 1.0


@pytest.mark.skipif(not os.environ.get("ND_SHAPE_PROBE"), reason="set ND_SHAPE_PROBE to the compiled solver")
def test_the_registered_leads_are_the_predictors_output():
    solve = S.Solver(os.environ["ND_SHAPE_PROBE"])
    assert {T: S.min_lead(T, "llama3b", 5, solve)["lead"] for T in R.LENGTHS} == R.LENGTHS


def test_prepare_accepts_exactly_the_chat_endpoints_token_counts():
    counts = {f"<tmpl>p{i}": n for i, n in {0: 722, 1: 733, 2: 726, 3: 737}.items()}

    def post(url, path, payload, timeout=120.0):
        if path == "/apply-template":
            return {"prompt": "<tmpl>" + payload["messages"][0]["content"]}
        return {"tokens": list(range(counts[payload["content"]]))}
    doc = {"requests": [{"id": i, "prompt": f"p{i}"} for i in range(4)]}
    assert [s["n_tokens"] for s in R.prepare(doc, "u", post=post)["sources"]] == [722, 733, 726, 737]

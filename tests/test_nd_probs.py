"""bench.nd_probs: request body, response parsing and margin analysis, checked on outcomes."""
from __future__ import annotations

from bench import nd_probs


def _tok(i, lp, top):
    return {"id": i, "logprob": lp, "top_logprobs": [{"id": k, "token": str(k), "logprob": v} for k, v in top.items()]}


def _resp(toks, text="x"):
    return {"choices": [{"message": {"content": text}, "logprobs": {"content": toks}}]}


def test_body_is_the_replay_body_plus_probabilities():
    b = nd_probs.body({"prompt": "p", "max_tokens": 60, "grammar": "root ::= \"a\""})
    assert b["messages"] == [{"role": "user", "content": "p"}]
    assert (b["temperature"], b["seed"], b["cache_prompt"], b["stream"]) == (0.0, 0, False, False)
    assert b["logprobs"] is True and b["top_logprobs"] == nd_probs.TOP_K
    assert b["grammar"] == "root ::= \"a\""
    assert "grammar" not in nd_probs.body({"prompt": "p", "max_tokens": 4, "grammar": None})


def test_tokens_of_reads_the_pinned_server_format():
    t = nd_probs.tokens_of(_resp([_tok(5, -0.1, {5: -0.1, 7: -2.4})]))
    assert t == [{"id": 5, "logprob": -0.1, "top": {5: -0.1, 7: -2.4}}]
    assert nd_probs.tokens_of({"choices": [{"message": {"content": "x"}}]}) == []


def _row(i, toks, rep, session="s1", model="m.gguf", lane="npu"):
    return {"id": i, "lane": lane, "model": model, "build": "b", "session": session, "rep": rep,
            "status": "ok", "reply": "r", "tokens": nd_probs.tokens_of(_resp(toks))}


def test_split_margin_is_read_where_two_replies_part():
    same = _tok(1, -0.01, {1: -0.01, 9: -5.0})
    # position 1: run A picks 2 (gap to 3 is 0.05), run B picks 3 (gap to 2 is 0.03)
    last = _tok(4, -0.2, {4: -0.2, 8: -1.9, 11: -6.0})      # the margin is to the BEST other (8)
    a = [same, _tok(2, -0.70, {2: -0.70, 3: -0.75}), last]
    b = [same, _tok(3, -0.71, {3: -0.71, 2: -0.74}), last]
    s = nd_probs.analyse([_row(0, a, 0), _row(0, a, 1), _row(0, b, 2)])["m.gguf@npu@b"]
    assert (s["pairs"], s["pairs_differ"]) == (3, 2)
    assert s["split_token_index_median"] == 1
    assert s["split_margins_read"] == 4                      # 2 differing pairs x 2 calls
    assert abs(s["split_margin_median"] - 0.04) < 1e-9        # margins 0.05, 0.03, 0.05, 0.03
    assert s["split_margin_bands"]["<0.1"] == 1.0
    # baseline: every position of every reply; position 0 margin 4.99, position 1 0.05/0.03, position 2 1.7
    assert s["baseline_positions"] == 9
    assert abs(s["baseline_margin_median"] - 1.7) < 1e-9


def test_unlisted_split_tokens_are_not_read_and_prefixes_are_counted_differ():
    a = [_tok(1, -0.1, {1: -0.1, 2: -3.0}), _tok(5, -0.1, {5: -0.1})]
    b = [_tok(1, -0.1, {1: -0.1, 2: -3.0}), _tok(6, -0.1, {6: -0.1})]      # 5 and 6 never co-listed
    c = [_tok(1, -0.1, {1: -0.1, 2: -3.0})]                                # prefix of a
    s = nd_probs.analyse([_row(0, a, 0), _row(0, b, 1), _row(0, c, 2)])["m.gguf@npu@b"]
    assert s["pairs_differ"] == 3
    assert s["split_margins_read"] == 0 and s["split_margin_median"] is None


def test_run_writes_one_row_per_call(tmp_path):
    doc = {"requests": [{"id": 0, "prompt": "p", "max_tokens": 4, "grammar": None},
                        {"id": 1, "prompt": "q", "max_tokens": 4, "grammar": None}]}
    seen = []

    def fake(url, req):
        seen.append(req["id"])
        return {"status": "ok", "reply": "a", "tokens": [], "latency_ms": 1.0}
    out = tmp_path / "o.jsonl"
    counts = nd_probs.run(doc, "u", "npu", "m.gguf", "b", "s1", 3, str(out), caller=fake)
    assert counts == {"ok": 6} and seen == [0, 1] * 3
    assert len(out.read_text().splitlines()) == 6


def test_analysis_survives_the_json_file_round_trip(tmp_path):
    """Rows are read back from JSONL: the int keys of `top` come back as strings."""
    import json
    same = _tok(1, -0.01, {1: -0.01, 9: -5.0})
    a = [same, _tok(2, -0.70, {2: -0.70, 3: -0.75})]
    b = [same, _tok(3, -0.71, {3: -0.71, 2: -0.74})]
    rows = [json.loads(json.dumps(r)) for r in (_row(0, a, 0), _row(0, b, 1))]
    s = nd_probs.analyse(rows)["m.gguf@npu@b"]
    assert s["split_margins_read"] == 2
    assert abs(s["split_margin_median"] - 0.04) < 1e-9
    assert abs(s["baseline_margin_median"] - (0.05 + 4.99) / 2) < 1e-9   # sorted 0.03, 0.05, 4.99, 4.99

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


def test_jitter_and_far_off_calls():
    def call(first, second, third_id, after):
        # 0: jitter (one call 13 nats off)  1: tiny nonzero spread  2: bit-identical
        # 3: one call picks another token -> prefixes part here  4: identical again, must not be read
        return [_tok(1, first, {1: first, 2: first - 3}), _tok(5, second, {5: second, 6: second - 3}),
                _tok(7, -0.2, {7: -0.2, 8: -3.2}), _tok(third_id, -0.5, {9: -0.5, 4: -0.6}),
                _tok(3, after, {3: after, 2: after - 3})]
    rows = [_row(0, call(-0.030, -0.1000, 9, -0.7), 0), _row(0, call(-0.031, -0.1000, 9, -0.7), 1),
            _row(0, call(-13.0, -0.1000, 9, -0.7), 2), _row(0, call(-0.030, -0.1005, 4, -0.7), 3)]
    s = nd_probs.analyse(rows)["m.gguf@npu@b"]
    j = s["jitter"]
    assert j["identical_prefix_positions"] == 3          # positions 0, 1, 2; not 4 after the split at 3
    assert abs(j["share_bit_identical"] - 0.3333) < 1e-9  # only position 2
    assert abs(j["spread_median_when_nonzero"] - (12.97 + 0.0005) / 2) < 1e-9
    assert s["far_off_calls"] == [(0, "s1", 2, -13.0)]   # only the call 13 nats from the median


def test_jitter_skips_null_logprob_positions_and_counts_them():
    """M9-46: a NaN logprob comes back as null ("@" garbage); the position is skipped and counted, not a crash."""
    from bench.nd_probs import jitter
    t = lambda i, lp: {"id": i, "logprob": lp, "top": {}}
    runs = [{"tokens": [t(5, -0.5), t(31, None), t(7, -0.2)]}, {"tokens": [t(5, -0.5), t(31, None), t(7, -0.3)]}]
    j = jitter({"r": runs})
    assert j["null_logprob_positions_skipped"] == 1
    assert j["identical_prefix_positions"] == 2 and j["share_bit_identical"] == 0.5


def test_date_pin_is_off_by_default_and_on_when_set(monkeypatch, tmp_path):
    """3.3: no ND_DATE_STRING -> the body and rows are exactly as before; set -> the request pins the
    template's date and every row records it."""
    req = {"id": 0, "prompt": "p", "max_tokens": 4, "grammar": None}
    monkeypatch.delenv(nd_probs.DATE_ENV, raising=False)
    assert "chat_template_kwargs" not in nd_probs.body(req)
    out = tmp_path / "a.jsonl"
    nd_probs.run({"requests": [req]}, "u", "npu", "m", "b", "s1", 1, str(out),
                 caller=lambda url, r: {"status": "ok", "reply": "x", "tokens": [], "latency_ms": 1.0})
    import json as _json
    assert "date_string" not in _json.loads(out.read_text())
    monkeypatch.setenv(nd_probs.DATE_ENV, "26 Jul 2024")
    assert nd_probs.body(req)["chat_template_kwargs"] == {"date_string": "26 Jul 2024"}
    out2 = tmp_path / "b.jsonl"
    nd_probs.run({"requests": [req]}, "u", "npu", "m", "b", "s1", 1, str(out2),
                 caller=lambda url, r: {"status": "ok", "reply": "x", "tokens": [], "latency_ms": 1.0})
    assert _json.loads(out2.read_text())["date_string"] == "26 Jul 2024"


def test_multi_turn_messages_are_sent_as_given_and_single_turn_unchanged():
    """7.5: a request's own messages list is sent unchanged; without one, the body is one user message, as before."""
    from bench.nd_probs import body
    one = body({"prompt": "p", "max_tokens": 5})
    assert one["messages"] == [{"role": "user", "content": "p"}]
    chat = [{"role": "user", "content": "p"}, {"role": "assistant", "content": "a"}, {"role": "user", "content": "q"}]
    assert body({"prompt": "p", "max_tokens": 5, "messages": chat})["messages"] == chat


def test_seeded_sampling_is_off_by_default_and_on_when_set(monkeypatch):
    """7.2: no ND_SAMPLING -> greedy (temperature 0, seed 0) as before; set -> that temperature and seed on every request."""
    import pytest
    from bench import nd_probs
    req = {"prompt": "p", "max_tokens": 5}
    monkeypatch.delenv("ND_SAMPLING", raising=False)
    b = nd_probs.body(req)
    assert (b["temperature"], b["seed"]) == (0.0, 0)
    monkeypatch.setenv("ND_SAMPLING", "0.8,42")
    b1, b2 = nd_probs.body(req), nd_probs.body(req)
    assert (b1["temperature"], b1["seed"]) == (0.8, 42) and b1 == b2
    monkeypatch.setenv("ND_SAMPLING", "0,42")
    with pytest.raises(SystemExit):
        nd_probs.body(req)


def test_prompt_cache_is_off_by_default_and_on_only_for_1(monkeypatch):
    """7.4: no ND_CACHE_PROMPT (or 0) -> cache_prompt false as before; 1 -> true; anything else stops."""
    import pytest
    from bench import nd_probs
    req = {"prompt": "p", "max_tokens": 5}
    monkeypatch.delenv("ND_CACHE_PROMPT", raising=False)
    assert nd_probs.body(req)["cache_prompt"] is False
    monkeypatch.setenv("ND_CACHE_PROMPT", "0")
    assert nd_probs.body(req)["cache_prompt"] is False
    monkeypatch.setenv("ND_CACHE_PROMPT", "1")
    b = nd_probs.body(req)
    assert b["cache_prompt"] is True and b["temperature"] == 0.0
    monkeypatch.setenv("ND_CACHE_PROMPT", "yes")
    with pytest.raises(SystemExit):
        nd_probs.body(req)


def test_slot_erase_off_by_default_and_called_after_every_call_when_on(monkeypatch, tmp_path):
    """2.7: no ND_ERASE_SLOT -> no erase and rows unchanged; 1 -> erase after every call, recorded per row; other values stop."""
    import json, pytest
    from bench import nd_probs
    calls = []
    monkeypatch.setattr(nd_probs, "erase", lambda url: calls.append(url) or True)
    doc = {"requests": [{"id": 0, "prompt": "p", "max_tokens": 2}, {"id": 1, "prompt": "q", "max_tokens": 2}]}
    fake = lambda url, req: {"status": "ok", "reply": "x", "tokens": [], "latency_ms": 1.0}
    monkeypatch.delenv("ND_ERASE_SLOT", raising=False)
    out = tmp_path / "a.jsonl"
    nd_probs.run(doc, "http://h", "npu", "m", "b", "s", 2, str(out), caller=fake)
    assert calls == [] and all("slot_erased" not in json.loads(l) for l in open(out))
    monkeypatch.setenv("ND_ERASE_SLOT", "1")
    out2 = tmp_path / "b.jsonl"
    nd_probs.run(doc, "http://h", "npu", "m", "b", "s", 2, str(out2), caller=fake)
    assert len(calls) == 4 and all(json.loads(l)["slot_erased"] is True for l in open(out2))
    monkeypatch.setenv("ND_ERASE_SLOT", "yes")
    with pytest.raises(SystemExit):
        nd_probs.erase_slot()


def test_per_request_sampling_overrides_only_that_request(monkeypatch):
    """M9-S229: a request's own "sampling" dict sets its decoding settings; others stay greedy; unknown keys stop."""
    import pytest
    from bench import nd_probs
    monkeypatch.delenv("ND_SAMPLING", raising=False)
    plain = nd_probs.body({"prompt": "p", "max_tokens": 5})
    assert (plain["temperature"], plain["seed"]) == (0.0, 0) and "top_k" not in plain
    s = {"temperature": 0.8, "seed": 42, "top_k": 0, "top_p": 1.0, "min_p": 0.0}
    b = nd_probs.body({"prompt": "p", "max_tokens": 5, "sampling": s})
    assert {k: b[k] for k in s} == s
    with pytest.raises(SystemExit):
        nd_probs.body({"prompt": "p", "max_tokens": 5, "sampling": {"temp": 1}})

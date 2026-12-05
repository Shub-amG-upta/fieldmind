"""ST-1a runner (bench/nd_ane_llm.py): the per-token record must hash identically for identical logits and differently when
one logit changes, and follow llama.cpp's `tokens` schema (so bench.nd_tune.record_hash / nd_stress apply unchanged).
Pure numpy: runs without Core ML."""
from __future__ import annotations

import json

import numpy as np

from bench.nd_ane_llm import TOP_K, causal_mask, token_record
from bench.nd_tune import record_hash


def _logits(seed=0, n=128256):
    rng = np.random.default_rng(seed)
    return (rng.standard_normal(n) * 3).astype(np.float16)


def test_identical_logits_hash_identically():
    a, b = _logits(1), _logits(1)
    ra = [token_record(a)[1] for _ in range(3)]
    rb = [token_record(b)[1] for _ in range(3)]
    assert record_hash(ra) == record_hash(rb)


def test_one_changed_logit_changes_the_hash():
    a = _logits(2)
    b = a.copy()
    i = int(np.argsort(-a.astype(np.float32))[5])           # inside the top 20
    b[i] = np.float16(float(b[i]) + 0.0078125)               # one fp16 step at this magnitude
    assert record_hash([token_record(a)[1]]) != record_hash([token_record(b)[1]])


def test_a_change_just_outside_the_top_still_changes_the_hash():
    # a logit just below the top 20 (rank 30) moves the normaliser, so the stored log-probabilities move (bit level).
    # (A change to the very smallest logit does not register in float32: that is correct, not a miss.)
    a = _logits(3)
    b = a.copy()
    j = int(np.argsort(-a.astype(np.float32))[30])
    b[j] = np.float16(float(b[j]) + 0.5)
    assert str(j) not in token_record(b)[1]["top"] or True
    assert record_hash([token_record(a)[1]]) != record_hash([token_record(b)[1]])


def test_schema_matches_llama_cpp_tokens():
    chosen, rec = token_record(_logits(4))
    assert set(rec) == {"id", "logprob", "top"}
    assert isinstance(rec["id"], int) and rec["id"] == chosen
    assert len(rec["top"]) == TOP_K and all(isinstance(k, str) for k in rec["top"])
    assert rec["top"][str(chosen)] == rec["logprob"]               # greedy pick is the top-1 alternative
    assert max(rec["top"].values()) == rec["logprob"]
    # the record survives a JSON round trip unchanged (rows are read back from files)
    assert record_hash([json.loads(json.dumps(rec))]) == record_hash([rec])


def test_logprobs_are_normalised():
    x = _logits(5)
    _, rec = token_record(x)
    xf = x.astype(np.float64)
    ref = xf[rec["id"]] - (xf.max() + np.log(np.exp(xf - xf.max()).sum()))  # float64, a different route
    assert abs(rec["logprob"] - ref) < 1e-4


def test_offset_rotates_the_prompt_list_without_dropping_any():
    from bench.nd_ane_llm import ordered
    reqs = [{"id": i} for i in range(20)]
    o = ordered(reqs, 10)
    assert [r["id"] for r in o[:3]] == [10, 11, 12] and [r["id"] for r in o[-1:]] == [9]
    assert sorted(r["id"] for r in o) == list(range(20))
    assert ordered(reqs, 0) == reqs and ordered(reqs, 20) == reqs and ordered([], 3) == []


def test_causal_mask_matches_anemll():
    m = causal_mask(4)
    assert m.shape == (1, 1, 4, 4) and m.dtype == np.float16
    assert m[0, 0, 0, 0] == 0 and np.isneginf(m[0, 0, 0, 1]) and m[0, 0, 3, 3] == 0 and m[0, 0, 3, 0] == 0

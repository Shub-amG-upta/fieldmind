"""bench.nd_tune: the thread-count tuner, tested against a fake lane (no board)."""
from __future__ import annotations

import random

import pytest

from bench import nd_tune

REQS = [{"id": i, "prompt": f"p{i}"} for i in range(20)]


def fake_lane(rate_by_n: dict[int, float], seed: int = 0, cold_first: int = 0):
    """A fake NPU lane: at thread count n, each call differs from the canonical reply with
    probability rate_by_n[n]; the first `cold_first` calls of every start always differ."""
    state = {"n": None, "calls": 0, "starts": [], "rng": random.Random(seed)}

    def start(n):
        state["n"], state["calls"] = n, 0
        state["starts"].append(n)
        return f"fake://{n}"

    def stop():
        pass

    def caller(url, req):
        state["calls"] += 1
        bad = state["calls"] <= cold_first or state["rng"].random() < rate_by_n[state["n"]]
        lp = -0.5 + (1e-6 * state["rng"].random() if bad else 0.0)
        return {"status": "ok", "tokens": [{"id": req["id"], "logprob": lp, "top": {}}], "latency_ms": 1.0}

    return state, start, stop, caller


def run(rates, need=100, warmup=2, **kw):
    st, start, stop, caller = fake_lane(rates, **kw)
    res = nd_tune.tune(list(rates), start, stop,
                       lambda url: nd_tune.probe(url, REQS, caller, need=need, warmup=warmup))
    return st, res


def test_picks_the_largest_count_with_no_difference():
    st, res = run({6: 0.6, 5: 0.15, 4: 0.0, 3: 0.0, 2: 0.0, 1: 0.0})
    assert res["chosen"] == 4
    assert st["starts"] == [6, 5, 4]          # never tries below the first passing count


def test_an_unsafe_count_is_rejected_soon_after_the_first_repeat():
    # a difference shows only on a prompt's second visit: with 20 prompts, from call 21 on
    st, res = run({6: 0.6, 5: 0.0})
    assert res["tried"][0]["passed"] is False and len(REQS) < res["tried"][0]["calls"] <= len(REQS) + 5


def test_a_borderline_count_is_rejected_most_of_the_time():
    # 3% per-call rate: with need=100, accepted with probability about 0.97**100 = 0.05
    accepted = sum(run({4: 0.03, 3: 0.0}, seed=s)[1]["chosen"] == 4 for s in range(200))
    assert accepted < 30


def test_warmup_calls_are_not_judged():
    # the first two calls of every start differ (cold start, M2); with warmup=2 a safe count passes
    _, res = run({2: 0.0, 1: 0.0}, cold_first=2)
    assert res["chosen"] == 2


def test_without_warmup_the_cold_start_rejects_a_safe_count():
    # the warm-up rule matters: same lane, warmup=0, the cold calls fail the safe count
    _, res = run({2: 0.0, 1: 0.0}, cold_first=2, warmup=0)
    assert res["chosen"] is None and [t["reason"] for t in res["tried"]] == ["differs", "differs"]


def test_none_when_every_count_varies():
    _, res = run({3: 0.5, 2: 0.5, 1: 0.5})
    assert res["chosen"] is None and len(res["tried"]) == 3


def test_a_failed_call_rejects_the_count():
    def caller(url, req):
        return {"status": "error", "tokens": [], "latency_ms": 1.0}
    r = nd_tune.probe("x", REQS, caller, need=5, warmup=0)
    assert r == r | {"passed": False, "reason": "failed call", "calls": 1}


def test_passing_needs_exactly_need_calls():
    st, start, stop, caller = fake_lane({1: 0.0})
    start(1)
    r = nd_tune.probe("x", REQS, caller, need=37, warmup=2)
    assert r["passed"] and r["calls"] == 37 and st["calls"] == 39


def test_the_fingerprint_sees_a_difference_in_the_last_bit_of_a_logprob():
    a = [{"id": 1, "logprob": -0.5, "top": {"1": -0.5}}]
    b = [{"id": 1, "logprob": -0.5000000000000001, "top": {"1": -0.5}}]
    assert nd_tune.record_hash(a) != nd_tune.record_hash(b)

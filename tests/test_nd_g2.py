"""M9-G2 scorer (bench.nd_g2): outcome tests on synthetic ANE rows. Each reading and validity rule must be reachable and fail when broken."""
from __future__ import annotations

from bench import nd_g2


def rows(n, odd_at=(), failed_at=(), model="3b"):
    out = []
    for i in range(n):
        pid = f"p{i % 20}"
        tok = [{"id": hash((model, pid)) % 1000, "logprob": -0.1}]
        r = {"id": pid, "session": "x", "call": i, "status": "ok", "tokens": tok, "runtime": "anemll-coreml", "latency_ms": 5000.0}
        if i in odd_at:
            r["tokens"] = [{"id": 7, "logprob": -0.2}]
        if i in failed_at:
            r |= {"status": "error", "tokens": []}
        out.append(r)
    return out


def full(**over):
    f = {k: rows(n, model="1b" if k in ("X4_3", "X4_4") else "3b") for k, n in nd_g2.WANT.items()}
    f.update(over)
    return f


def test_repeats_when_nothing_varies():
    r = nd_g2.read(full())
    assert r["reading"] == "the ANE repeats under four processes and a 3,000-call hot session"
    assert all(r["three_b_modal_equals_C_a"].values()) and r["upper_95_per_call"] < 0.001


def test_one_odd_call_is_a_variation():
    r = nd_g2.read(full(X4_2=rows(600, odd_at=(250,))))
    assert r["reading"] == "the ANE varies under X4_2"


def test_variation_named_in_every_arm_it_appears():
    r = nd_g2.read(full(LL=rows(3000, odd_at=(10, 2000)), X4_3=rows(600, odd_at=(5,), model="1b")))
    assert r["reading"] == "the ANE varies under LL, X4_3"


def test_invalid_when_a_file_is_short():
    r = nd_g2.read(full(LL=rows(2999)))
    assert r["validity"]["complete"] is False and r["reading"].startswith("no reading")


def test_invalid_when_a_file_mostly_fails():
    r = nd_g2.read(full(X4_1=rows(600, failed_at=range(0, 60))))
    assert r["validity"]["answered"] is False


def test_modal_record_compared_with_the_cool_reference():
    other = [dict(x, tokens=[{"id": 999, "logprob": -0.3}]) for x in rows(3000)]
    r = nd_g2.read(full(LL=other))
    assert r["three_b_modal_equals_C_a"]["LL"] is False and r["reading"].startswith("the ANE repeats")

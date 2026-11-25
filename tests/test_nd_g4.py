"""M9-G4 scorer (bench.nd_g4): outcome tests on synthetic ANE rows."""
from __future__ import annotations

from bench import nd_g4


def rows(n, odd_at=(), failed_at=(), salt="m"):
    out = []
    for i in range(n):
        pid = f"p{i % 20}"
        r = {"id": pid, "call": i, "status": "ok", "runtime": "anemll-coreml", "latency_ms": 5000.0,
             "tokens": [{"id": hash((salt, pid)) % 1000, "logprob": -0.1}]}
        if i in odd_at:
            r["tokens"] = [{"id": 7, "logprob": -0.2}]
        if i in failed_at:
            r |= {"status": "error", "tokens": []}
        out.append(r)
    return out


def full(lp=True, **over):
    f = {k: rows(n) for k, n in nd_g4.WANT.items() if lp or k != "LP"}
    f.update(over)
    return f


def test_all_repeat():
    r = nd_g4.read(full())
    assert r["reading"] == "the ANE repeats under every M9-G4 lever run" and set(r["verdicts"].values()) == {"repeats"}


def test_low_power_not_run_is_allowed_and_named():
    r = nd_g4.read(full(lp=False))
    assert all(r["validity"].values()) and r["verdicts"]["Low Power Mode"] == "not run"
    assert r["reading"] == "the ANE repeats under every M9-G4 lever run"


def test_one_odd_call_in_a_mixed_process_names_that_lever():
    r = nd_g4.read(full(MX_3=rows(600, odd_at=(300,))))
    assert r["verdicts"]["mixed ANE users"] == "varies" and r["reading"] == "the ANE changes its answers under: mixed ANE users"


def test_pause_lever_counts_the_companion_too():
    r = nd_g4.read(full(PS_c=rows(600, odd_at=(10,))))
    assert r["verdicts"]["pause and resume"] == "varies"


def test_placement_difference_between_hot_and_cool_is_reported():
    r = nd_g4.read(full(A_h=rows(600, salt="other")))
    assert r["between"]["placement: prompts whose answer differs hot vs cool"] == 20
    assert "answers differ between conditions on 20 prompts" in r["verdicts"]["placement (ALL)"]
    assert "placement (ALL)" in r["reading"]


def test_low_power_difference_is_reported():
    r = nd_g4.read(full(LP=rows(300, salt="lp")))
    assert "answers differ between conditions" in r["verdicts"]["Low Power Mode"]


def test_short_file_is_invalid():
    r = nd_g4.read(full(SL=rows(599)))
    assert r["validity"]["complete"] is False and r["reading"].startswith("no reading")


def test_failures_make_it_invalid():
    assert nd_g4.read(full(PS=rows(600, failed_at=range(60))))["validity"]["answered"] is False

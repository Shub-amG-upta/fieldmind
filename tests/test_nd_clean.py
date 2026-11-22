"""bench/nd_clean.py on synthetic rows: clean share against a fix reference, recurring off-records, the mode proxy."""
import pytest

from bench import nd_clean as S


def row(pid, lp):
    return {"id": pid, "status": "ok", "tokens": [{"id": 1, "logprob": lp}]}


WARM = [row("w", 0.0), row("w", 0.0)]


def test_clean_share_and_unique_off_records():
    fix = WARM + [row("a", -0.5), row("b", -0.7)] * 3
    ref = S.reference([fix])
    # prompt a: 3 clean, 2 corrupted (different); prompt b: 1 clean, 2 corrupted that repeat each other
    d = WARM + [row("a", -0.5)] * 3 + [row("a", -0.5001), row("a", -0.5002)] + [row("b", -0.7), row("b", -0.71), row("b", -0.71)]
    s = S.signature(d, ref)
    assert s["clean"] == 4 and s["off"] == 4 and s["clean_share"] == 0.5
    assert s["off_recurring_calls"] == 2          # the two identical b records
    assert s["modal_is_ref"] == 1                 # a's mode is the reference; b's mode (-0.71, twice) is not


def test_reference_must_not_vary():
    with pytest.raises(ValueError):
        S.reference([WARM + [row("a", -0.5), row("a", -0.6)]])


def test_mode_proxy_needs_two_equal_calls():
    d = WARM + [row("a", -0.5), row("a", -0.5), row("a", -0.51)] + [row("b", -0.1), row("b", -0.2), row("b", -0.3)]
    s = S.signature(d)
    assert s["clean"] == 2 and s["off"] == 4       # b's records are all one-offs: no clean answer is credited

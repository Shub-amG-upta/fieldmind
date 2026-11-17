"""bench.nd_ane (M9-52): odd-run counting and the registered reading (no coremltools needed)."""
from __future__ import annotations

from bench import nd_ane as A


def case(on_ne=True, ow=0, of=0):
    return {"on_ne": on_ne, "odd_warm": ow, "odd_fresh": of}


def test_odd_runs_counts_against_the_most_common_output():
    assert A.odd_runs(["a"] * 5) == 0
    assert A.odd_runs(["a", "a", "b", "a", "c"]) == 2
    assert A.odd_runs([]) == 0


def test_reading_counts_only_cases_on_the_neural_engine():
    assert A.reading([case(), case()]) == "ANE repeatable at this depth"
    assert A.reading([case(on_ne=False, ow=9), case()]) == "ANE repeatable at this depth"
    assert A.reading([case(on_ne=False)]) == "no case on the Neural Engine"


def test_reading_varies_on_two_odd_runs_or_two_cases_and_other_on_one():
    assert A.reading([case(ow=2), case()]) == "ANE varies"
    assert A.reading([case(ow=1), case(of=1)]) == "ANE varies"
    assert A.reading([case(ow=1), case()]) == "other"

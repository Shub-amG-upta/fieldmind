"""M9-S127 reading (bench/nd_s127.py)."""
from bench import nd_s127 as S


def test_readings():
    assert S.reading({"odd": 0}, {"odd_not_first": 3}) == "no stress variation (no fix reading)"
    assert S.reading({"odd": 7}, {"odd_not_first": 0}) == "the fix holds under stress"
    assert S.reading({"odd": 7}, {"odd_not_first": 1}) == "the fix breaks under stress"

"""M9-S126 catch rate (bench/nd_hazard/s126.py) on synthetic rows."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bench", "nd_hazard"))
import s126 as S  # noqa: E402


def rows(pid, recs):
    return [{"id": pid, "length": 480, "session": "LA", "rep": i, "status": "ok", "tokens": [{"id": t} for t in r]}
            for i, r in enumerate(recs)]


def test_catch_rate_and_reading():
    data = []
    for k in range(10):                                   # 10 prompts; only p0 and p1 change
        recs = [[1]] * 6 if k > 1 else [[1], [1], [1], [2], [1], [2]]
        data += rows(f"p{k}", recs)
    good = {"per_prompt": {f"p{k}": {"p": 0.9 if k < 2 else 0.01} for k in range(10)}}
    bad = {"per_prompt": {f"p{k}": {"p": 0.01 if k < 2 else 0.5} for k in range(10)}}
    g = S.catch(good, data)
    assert g["flagged"] == 2 and g["catch_rate"] == 1.0 and g["reading"] == "the margin flag works"
    assert S.catch(bad, data)["reading"] == "the margin flag does not work"

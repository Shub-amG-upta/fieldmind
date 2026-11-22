"""M9-S131 reading (bench/nd_s131.py) on synthetic rows."""
from bench import nd_s131 as S


def rows(texts):
    return [{"id": str(k % 2), "status": "ok", "reply": t, "tokens": [{"id": hash(t) % 97}]} for k, t in enumerate(texts)]


def test_text_level_reading():
    quiet = rows(["a", "b"] * 100)
    noisy = rows(["a", "b"] * 50 + [("a" if k % 2 == 0 else "b") if k % 5 else "z" for k in range(100)])
    r = S.read({"Q": [quiet], "L": [noisy]})
    assert r["Q"]["text_odd"] == 0 and r["L"]["text_odd"] == 20 and r["reading"] == "load raises the variation"
    assert S.read({"Q": [quiet], "L": [quiet]})["reading"] == "no load effect"

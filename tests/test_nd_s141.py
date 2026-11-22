"""M9-S141 readings (bench/nd_s141.py)."""
from bench import nd_s141 as S

V = {"D_a": 15, "D_b": 18, "F_a": 0, "F_b": 0}


def test_s112_readings():
    assert S.s112_reading(V).startswith("1:")
    assert S.s112_reading(V | {"F_b": 1}).startswith("3:")
    assert S.s112_reading(V | {"D_a": 1, "D_b": 0}).startswith("2:")
    assert S.s112_reading(V | {"D_a": 2}).startswith("4:")


def test_size_law_and_direction():
    r = S.read(V, 6, 196)                 # 3 %: inside the prediction, far below the 3B's 40 %
    assert r["R2"] == "the size law holds" and r["R1"].startswith("the 8B hits it more")
    assert S.read(V, 70, 196)["R2"] == "the size law is too high"      # 36 %
    assert S.read(V, 70, 196)["R1"].startswith("no measurable")
    assert S.read(V, 0, 400)["R2"] == "the size law is too low"        # interval 0-0.95 % below 1.1 %


def test_wilson_bounds():
    lo, hi = S.wilson(0, 400)
    assert lo == 0.0 and 0.009 < hi < 0.0096

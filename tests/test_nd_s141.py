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


def test_band_edges_are_the_frozen_ones():
    """Outcome test of the frozen band 0.011-0.068 (M9-S141): cases whose Wilson interval just touches or just misses each
    edge. Moving either edge by more than ~0.0002 flips one of them (added 23 Nov after G's mutation note: PRED was not caught)."""
    assert S.read(V, 0, 340)["R2"] == "the size law holds"          # hi 0.01117 >= 0.011
    assert S.read(V, 0, 350)["R2"] == "the size law is too low"     # hi 0.01086 <  0.011
    assert S.read(V, 37, 400)["R2"] == "the size law holds"         # lo 0.06785 <= 0.068
    assert S.read(V, 38, 400)["R2"] == "the size law is too high"   # lo 0.07000 >  0.068


def test_registered_result():
    """The run's own counts (D clean 0 / 156, reports/nd/m9_s141_sm8750.md) read 'holds'."""
    r = S.read(V, 0, 156)
    assert r["R2"] == "the size law holds" and r["wilson95"] == [0.0, 0.024]

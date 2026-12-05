"""M9-S202 calibrate-then-predict: outcomes on simulated days with a known law."""
import math
import random

from bench import nd_s202 as S


def day(a, b, n=300, t_lo=35.0, t_hi=80.0, seed=1):
    r = random.Random(seed)
    out = []
    for i in range(n):
        t = t_lo + (t_hi - t_lo) * min(1.0, i / (0.6 * n))     # warms up, then a hot plateau
        p = 1 / (1 + math.exp(-(a + b * (t - 60) / 10)))
        out.append((t, int(r.random() < p)))
    return out


def test_fit_recovers_the_sign_and_scale():
    a, b = S.fit(day(0.5, 2.0, n=3000, seed=3))
    assert 1.5 < b < 2.5 and 0.2 < a < 0.8


def test_same_law_next_day_is_predicted():
    out = S.score(day(0.5, 2.0, seed=1), day(0.5, 2.0, seed=2))
    assert out["bins_counted"] >= 2
    assert out["reading"] == "the calibrated law predicts the next day"


def test_a_shifted_next_day_is_not_predicted():
    out = S.score(day(0.5, 2.0, seed=1), day(-3.0, 0.0, seed=2))
    assert out["reading"] in ("does not predict", "partly")
    assert out["bins_inside"] < out["bins_counted"]


def test_small_bins_do_not_count():
    out = S.score(day(0.5, 2.0), [(41.0, 1)] * 19)
    assert out["reading"].startswith("no reading")


def test_calls_use_the_latest_temperature_and_set_aside_first_two():
    rows = [{"id": "p0", "call": i, "status": "ok", "tokens": [{"id": 7}]} for i in range(6)]
    rows[5]["tokens"] = [{"id": 9}]
    temps = [{"call": 0, "cpu_max_c": 40.0}, {"call": 4, "cpu_max_c": 70.0}]
    c = S.calls(rows, temps)
    assert c == [(40.0, 0), (40.0, 0), (70.0, 0), (70.0, 1)]

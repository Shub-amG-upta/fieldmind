"""PCA T²/SPE baseline (reports/pca_baseline.md): limits that give the stated false-alarm
rate on fresh normal data, the component rule, the direction each statistic answers to,
the tick rule and the evaluator's scoring. Synthetic data only: nothing here reads a plant."""

import numpy as np
import pytest

from bench import pca_baseline as pb


def _normal(n, seed=0):
    """8 correlated tags: 3 latent factors plus small independent noise, mixed scales."""
    rng = np.random.default_rng(seed)
    L = np.array([[1.0, .8, .6, .0, .0, .2, .1, .0],
                  [.0, .3, .5, 1.0, .9, .0, .0, .1],
                  [.1, .0, .0, .2, .0, 1.0, .9, .8]])
    X = rng.normal(size=(n, 3)) @ L + 0.1 * rng.normal(size=(n, 8))
    return X * np.array([1, 10, 100, 1, 5, 2, 50, 3]) + np.arange(8)


def test_limits_give_about_one_percent_false_alarms_on_fresh_normal_data():
    m = pb.fit(_normal(40000, seed=1), 0.90)
    t2, spe = pb.scores(m, _normal(40000, seed=2))
    assert 0.007 < np.mean(t2 > m["t2_lim"]) < 0.013          # 99% limit -> ~1% exceedance
    assert 0.007 < np.mean(spe > m["spe_lim"]) < 0.014


def test_component_rule_is_the_smallest_k_reaching_the_target():
    m90 = pb.fit(_normal(20000), 0.90)
    m995 = pb.fit(_normal(20000), 0.995)
    assert m90["explained"] >= 0.90
    assert m90["k"] == 3                                        # three latent factors carry ~all variance
    assert m90["explained"] < 0.995 and m995["k"] > m90["k"]    # a higher target needs more components
    full = pb.fit(_normal(20000), 1.0)                          # every component: no residual space
    assert full["k"] == full["p"] and full["spe_lim"] == float("inf")


def test_each_statistic_answers_to_its_own_direction():
    X = _normal(30000)
    m = pb.fit(X, 0.90)
    base = X[:2000].copy()
    # along the first principal direction (unit vector in standardised units), by c:
    # mean T² rises by c² / lambda_1 and SPE does not move
    c = 6.0
    along = base + c * m["P"][:, 0] * m["sd"]
    t2a, spea = pb.scores(m, along)
    t2b, speb = pb.scores(m, base)
    assert t2a.mean() - t2b.mean() == pytest.approx(c ** 2 / m["lam"][0], rel=0.1)
    assert spea.mean() == pytest.approx(speb.mean(), rel=1e-6)
    # breaking the correlation (one tag alone moves): SPE flags it
    broken = base.copy()
    broken[:, 2] += 1.0 * m["sd"][2]
    assert np.mean(pb.sample_alarms(m, broken)) > 0.9


def test_a_constant_tag_is_dropped_not_divided_by_zero():
    X = np.column_stack([_normal(5000), np.full(5000, 7.0)])
    m = pb.fit(X, 0.90)
    assert not m["keep"][-1] and m["keep"][:-1].all()
    assert np.isfinite(pb.scores(m, X)[0]).all()


def test_tick_rule_last_sample_against_any_sample():
    t = np.arange(0, 90, 1.0)                                   # 1 Hz, three 30 s ticks
    alarm = np.zeros(90, bool)
    alarm[10] = True                                            # tick 0: middle only
    alarm[59] = True                                            # tick 1: last sample
    last = pb.tick_states(t, alarm, [0, 1, 2], 30.0, "last")
    anyr = pb.tick_states(t, alarm, [0, 1, 2], 30.0, "any")
    assert [s["state"] for s in last] == ["NORMAL", "ALARM", "NORMAL"]
    assert [s["state"] for s in anyr] == ["ALARM", "ALARM", "NORMAL"]


def test_scoring_goes_through_the_evaluators_detection_function():
    gt = {"fault_windows": [[90.0, 180.0]], "tick_period_s": 30, "family": "F1"}
    states = [{"tick": k, "state": s} for k, s in enumerate(
        ["NORMAL", "ALARM", "NORMAL", "ALARM", "ALARM", "NORMAL"])]
    t7 = pb.score_episode(states, gt)["T7"]
    # tick k is dated (k+1)·30: ticks 2, 3, 4 (90, 120, 150 s) are inside the window
    assert t7["detection_rate"] == pytest.approx(2 / 3, abs=1e-3)
    assert t7["far_before_fault"] == pytest.approx(1 / 2)       # ticks 0, 1 before; tick 1 alarms
    assert t7["detection_delay_s"] == 30.0                      # first alarm inside: tick 3 at 120 s

"""bench/nd_hazard/flipfit.py: the flip-fitted law recovers a known simulated pair rate; pair_rate and source_of exact."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bench", "nd_hazard"))
import flipfit as F  # noqa: E402


def test_source_of():
    assert F.source_of("T1400_s3") == 3 and F.source_of("T75_s12") == 12 and F.source_of("x") == -1


def test_pair_rate_exact_on_a_hand_example():
    th = np.array([40.0, 0.0, -2.0, 0.0, 0.0, 5.0])            # pi = 1; the scale is fixed
    q1 = float(F.q(th, np.array([100.0]), np.array([0.05]))[0])
    E = np.array([[0, 100, 0.05, 0, 0], [0, 100, 0.05, 1, 0],   # pair 0: two positions, flip at the second
                  [1, 100, 0.05, 0, 0]], float)                  # pair 1: one position, no flip
    p, o = F.pair_rate(th, E)
    assert abs(p - ((1 - (1 - q1) ** 2) + q1) / 2) < 1e-12 and o == 0.5


def test_fit_recovers_the_simulated_pair_rate():
    rng = np.random.default_rng(0)
    true = np.array([-6.0, 1.0, -3.5, 0.1, 0.3, 1.0])
    rows, k = [], 0
    for n in (100.0, 700.0, 2500.0):
        for _ in range(700):
            for _pos in range(16):
                g = float(np.exp(rng.normal(-0.5, 1.8)))
                y = float(rng.random() < F.q(true, np.array([n]), np.array([g]))[0])
                rows.append((k, n, g, y, 0))
                if y:
                    break
            k += 1
    E = np.array(rows, float)
    th = F.fit(E)
    pred, obs = F.pair_rate(th, E)
    truth, _ = F.pair_rate(true, E)
    assert 0.05 < obs < 0.6
    assert abs(pred - obs) < 0.02 and abs(pred - truth) < 0.02
    lo = F.pair_rate(th, E[E[:, 1] == 100.0])[0]; hi = F.pair_rate(th, E[E[:, 1] == 2500.0])[0]
    assert hi > lo                                              # direction: longer prompts change more

"""Self-tests for the zero-inflated scaled-t (ZIT) flip model in bench/nd_hazard/zit.py.

Outcomes, not expressions: (1) noise drawn from KNOWN parameters is fitted back to them; (2) the flip chance q_flip
predicts is checked against flips counted by simulation (draw the other run's gap noise, count how often it crosses
the reference gap), not against the formula.
"""
import os
import sys

import numpy as np
import pytest

pytest.importorskip("scipy")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bench", "nd_hazard"))
import zit  # noqa: E402

TRUE = {"a0": -6.0, "a1": 0.9, "a": -4.0, "b": 0.35, "c": 0.15, "nu": 2.5}


def simulate(rng, m=40000):
    n = rng.choice([100.0, 300.0, 700.0, 1400.0, 2500.0], size=m)
    g = rng.exponential(1.0, size=m)
    pi = 1 / (1 + np.exp(-(TRUE["a0"] + TRUE["a1"] * np.log(n))))
    s = np.exp(TRUE["a"] + TRUE["b"] * np.log(n) + TRUE["c"] * np.log(g + zit.G0))
    d = np.where(rng.random(m) < pi, s * rng.standard_t(TRUE["nu"], size=m), 0.0)
    return np.column_stack([n, g, d])


def test_fit_recovers_known_parameters():
    par = zit.fit_noise(simulate(np.random.default_rng(1)))
    a0, a1 = par["pi"]
    a, b, c, lnu = par["t"]
    assert abs(a1 - TRUE["a1"]) < 0.1, a1
    assert abs(b - TRUE["b"]) < 0.05, b
    assert abs(c - TRUE["c"]) < 0.05, c
    assert abs(np.exp(lnu) + 1 - TRUE["nu"]) < 0.3, np.exp(lnu) + 1


def test_q_flip_matches_simulated_crossings():
    rng = np.random.default_rng(2)
    par = {"pi": [TRUE["a0"], TRUE["a1"]], "t": [TRUE["a"], TRUE["b"], TRUE["c"], np.log(TRUE["nu"] - 1)]}
    for n, g in [(2500.0, 0.02), (2500.0, 0.2), (700.0, 0.05)]:
        k = 400000
        pi = 1 / (1 + np.exp(-(TRUE["a0"] + TRUE["a1"] * np.log(n))))
        s = np.exp(TRUE["a"] + TRUE["b"] * np.log(n) + TRUE["c"] * np.log(g + zit.G0))
        d = np.where(rng.random(k) < pi, s * rng.standard_t(TRUE["nu"], size=k), 0.0)
        sim = float(np.mean(d > g))  # the other run's top-1 / top-2 order reverses
        q = float(zit.q_flip(par, np.array([n]), np.array([g]))[0])
        assert abs(q - sim) < 4 * np.sqrt(sim * (1 - sim) / k) + 1e-4, (n, g, q, sim)


def test_flip_chance_rises_with_length_and_falls_with_gap():
    par = {"pi": [TRUE["a0"], TRUE["a1"]], "t": [TRUE["a"], TRUE["b"], TRUE["c"], np.log(TRUE["nu"] - 1)]}
    q = lambda n, g: float(zit.q_flip(par, np.array([n]), np.array([g]))[0])  # noqa: E731
    assert q(2500.0, 0.05) > q(700.0, 0.05) > q(100.0, 0.05)
    assert q(1400.0, 0.01) > q(1400.0, 0.1) > q(1400.0, 1.0)

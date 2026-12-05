"""bench/nd_energy_correct.py on synthetic rows and a synthetic energy result."""
from bench import nd_energy_correct as S

DOC = {"requests": [{"id": i, "answer": str(i)} for i in range(10)]}
LABEL = "fuel-gauge reading (failed validity probe)"


def rows(n_right, n=10, ms=2000.0):
    return [{"id": i, "status": "ok", "latency_ms": ms, "reply": f"#### {i if i < n_right else 999}"} for i in range(n)]


ENERGY = {"arms": {"D_a": {"gross_J": -2.0, "label": LABEL}, "F_a": {"gross_J": -2.2, "label": LABEL}}}


def test_energy_per_correct_answer():
    r = S.read(DOC, ENERGY, {"D_a": rows(4)}, {"F_a": rows(8, ms=2100.0)})
    assert r["D"]["accuracy"] == 0.4 and r["F"]["accuracy"] == 0.8
    assert r["D"]["J_per_correct"] == 0.5 and r["F"]["J_per_correct"] == 0.275     # magnitudes: 2.0 / 4, 2.2 / 8
    assert r["J_per_correct_D_over_F"] == round(0.5 / 0.275, 3)
    assert r["reading"] == "the default costs more energy per correct answer"
    assert r["D"]["s_per_correct"] == 5.0 and r["D"]["label"] == LABEL


def test_failed_calls_are_left_out_and_no_correct_means_no_reading():
    d = rows(4) + [{"id": 0, "status": "error", "latency_ms": 0}]
    assert S.read(DOC, ENERGY, {"D_a": d}, {"F_a": rows(8)})["D"]["calls_ok"] == 10
    assert S.read(DOC, ENERGY, {"D_a": rows(0)}, {"F_a": rows(8)})["reading"] == "no reading"

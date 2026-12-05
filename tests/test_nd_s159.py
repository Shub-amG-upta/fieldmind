"""M9-S159 scorer (bench/nd_s159.py) on synthetic rows."""
from bench import nd_s159 as S

FAMILY = {f"A{i}": "templated" for i in range(20)} | {f"P{i}": "plain" for i in range(20)}


def arm(dirty_t: int, dirty_p: int, reps: int = 5):
    rows = [{"id": "A0", "status": "ok", "tokens": [{"id": 1, "logprob": 9.9}]}] * 2
    n = 0
    for rep in range(reps):
        for i in range(20):
            for fam, dirty in (("A", dirty_t), ("P", dirty_p)):
                n += 1
                v = -0.001 * n if (rep > 0 and i < dirty) else -0.01 * i - 0.5
                rows.append({"id": f"{fam}{i}", "status": "ok", "tokens": [{"id": 1, "logprob": v}]})
    return rows


def run(t, p, c=0):
    return S.read({"D_a": arm(t, p), "D_b": arm(t, p), "C_a": arm(c, 0, 2), "C_b": arm(c, 0, 2)}, FAMILY)


def test_readings():
    assert run(20, 0)["reading"] == "the chat template changes the exposure (plain text is cleaner)"
    assert run(20, 20)["reading"] == "no template effect: the agent text itself carries it"
    assert run(10, 20)["reading"] == "the chat template changes the exposure (plain text is less clean)"
    assert run(20, 18)["reading"] == "no template effect: the agent text itself carries it"   # p 0.08


def test_validity():
    assert run(9, 0)["reading"] == "no reading"
    assert run(20, 0, c=2)["reading"] == "no reading"

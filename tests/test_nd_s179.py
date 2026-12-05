"""M9-S179 scorer (bench/nd_s179.py): outcomes of score() on synthetic arms for two and three formats."""
import random

from bench import nd_s179 as S

LANE = "hwinfo: threads 4\n0.00.3 I load_tensors: offloaded 27/27 layers to GPU\n0.00.3 I load_tensors:         HTP0 model buffer size =   900.00 MiB\n"


def row(pid, lp):
    return {"id": pid, "status": "ok", "tokens": [{"id": 1, "logprob": lp, "top": {"1": lp}}], "reply": "r%s" % lp, "latency_ms": 2000}


def arm(n, p, k, seed):
    rnd = random.Random(seed); out = []
    for i in range(n):
        pid = str(i % 20)
        ch = int(pid) < k and rnd.random() < p
        out.append(row(pid, -0.5 - 0.001 * (i + 1) if ch else -0.5))
    return out


def build(codes="48h", d=None, c=None, seed=1):
    d = d or {}; c = c or {}
    rows = {}
    for i, a in enumerate(S.arm_names(codes)):
        kind, code = a[0], a[1]
        p, k = (d if kind == "D" else c).get(code, (0.5, 20) if kind == "D" else (0.0, 0))
        rows[a] = arm(100, p, k, seed + i)
    return rows, {a: LANE for a in rows}


def test_arm_order_is_the_palindrome():
    assert S.arm_names("48") == ["C4_a", "D4_a", "D8_a", "C8_a", "C8_b", "D8_b", "D4_b", "C4_b"]     # same as M9-S178
    assert S.arm_names("48h")[:6] == ["C4_a", "D4_a", "D8_a", "C8_a", "Ch_a", "Dh_a"]
    assert S.arm_names("48h")[6:] == ["Dh_b", "Ch_b", "C8_b", "D8_b", "D4_b", "C4_b"]


def test_three_formats_all_vary_fix_holds():
    r = S.score(*build(), threads=4, codes="48h")
    for n in ("Q4_0", "Q8_0", "F16"):
        assert r[n]["R1"] == "varies" and r[n]["R2"] == "the fix holds"
    assert r["Q8_0"]["R3"]["reading"] == "no format effect shown" and r["F16"]["R3"]["reading"] == "no format effect shown"


def test_f16_repeatable_while_the_others_vary():
    r = S.score(*build(d={"h": (0.0, 0)}), threads=4, codes="48h")
    assert r["F16"]["R1"] == "repeatable" and r["Q4_0"]["R1"] == "varies"
    assert r["F16"]["R3"]["reading"] == "F16 changes less often"


def test_alpha_is_split_across_the_other_formats():
    # Q8_0 only slightly lower than Q4_0: p about 0.032 with three formats, which is under 0.05 but not under 0.05 / 2
    r = S.score(*build("48h", d={"8": (0.41, 20)}), threads=4, codes="48h")["Q8_0"]["R3"]
    assert 0.025 < r["p_two_sided"] < 0.05 and r["alpha"] == 0.025 and r["reading"] == "no format effect shown"
    # a clearly lower rate passes the split alpha too
    r = S.score(*build("48h", d={"8": (0.38, 20)}), threads=4, codes="48h")["Q8_0"]["R3"]
    assert r["p_two_sided"] < 0.025 and r["reading"] == "Q8_0 changes less often"
    # with two formats alpha stays 0.05 and p about 0.031 is a finding
    r = S.score(*build("48", d={"8": (0.39, 20)}), threads=4, codes="48")["Q8_0"]["R3"]
    assert 0.025 < r["p_two_sided"] < 0.05 and r["alpha"] == 0.05 and r["reading"] == "Q8_0 changes less often"


def test_r1_edges():
    assert S.score(*build(d={"8": (1.0, 3)}), threads=4, codes="48h")["Q8_0"]["R1"] == "varies"
    assert S.score(*build(d={"8": (1.0, 2)}), threads=4, codes="48h")["Q8_0"]["R1"] == "partly"
    assert S.score(*build(d={"8": (1.0, 1)}), threads=4, codes="48h")["Q8_0"]["R1"] == "repeatable"


def test_validity_threads_layers_and_buffer():
    rows, lanes = build()
    assert S.score(rows, lanes, threads=6, codes="48h")["reading"].startswith("no reading: invalid (threads_ok")
    cpu = {a: l.replace("offloaded 27/27", "offloaded 26/27") for a, l in lanes.items()}
    assert "all_layers_on_npu" in S.score(rows, cpu, threads=4, codes="48h")["reading"]
    nobuf = {a: l.replace("HTP0 model buffer size =   900.00 MiB", "HTP0 model buffer size =     0.00 MiB") for a, l in lanes.items()}
    assert "all_layers_on_npu" in S.score(rows, nobuf, threads=4, codes="48h")["reading"]
    assert not S.score(rows, lanes, threads=4, codes="48h")["reading"].startswith("no reading")


def test_fix_arms_that_disagree_are_invalid():
    rows, lanes = build()
    rows["Ch_a"] = arm(100, 1.0, 2, seed=9)
    assert S.score(rows, lanes, threads=4, codes="48h")["reading"].startswith("no reading: invalid (fix_records_agree")

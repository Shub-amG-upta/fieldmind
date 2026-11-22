"""M9-S137 scorer (bench/nd_s137.py) on synthetic arm stats and log lines."""
from bench import nd_s137 as S
from tests.test_nd_s135 import rows
from bench.nd_s135 import arm_stats


def stats(**v):
    base = {"D": 20, "Ia": 20, "Id": 20, "Io": 20, "I7": 0, "C": 0} | v
    return {a: arm_stats(rows(20, base[a.split("_")[0]])) for a in S.ARMS}


def test_readings():
    assert S.read(stats(Io=0))["reading"] == "the race is in the output copy"
    assert S.read(stats(Id=0))["reading"] == "the race is in the weight dequantization"
    assert S.read(stats(Ia=0, Io=0))["reading"].startswith("any one of these stages")
    assert S.read(stats())["reading"] == "no single stage: it needs two or more stages inline"
    assert S.read(stats(Ia=3))["reading"].startswith("partly")       # 3 varying, share 0.985


def test_validity_gates():
    assert S.read(stats(D=9))["reading"] == "no reading"
    assert S.read(stats(C=2))["reading"] == "no reading"
    assert S.read(stats(I7=5))["reading"] == "no reading"                # the positive control must fix it
    assert S.read(stats(Io=0), masks={"Io_a": False})["reading"] == "no reading"


def test_mask_line():
    log = "nd hmxinline: ND_HMX_INLINE=out mask=4 (1 act, 2 deq, 4 out)"
    assert S.mask_ok(log, "Io_b") and not S.mask_ok(log, "Ia_a") and not S.mask_ok("", "D_a")
    assert S.mask_ok("nd hmxinline: ND_HMX_INLINE=(unset) mask=0 (1 act, 2 deq, 4 out)", "C_a")


def test_d_min_for_twelve_prompt_sets():
    from tests.test_nd_s135 import rows
    from bench.nd_s135 import arm_stats
    base = {"D": 7, "Ia": 7, "Id": 7, "Io": 0, "I7": 0, "C": 0}
    st = {a: arm_stats(rows(12, base[a.split("_")[0]])) for a in S.ARMS}
    assert S.read(st)["reading"] == "no reading"                       # 7 < 10: the 20-prompt rule
    assert S.read(st, d_min=6)["reading"] == "the race is in the output copy"


def test_fix_edge_is_one_prompt():
    """The registered rule is <= 1 varying prompt in both passes (M9-S138 read exactly 1 / 1 for the output copy, G 23 Nov)."""
    assert S.read(stats(Io=1))["reading"] == "the race is in the output copy"
    assert S.read(stats(Io=2))["reading"].startswith("partly")        # 2 varying, share 0.99: neither fixes nor fails

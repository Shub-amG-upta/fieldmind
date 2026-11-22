"""M9-S148 scorer (bench/nd_s148.py) on synthetic arm stats."""
from bench import nd_s148 as S
from bench.nd_s135 import arm_stats
from tests.test_nd_s135 import rows


def stats(**v):
    base = {"D": 20, "Pad": 20, "Pdo": 20, "Pao": 20, "C": 0} | v
    return {a: arm_stats(rows(20, base[a.split("_")[0]])) for a in S.ARMS}


def test_pair_readings():
    assert S.read(stats(Pdo=0))["reading"] == "these pairs inline remove it: dequantization + output copy"
    assert S.read(stats())["reading"] == "no pair removes it: all three stages are needed"
    assert S.read(stats(Pad=3))["reading"].startswith("partly")
    assert S.read(stats(D=9))["reading"] == "no reading"
    assert S.read(stats(C=4))["reading"] == "no reading"


def test_pair_masks():
    assert S.mask_ok("nd hmxinline: ND_HMX_INLINE=deq+out mask=6 (1 act, 2 deq, 4 out)", "Pdo_b")
    assert not S.mask_ok("nd hmxinline: ND_HMX_INLINE=act+deq mask=3 (1 act, 2 deq, 4 out)", "Pao_a")
    assert S.read(stats(Pdo=0), masks={"Pdo_a": False})["reading"] == "no reading"

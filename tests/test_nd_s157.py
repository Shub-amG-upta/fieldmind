"""M9-S157 / S158 scorer (bench/nd_s157.py) on synthetic rows and log lines."""
from bench import nd_s157 as S
from bench.nd_s135 import arm_stats
from tests.test_nd_s135 import rows


def stats(**v):
    base = {"D": 20, "O": 20, "FO": 0, "C": 0} | v
    return {a: arm_stats(rows(20, base[a.split("_")[0]])) for a in S.ARMS}


def test_readings():
    assert S.read(stats())["reading"] == "the remainder is the output head, together with the ffn matmuls"
    assert S.read(stats(O=0))["reading"] == "the output head alone carries it"
    assert S.read(stats(FO=20))["reading"] == "the remainder lies outside the ffn and output-head matmuls"
    assert S.read(stats(FO=3))["reading"].startswith("partly")         # 3 varying, share 0.985
    assert S.read(stats(FO=1))["reading"] == "the remainder is the output head, together with the ffn matmuls"   # the <= 1 edge


def test_validity():
    assert S.read(stats(D=9))["reading"] == "no reading"
    assert S.read(stats(C=2))["reading"] == "no reading"
    assert S.read(stats(), sel={"FO_a": False})["reading"] == "void class arm"


def test_sel_ok_and_selftest():
    log = "\n".join(["nd hmxsel: blk.0.ffn_up.weight rows=512 threads=1 capped",
                     "nd hmxsel: token_embd.weight rows=512 threads=1 capped",
                     "nd hmxsel: blk.0.attn_q.weight rows=512 threads=6 uncapped"])
    assert S.sel_ok(log, ("ffn", "token_embd"))
    assert not S.sel_ok(log, ("token_embd",))                           # a capped ffn weight outside the class
    assert not S.sel_ok(log + "\nnd hmxsel: blk.1.ffn_down.weight rows=512 threads=6 uncapped", ("ffn", "token_embd"))
    assert S.selftest("x\nnd wqdup: run 1 any 1\n") == "the counter path works"
    assert S.selftest("nothing") == "the counter path does not report"
    assert S.selftest("nd wqdup: run 0 any 0") == "the counter path does not report"

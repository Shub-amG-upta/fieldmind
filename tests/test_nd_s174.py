"""M9-S174 scorer (bench/nd_s174.py)."""
from bench import nd_s174 as S
from tests.test_nd_s135 import rows


def stats(**v):
    base = {"D": 20, "C": 0, "S": 20}; base.update(v)
    return {a: S.arm_stats(rows(20, base[S.cls_of(a)])) for a in S.ARMS}


def test_readings():
    assert S.read(stats(S=0))["reading"].endswith("no dmsyncht)")
    assert S.read(stats(S=1))["class"]["S"] == "fixes it"
    assert S.read(stats())["reading"] == "the missing DMA completion barrier is not the cause"
    assert S.read(stats(S=3))["reading"] == "the DMA completion barrier removes part of it"


def test_validity_each_pass_and_void():
    for arm, n in (("D_a", 9), ("D_b", 9), ("C_a", 2), ("C_b", 2)):
        st = stats(S=0); st[arm] = S.arm_stats(rows(20, n))
        assert S.read(st)["reading"] == "no reading", arm
    assert S.read(stats(S=0), threads={"S_b": False})["reading"] == "no reading"
    assert S.read(stats(S=0), flags={"S_a": False})["reading"] == "void: S"
    assert S.read(stats(S=0), flags={"C_b": False})["reading"] == "no reading"


def test_flags():
    s = "nd dmsync: ND_DMSYNC=1 bits=8192\n"; d = "nd dmsync: ND_DMSYNC=(unset) bits=0\n"
    assert S.flags_ok(s, "S_a") and not S.flags_ok(s, "D_a") and not S.flags_ok(s, "C_b")
    assert S.flags_ok(d, "D_b") and S.flags_ok(d, "C_a") and not S.flags_ok(d, "S_b") and not S.flags_ok("", "D_a")


def test_env_and_driver():
    import re
    from pathlib import Path
    from bench import board
    assert "ND_DMSYNC=1 " in board.lane_command("npu", "x.gguf", nd_env=[S.ENV["S"]])
    src = Path(__file__).resolve().parents[1].joinpath("results/nd/run_m9_s174.sh").read_text()
    specs = re.findall(r'"([A-Z]+_[ab]) ([a-z]+)"', src)
    assert tuple(a for a, _ in specs) == S.ARMS
    m = {"none": "D", "cap": "C", "sync": "S"}
    assert all(m[v] == S.cls_of(a) for a, v in specs)


def test_one_clean_pass_is_not_a_fix():
    st = stats(S=0); st["S_b"] = S.arm_stats(rows(20, 5))      # pass a clean, pass b 5 varying (share > 0.95)
    assert S.read(st)["class"]["S"] == "partly"


def test_a_crashed_arm_is_void_not_a_fix():
    st = stats(S=0)
    st["S_a"] = S.arm_stats([{"id": i % 20, "status": "error", "tokens": [], "latency_ms": 5} for i in range(100)])
    assert st["S_a"]["calls"] == 0 and st["S_a"]["varying"] == 0           # what a dead server looks like
    assert S.read(st)["reading"] == "void: S"
    for arm in ("D_a", "C_b"):
        st = stats(S=0); st[arm] = S.arm_stats([{"id": i % 20, "status": "error", "tokens": [], "latency_ms": 5} for i in range(100)])
        assert S.read(st)["reading"] == "no reading", arm
    st = stats(S=0); st["S_b"] = S.arm_stats(rows(20, 0)[:60])            # 58 counted calls: too few
    assert S.read(st)["reading"] == "void: S"

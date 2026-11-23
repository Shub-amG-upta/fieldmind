"""M9-S171 scorer (bench/nd_s171.py)."""
from bench import nd_s171 as S
from tests.test_nd_s135 import rows


def stats(**v):
    base = {"D": 20, "C": 0, "NP": 20, "KH": 20}; base.update(v)
    return {a: S.arm_stats(rows(20, base[S.cls_of(a)])) for a in S.ARMS}


def test_readings():
    assert S.read(stats(NP=0))["reading"].startswith("the synchronous loop removes it")
    assert S.read(stats(KH=0))["reading"].endswith("line-level cause")
    assert S.read(stats(KH=0, NP=0))["reading"].endswith("the synchronous loop also removes it")
    assert S.read(stats())["reading"].startswith("neither the pipelined overlap")
    assert S.read(stats(NP=3))["reading"] == "partly: NP partly, KH does not fix it"


def test_validity_each_pass():
    for arm, n in (("D_a", 9), ("D_b", 9), ("C_a", 2), ("C_b", 2)):
        st = stats(NP=0); st[arm] = S.arm_stats(rows(20, n))
        assert S.read(st)["reading"] == "no reading", arm
    assert S.read(stats(NP=0), threads={"KH_b": False})["reading"] == "no reading"
    assert S.read(stats(NP=0), flags={"KH_a": False})["reading"] == "void: KH"


def test_flags_parsing():
    np_log = "nd pipe: ND_NOPIPE=1 (pipeline forced off)\nnd s171: ND_HMX_KEEPHVX=(unset) ND_LINE_US=(unset) wait_us=100 bits=0\n"
    kh_log = "nd pipe: ND_NOPIPE=(unset) (pipeline as solved)\nnd s171: ND_HMX_KEEPHVX=1 ND_LINE_US=(unset) wait_us=100 bits=4096\n"
    d_log = "nd pipe: ND_NOPIPE=(unset) (pipeline as solved)\nnd s171: ND_HMX_KEEPHVX=(unset) ND_LINE_US=(unset) wait_us=100 bits=0\n"
    assert S.flags_ok(np_log, "NP_a") and not S.flags_ok(np_log, "D_a") and not S.flags_ok(np_log, "KH_a")
    assert S.flags_ok(kh_log, "KH_b") and not S.flags_ok(kh_log, "C_b")
    assert S.flags_ok(d_log, "D_b") and S.flags_ok(d_log, "C_a") and not S.flags_ok("", "D_a")


def test_env_passes_whitelist_and_driver_matches():
    import re
    from pathlib import Path
    from bench import board
    for env in S.ENV.values():
        if env:
            assert env + " " in board.lane_command("npu", "x.gguf", nd_env=[env])
    src = Path(__file__).resolve().parents[1].joinpath("results/nd/run_m9_s171.sh").read_text()
    specs = re.findall(r'"([A-Z]+_[ab]) ([a-z]+)"', src)
    assert tuple(a for a, _ in specs) == S.ARMS
    m = {"none": "", "np": "ND_NOPIPE=1", "kh": "ND_HMX_KEEPHVX=1", "cap": "ND_HMX_NHVX=1"}
    assert all(m[v] == S.ENV[S.cls_of(a)] for a, v in specs)

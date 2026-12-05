"""M9-S165 / S166 scorer (bench/nd_s165.py) on synthetic rows and lane-log lines."""
import json

from bench import nd_s165 as S
from tests.test_nd_s135 import rows


def stats(**v):
    base = {"D": 20, "C": 0, "OUT": 20, "DEQ": 20, "DMA": 20, "ACT": 20, "HMW": 20, "UNL": 20, "DO": 20}
    base.update(v)
    return {arm: S.arm_stats(rows(20, base[S.cls_of(arm)])) for arm in S.ARMS}


def test_arm_list_is_palindromic_and_complete():
    cl = [S.cls_of(a) for a in S.ARMS]
    assert cl == cl[::-1] and set(cl) == set(S.BITS) and len(S.ARMS) == 18
    assert all(S.ARMS[i][-1] == "a" for i in range(9)) and all(S.ARMS[i][-1] == "b" for i in range(9, 18))


def test_single_handoff_readings():
    assert S.read(stats(OUT=0))["reading"].startswith("one hand-off: output")
    assert S.read(stats(OUT=0, HMW=0))["reading"].startswith("one hand-off: output")       # both members of one group
    assert S.read(stats(HMW=0))["reading"].startswith("one hand-off: output")
    assert S.read(stats(DEQ=0))["reading"].startswith("one hand-off: weights")
    assert S.read(stats(DMA=0))["reading"].startswith("one hand-off: dma")
    assert S.read(stats(ACT=0))["reading"].startswith("one hand-off: activation")


def test_unlock_line_level_and_multi_and_pair_and_none():
    assert S.read(stats(UNL=0))["reading"].endswith("line-level cause")
    assert S.read(stats(UNL=0, OUT=0, DEQ=0))["reading"].endswith("line-level cause")      # UNL is read first
    r = S.read(stats(OUT=0, DEQ=0))
    assert r["reading"].startswith("a wait at several hand-offs") and r["groups_fixing"] == ["output", "weights"]
    assert S.read(stats(DO=0))["reading"].startswith("only the weight and output hand-offs together")
    assert S.read(stats())["reading"].startswith("no wait at these hand-offs removes it")
    assert S.read(stats(ACT=3))["reading"] == "partly: ACT partly"                        # 3 varying, share 0.985


def test_validity_gates_and_void():
    assert S.read(stats(D=9))["reading"] == "no reading"
    assert S.read(stats(C=2))["reading"] == "no reading"
    assert S.read(stats(), threads={"DEQ_b": False})["reading"] == "no reading"
    assert S.read(stats(), bits={"C_a": False})["reading"] == "no reading"
    r = S.read(stats(OUT=0), bits={"UNL_b": False})
    assert r["reading"] == "void: UNL" and "UNL_b" in r["void_arms"]


def test_bits_line_parsing():
    log = "x\nnd line: ND_LINE=deq+out bits=384 (64 dma, 128 deq, 256 out, 512 act, 1024 unl, 2048 hmw)\n"
    assert S.bits_ok(log, "DO_a") and not S.bits_ok(log, "OUT_a") and not S.bits_ok(log, "D_b")
    unset = "nd line: ND_LINE=(unset) bits=0 (64 dma, ...)\n"
    assert S.bits_ok(unset, "D_a") and S.bits_ok(unset, "C_b") and not S.bits_ok(unset, "UNL_a")
    assert not S.bits_ok("no line", "D_a")


def test_env_strings_pass_the_board_whitelist():
    from bench import board
    for cls, env in S.ENV.items():
        if env:
            assert env + " " in board.lane_command("npu", "x.gguf", nd_env=[env])


def test_read_dir_end_to_end(tmp_path):
    for a in S.ARMS:
        n = 0 if S.cls_of(a) in ("C", "DEQ") else 20
        (tmp_path / f"{a}.jsonl").write_text("\n".join(json.dumps(r) for r in rows(20, n)))
        (tmp_path / f"{a}.lane.log").write_text(f"hwinfo: threads 4\nnd line: ND_LINE=x bits={S.BITS[S.cls_of(a)]} (..)\n")
    r = S.read_dir(tmp_path, 4)
    assert r["reading"].startswith("one hand-off: weights") and r["median_s"]["D_a"] == 3.0


def test_each_d_and_c_pass_gates_on_its_own():
    for arm, n in (("D_a", 9), ("D_b", 9), ("C_a", 2), ("C_b", 2)):
        st = stats(OUT=0)
        st[arm] = S.arm_stats(rows(20, n))
        assert S.read(st)["reading"] == "no reading", arm


def test_driver_runs_the_registered_arms_in_order_with_their_env():
    import re
    from pathlib import Path
    src = Path(__file__).resolve().parents[1].joinpath("results/nd/run_m9_s165.sh").read_text()
    specs = re.findall(r'"([A-Z]+_[ab]) ([a-z+]+)"', src)
    assert tuple(a for a, _ in specs) == S.ARMS
    for arm, v in specs:
        env = "ND_HMX_NHVX=1" if v == "cap" else ("" if v == "none" else f"ND_LINE={v}")
        assert env == S.ENV[S.cls_of(arm)], arm

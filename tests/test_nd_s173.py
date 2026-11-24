"""M9-S173 scorer (bench/nd_s173.py)."""
from bench import nd_s173 as S
from tests.test_nd_s135 import rows


def odd(a_odd=0, b_odd=0, np_odd=(0, 0), npo_odd=(0, 0)):
    d = {"D_a": 98, "D_b": 98, "C_a": 0, "C_b": 0}
    d.update({"NP_a": np_odd[0], "NP_b": np_odd[1], "NPO_a": npo_odd[0], "NPO_b": npo_odd[1]})
    return {a: {"calls": 298, "odd": d[a], "at": []} for a in S.ARMS}


def stats(d=20, c=0):
    return {a: S.arm_stats(rows(20, d if a[0] == "D" else c)) for a in S.ARMS}


def test_readings():
    assert S.read(odd(), stats())["reading"] == "the synchronous loop alone is race-free over 300 warm calls"
    assert S.read(odd(np_odd=(5, 4)), stats())["reading"] == "the synchronous loop plus the output wait removes the residual"
    assert S.read(odd(np_odd=(5, 4), npo_odd=(6, 7)), stats())["reading"].startswith("a residual remains")
    r = S.read(odd(np_odd=(0, 5)), stats())
    assert r["class"]["NP"] == "partly" and r["reading"] == "the synchronous loop plus the output wait removes the residual"
    r = S.read(odd(np_odd=(0, 5), npo_odd=(5, 0)), stats())
    assert r["reading"] == "partly: NP partly, NPO partly"
    r = S.read(odd(np_odd=(5, 5), npo_odd=(0, 5)), stats())
    assert r["reading"] == "partly: NP leaks, NPO partly"
    assert S.read(odd(np_odd=(1, 2)), stats())["class"]["NP"] == "clean"          # <= LEAK_MAX
    assert S.read(odd(np_odd=(3, 2)), stats())["class"]["NP"] == "partly"         # 3 > LEAK_MAX in one pass only
    assert S.read(odd(np_odd=(3, 3)), stats())["class"]["NP"] == "leaks"


def test_validity_gates():
    for arm, n in (("D_a", 9), ("D_b", 9), ("C_a", 2), ("C_b", 2)):
        st = stats(); st[arm] = S.arm_stats(rows(20, n))
        assert S.read(odd(), st)["reading"] == "no reading", arm
    assert S.read(odd(), stats(), threads={"NPO_a": False})["reading"] == "no reading"
    assert S.read(odd(), stats(), flags={"C_b": False})["reading"] == "no reading"
    r = S.read(odd(), stats(), flags={"NPO_b": False})
    assert r["reading"] == "void: NPO"


def test_odd_calls_skips_first_two_failed_and_unknown_prompts():
    ref = {0: '[1]', 1: '[1]'}
    mk = lambda i, t, st="ok": {"id": i, "status": st, "tokens": t}
    rws = [mk(0, [9]), mk(0, [9]), mk(0, [1]), mk(1, [2]), mk(1, [1], "fail"), mk(7, [3]), mk(1, [1])]
    r = S.odd_calls(rws, {k: __import__("json").dumps([1]) for k in ref})
    assert r["calls"] == 3 and r["odd"] == 1 and r["at"] == [1]
    import pytest
    with pytest.raises(ValueError):
        S.reference([[mk(0, [1])] * 4, [mk(0, [2])] * 4])


def test_flags():
    npo = "nd pipe: ND_NOPIPE=1 (pipeline forced off)\nnd line: ND_LINE=out bits=256 (..)\n"
    np_ = "nd pipe: ND_NOPIPE=1 (pipeline forced off)\nnd line: ND_LINE=(unset) bits=0 (..)\n"
    d = "nd pipe: ND_NOPIPE=(unset) (pipeline as solved)\nnd line: ND_LINE=(unset) bits=0 (..)\n"
    assert S.flags_ok(npo, "NPO_a") and not S.flags_ok(npo, "NP_a") and not S.flags_ok(npo, "D_a")
    assert S.flags_ok(np_, "NP_b") and not S.flags_ok(np_, "NPO_b") and not S.flags_ok(np_, "C_a")
    assert S.flags_ok(d, "D_b") and S.flags_ok(d, "C_a") and not S.flags_ok("", "D_a")


def test_env_whitelist_and_driver():
    import re
    from pathlib import Path
    from bench import board
    for e in S.ENV.values():
        if e:
            cmd = board.lane_command("npu", "x.gguf", nd_env=e.split())
            assert all(x + " " in cmd for x in e.split())
    src = Path(__file__).resolve().parents[1].joinpath("results/nd/run_m9_s173.sh").read_text()
    specs = re.findall(r'"([A-Z]+_[ab]) ([a-z]+)"', src)
    assert tuple(a for a, _ in specs) == S.ARMS
    m = {"none": "D", "cap": "C", "np": "NP", "npo": "NPO"}
    assert all(m[v] == S.cls_of(a) for a, v in specs)
    assert "reps=15" in src and "reps=5" in src


def test_driver_launches_the_registered_env_and_the_line_bit_is_out():
    import re
    from pathlib import Path
    src = Path(__file__).resolve().parents[1].joinpath("results/nd/run_m9_s173.sh").read_text()
    envs = dict(re.findall(r'\[\[ \$v == (\w+) \]\] && \{? ?envs="([^"]*)"', src))
    assert envs == {"cap": S.ENV["C"], "np": S.ENV["NP"], "npo": S.ENV["NPO"]}       # what the driver really starts, arm by arm
    # ND_LINE names its hand-off by the patch's bit map (paper_nd/patches/s165_line: 64 dma, 128 deq, 256 out, 512 act);
    # the scorer demands bits=256 in the NPO lane log, so the env must name "out", not another hand-off
    bit = {"dma": 64, "deq": 128, "out": 256, "act": 512}[re.search(r"ND_LINE=(\w+)", S.ENV["NPO"]).group(1)]
    assert bit == 256 and S.flags_ok("nd pipe: ND_NOPIPE=1 (pipeline forced off)\nnd line: ND_LINE=out bits=%d (..)\n" % bit, "NPO_a")

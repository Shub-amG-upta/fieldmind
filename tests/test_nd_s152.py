"""M9-S152 scorer (bench/nd_s152.py) on synthetic rows and lane-log lines."""
from bench import nd_s152 as S
from tests.test_nd_s135 import rows


def stats(d=20, w=0, b=20, c=0):
    v = {"D": d, "W": w, "B": b, "C": c}
    return {arm: S.arm_stats(rows(20, v[arm[0]])) for arm in S.ARMS}


def cnt(d_run=5):
    return {a: {"run": d_run if a[0] == "D" else 0, "any": d_run, "lines": 1} for a in S.ARMS}


def test_combined_readings():
    assert S.read(stats(w=0), cnt(5))["reading"].startswith("the race is a work-queue worker re-running")
    assert S.read(stats(w=0), cnt(0))["reading"].startswith("W removes it but no re-run was counted")
    assert S.read(stats(w=20), cnt(5))["reading"].startswith("re-runs happen but are not the cause")
    assert S.read(stats(w=20), cnt(0))["reading"] == "the work-queue re-run hypothesis is refuted"
    assert S.read(stats(w=3), cnt(5))["reading"] == "partly: W partly"          # 3 varying, share 0.985
    r = S.read(stats(w=0, b=0), cnt(5))
    assert r["class"] == {"once": "fixes it", "cbar": "fixes it"} and r["R_cbar"] == "a consumer-side barrier removes it"
    assert S.read(stats(), cnt(5))["R_cbar"] == "a consumer-side barrier does not remove it"


def test_validity_gates():
    assert S.read(stats(d=9), cnt())["reading"] == "no reading"
    assert S.read(stats(c=2), cnt())["reading"] == "no reading"
    assert S.read(stats(), cnt(), threads={"W_a": False})["reading"] == "no reading"
    assert S.read(stats(), cnt(), bits={"D_b": False})["reading"] == "no reading"    # D / C must not carry a flag
    r = S.read(stats(), cnt(), bits={"W_a": False})
    assert "W_a" in r["void_arms"] and r["reading"] == "W arm void"


def test_counter_and_bits_parsing():
    log = "x\nnd wq: ND_WQ_ONCE=1 ND_WQ_CBAR=(unset) bits=8 (8 once, 16 cbar)\nnd wqdup: run 3 any 4\nnd wqdup: run 7 any 9\n"
    assert S.counters(log) == {"run": 7, "any": 9, "lines": 2}                    # last line: counters are cumulative
    assert S.counters("nothing") == {"run": 0, "any": 0, "lines": 0}
    assert S.bits_ok(log, "W_a") and not S.bits_ok(log, "D_a") and not S.bits_ok(log, "B_b")
    assert not S.bits_ok("no line", "D_a")                                          # missing line = not checked = void
    assert S.bits_ok("nd wq: ND_WQ_ONCE=(unset) ND_WQ_CBAR=1 bits=16 (8 once, 16 cbar)", "B_a")


def test_one_counted_rerun_is_enough():
    """The registered counter reading is > 0 vs = 0: a single re-run in one D pass counts."""
    c = cnt(0)
    c["D_b"] = {"run": 1, "any": 1, "lines": 1}
    r = S.read(stats(w=0), c)
    assert r["D_reruns"] == 1 and r["R2_counter"] == "workers re-run tasks at the default"
    assert r["reading"].startswith("the race is a work-queue worker re-running")

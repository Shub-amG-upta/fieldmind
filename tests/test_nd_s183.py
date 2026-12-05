"""M9-S183 / S184: the scorer (bench/nd_s183.py) on synthetic arms, and the arm runner (bench/nd_s183_run.py) end to end on a fake llama-server."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools" / "ndguard")); sys.path.insert(0, str(ROOT / "tools" / "ndguard" / "tests"))
from bench import nd_s183 as S, nd_s183_run as RUN  # noqa: E402
from ndguard.client import chat_call  # noqa: E402
from test_p2 import Fake  # noqa: E402

LOG_FIX = "ggml-hex: HTP0 hwinfo: threads 4, hvx 4\nnd hmxcap: HMX matmuls use 1 HVX threads (session 4, ND_HMX_NHVX=1, ND_HMX_MATCH=(all))\nload_tensors: offloaded 29/29 layers to GPU\nload_tensors:         HTP0 model buffer size =  1911.90 MiB\n"
LOG_DEF = LOG_FIX.replace("use 1 HVX", "use 4 HVX").replace("NHVX=1", "NHVX=0")


# ---------------------------------------------------------------- synthetic arms for the scorer
def row(pid, rec, block, status="ok"):
    return {"id": pid, "block": block, "status": status, "tokens": [{"id": 1, "logprob": rec, "top": {}}] if status == "ok" else [], "latency_ms": 3000.0}


def arm_rows(changed_in=(), vary=False):
    """5 blocks x 20 prompts; calls in blocks listed in changed_in differ from the fix record (unique per call); vary=True makes every call unique."""
    out, n = [], 0
    for b in range(S.BLOCKS):
        for p in range(S.PROMPTS):
            n += 1
            ch = vary or b in changed_in
            out.append(row(str(p), -1.0 - (0.001 * n if ch else 0.0), b))
    return out


def ev(block, switched=False, differing=0, canaries=1):
    return {"block": block, "switched": switched, "canary_equal": differing == 0, "canaries": canaries, "canaries_differing": differing}


def g_events(sw=None, canaries=1):
    return [ev(b, switched=(b == sw), differing=(1 if (sw is None or b <= sw) and sw is not None and b == sw else 0), canaries=canaries) for b in range(S.BLOCKS)]


def world(g1_sw=0, g3_sw=0, d_vary=True, false_alarm=False, g1_after=(), g3_after=(), d_k=None, g3b_sw="same"):
    """changed calls: a G arm is changed in blocks before its switch block, plus any blocks listed in g*_after (a leak after the switch)."""
    rows, events, lanes = {}, {}, {}
    for a in S.ARMS:
        kind = S.RUN_KIND(a) if hasattr(S, "RUN_KIND") else a.split("_")[0]
        sw = g1_sw if kind == "G1" else (g3b_sw if (g3b_sw != "same" and a.endswith("_b")) else g3_sw) if kind == "G3" else None
        if kind in ("C", "G1c"):
            rows[a] = arm_rows()
        elif kind == "D":
            rows[a] = arm_rows(vary=d_vary) if d_k is None else [r if int(r["id"]) >= d_k else row(r["id"], r["tokens"][0]["logprob"] - 0.001 * (i + 1), r["block"]) for i, r in enumerate(arm_rows())]
        else:
            extra = g1_after if kind == "G1" else g3_after
            rows[a] = arm_rows(changed_in=set(range(0, S.BLOCKS if sw is None else sw)) | set(extra))
        if kind in ("G1", "G3"):
            events[a] = g_events(sw, canaries=3 if kind == "G3" else 1)
            lanes[a] = [LOG_DEF] + ([LOG_FIX] if sw is not None else [])
        elif kind == "G1c":
            events[a] = [ev(b, differing=1 if (false_alarm and b == 2) else 0) for b in range(S.BLOCKS)]
            lanes[a] = [LOG_FIX]
        else:
            events[a] = []
            lanes[a] = [LOG_FIX if kind == "C" else LOG_DEF]
    checks = {"pkg_ok": {a: True for a in S.ARMS}, "ndguard_commit": "abc123", "ndguard_clean": True}
    return rows, events, lanes, checks


def score(w, threads=4):
    return S.score(*w[:3], threads, w[3])


def test_everything_works_when_the_guard_switches_at_the_first_check():
    r = score(world(g1_sw=0, g3_sw=0))
    assert r["R1_G1"] == "the guard works" and r["R1_G3"] == "the guard works" and r["R2"] == "no difference shown"
    assert r["R3_false_alarms"] == "no false alarms in 10 checks" and r["R4_baseline"] == "the default varies" and r["R5_kit"] == "the kit's fix holds"
    a = r["arms"]["G1_a"]
    assert a["sw_check"] == 1 and a["exposure"] == 0 and a["after_varying"] == 0 and a["restarts"] == 1


def test_switch_at_the_third_check_is_partial_and_exposure_is_counted():
    r = score(world(g1_sw=2, g3_sw=0))
    assert r["R1_G1"] == "partial" and r["R1_G3"] == "the guard works"
    assert r["arms"]["G1_a"]["sw_check"] == 3 and r["arms"]["G1_a"]["exposure"] == 40 and r["arms"]["G1_a"]["exposure_blocks"] == 2
    assert r["R2"] == "3 canaries detect earlier"


def test_never_switching_or_leaking_after_the_switch_is_not_working():
    assert score(world(g1_sw=None))["R1_G1"] == "the guard does not work"
    leak = score(world(g1_sw=0, g1_after=(3,)))                 # block 3 changed after the switch: 20 prompts vary
    assert leak["R1_G1"] == "the guard does not work" and leak["arms"]["G1_a"]["after_varying"] == 20


def test_one_prompt_varying_after_the_switch_still_works():
    w = world(g1_sw=0)
    rows = w[0]["G1_a"]; rows[50] = row(rows[50]["id"], -1.5, rows[50]["block"])           # one changed call
    w[0]["G1_b"] = list(rows)
    assert score(w)["R1_G1"] == "the guard works" and score(w)["arms"]["G1_a"]["after_varying"] == 1
    rows[51] = row(rows[51]["id"], -1.6, rows[51]["block"])                                # a second prompt varies: 2 -> partial
    assert score(w)["R1_G1"] == "partial" and score(w)["arms"]["G1_a"]["after_varying"] == 2
    rows[52] = row(rows[52]["id"], -1.7, rows[52]["block"])                                # a third prompt varies: 3 -> does not work
    assert score(w)["R1_G1"] == "the guard does not work" and score(w)["arms"]["G1_a"]["after_varying"] == 3


def test_three_canaries_later_than_one_do_not_help():
    assert score(world(g1_sw=0, g3_sw=2))["R2"] == "3 canaries do not help"


def test_false_alarms_are_counted_on_the_fixed_start_arms():
    r = score(world(false_alarm=True))
    assert r["R3_false_alarms"] == "false alarms: 2 of 10"


def test_baseline_thresholds_are_exact():
    assert score(world(d_k=3))["R4_baseline"] == "the default varies"
    assert score(world(d_k=2))["R4_baseline"] == "partly"
    assert score(world(d_k=1))["R4_baseline"] == "the default repeats"
    assert score(world(d_k=1))["R1_G1"].startswith("no reading: the default did not vary")
    assert score(world(d_k=2))["R1_G1"] == "the guard works"                       # "partly" is not "repeats": the guard readings stand


def test_never_switching_counts_as_one_check_past_the_last_block():
    r = score(world(g1_sw=None, g3_sw=4))
    assert r["arms"]["G1_a"]["sw_check"] == 6 and r["arms"]["G3_a"]["sw_check"] == 5
    assert r["R2"] == "3 canaries detect earlier"


def test_three_canaries_later_in_one_pass_only_do_not_help():
    r = score(world(g1_sw=0, g3_sw=2, g3b_sw=0))                                # pass a: G3 later; pass b: equal
    assert r["R2"] == "3 canaries do not help"


def test_default_that_repeats_gives_no_reading():
    r = score(world(d_vary=False))
    assert r["R4_baseline"] == "the default repeats" and r["R1_G1"].startswith("no reading: the default did not vary")


def test_invalid_when_fix_records_disagree_or_logs_or_checks_fail():
    w = world(); w[0]["C_a"][5] = row(w[0]["C_a"][5]["id"], -7.0, 0)
    assert score(w)["reading"].startswith("no reading: invalid (V1")
    w = world(); w[2]["D_a"] = [LOG_FIX]                         # the default arm shows the fix ON
    assert "V3_lane_logs" in score(w)["reading"]
    w = world(); w[2]["G1_a"] = [LOG_DEF]                        # switched but no second segment
    assert "V4" in score(w)["reading"]
    w = world(); w[3]["pkg_ok"]["C_b"] = False
    assert "V2" in score(w)["reading"]
    w = world(); w[3]["ndguard_clean"] = False
    assert "V5" in score(w)["reading"]
    assert "V3_lane_logs" in score(world(), threads=6)["reading"]


# ---------------------------------------------------------------- the runner, end to end on a fake server
class FakeOps:
    def __init__(self, fake):
        self.fake, self.url, self.starts, self.stops = fake, fake.url, [], 0

    def start(self, env):
        self.starts.append(list(env)); self.fake.capped = "ND_HMX_NHVX=1" in env; self.fake.n = 0

    def stop(self): self.stops += 1
    def log(self): return LOG_FIX if self.fake.capped else LOG_DEF
    def temp(self): return 41.0


def block_fn(url, arm, k):
    return [chat_call(url, {"prompt": f"p{i}", "max_tokens": 5}) | {"id": str(i)} for i in range(20)]


DOC = {"requests": [{"prompt": f"canary{i}", "max_tokens": 5, "grammar": None, "id": i} for i in range(3)]}


def run_all(tmp_path, fake, **kw):
    for a in S.ARMS:
        ops = FakeOps(fake)
        RUN.run_arm(a, tmp_path, ops, DOC, block_fn, call_fn=chat_call, **kw)
    (tmp_path / "driver_checks.json").write_text(json.dumps({"pkg_ok": {a: True for a in S.ARMS}, "ndguard_commit": "abc", "ndguard_clean": True}))


def test_runner_end_to_end_and_the_scorer_reads_it(tmp_path):
    f = Fake()
    try:
        run_all(tmp_path, f)
        r = S.read_dir(tmp_path, 4)
        assert r["reading"].startswith("G1: the guard works; G3: the guard works; no difference shown; no false alarms in 10 checks"), r["reading"]
        assert r["arms"]["G1_a"]["sw_check"] == 1 and r["arms"]["D_a"]["prompts_varying"] == 20 and r["arms"]["C_a"]["prompts_varying"] == 0
        assert (tmp_path / "G3_a.seg1.lane.log").exists() and not (tmp_path / "C_a.seg1.lane.log").exists() and (tmp_path / "G1c_b.done").exists()
        assert len(S.load(tmp_path / "G3_a.jsonl")) == 100 and len(S.load(tmp_path / "G3_a.events.jsonl")) == 5
        assert S.load(tmp_path / "G3_a.events.jsonl")[0]["canaries"] == 3
    finally:
        f.close()


def test_runner_arm_kinds_start_with_the_right_environment(tmp_path):
    f = Fake()
    try:
        starts = {}
        for a in ("C_a", "D_a", "G1_a", "G1c_a"):
            ops = FakeOps(f); RUN.run_arm(a, tmp_path, ops, DOC, block_fn); starts[a] = ops.starts
        assert starts["C_a"] == [["ND_HMX_NHVX=1"]] and starts["G1c_a"] == [["ND_HMX_NHVX=1"]]
        assert starts["D_a"] == [[]] and starts["G1_a"] == [[], ["ND_HMX_NHVX=1"]]            # default, then the guard's restart
    finally:
        f.close()


def test_runner_sends_two_warmup_calls_after_the_first_start(tmp_path):
    f = Fake(varies=False)
    try:
        ops = FakeOps(f)
        RUN.run_arm("D_a", tmp_path, ops, DOC, block_fn, blocks=1)
        assert f.n == RUN.WARMUP + 20 and RUN.WARMUP == 2
    finally:
        f.close()


def test_runner_never_overwrites_an_arm_and_rejects_unknown_arms(tmp_path):
    f = Fake()
    try:
        RUN.run_arm("D_a", tmp_path, FakeOps(f), DOC, block_fn, blocks=1)
        with pytest.raises(RuntimeError):
            RUN.run_arm("D_a", tmp_path, FakeOps(f), DOC, block_fn, blocks=1)
        with pytest.raises(ValueError):
            RUN.run_arm("X_a", tmp_path, FakeOps(f), DOC, block_fn)
    finally:
        f.close()


def test_guard_error_is_recorded_and_the_arm_stops(tmp_path):
    f = Fake()
    try:
        ops = FakeOps(f); ops.log = lambda: "load_tensors: offloaded 29/29 layers to GPU\n"     # a build without the fix line
        r = RUN.run_arm("G1_a", tmp_path, ops, DOC, block_fn)
        assert r["error"] and "NoFixInBuild" in r["error"] and len(S.load(tmp_path / "G1_a.events.jsonl")) == 1
        assert "guard error" in (tmp_path / "G1_a.done").read_text()
    finally:
        f.close()

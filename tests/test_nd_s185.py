"""M9-S185: the scorer (bench/nd_s185.py) on synthetic arms and the runner (bench/nd_s185_run.py) with a fake board."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bench import nd_s185 as S, nd_s185_run as R  # noqa: E402

LOG = "ggml-hex: HTP0 hwinfo: threads 6, hvx 6\nload_tensors: offloaded 27/27 layers to GPU\nload_tensors:         HTP0 model buffer size =  680.82 MiB\n"


def row(pid, rec):
    return {"id": str(pid), "status": "ok", "tokens": [{"id": 1, "logprob": rec, "top": {}}], "latency_ms": 1000.0}


def rows(k_varying=0, per=5, slow=1.0):
    """20 prompts x 5 calls; the first k_varying prompts have unique records in every call, the rest repeat."""
    out, n = [], 0
    for rep in range(per):
        for p in range(20):
            n += 1
            rec = -1.0 - (0.001 * n if p < k_varying else 0.0)
            out.append(row(p, rec) | {"latency_ms": 1000.0 * slow})
    return out


def world(d4c=20, dhc=0, d4h=20, dhh=0, hot=76.0, cool=38.0, slow_h=1.7):
    ks = {"D4c": d4c, "Dhc": dhc, "D4h": d4h, "Dhh": dhh}
    rs, starts = {}, {}
    for a in S.ARMS:
        k, f, cond, _ = S.parts(a)
        stem = a.split("_")[0]
        rs[a] = rows(0 if k == "C" else ks[stem], slow=slow_h if f == "h" else 1.0)
        starts[a] = hot if cond == "hot" else cool
    return rs, {a: LOG for a in S.ARMS}, starts


def sc(w, threads=6):
    return S.score(*w, threads)


def test_arm_names_parse():
    assert S.parts("C4_a") == ("C", "4", "fix", "a") and S.parts("Dhh_b") == ("D", "h", "hot", "b") and S.parts("D4c_a") == ("D", "4", "cool", "a")
    assert len(S.ARMS) == 12 and S.ARMS == tuple(S.ARMS[:6]) + tuple(S.ARMS[6:])


def test_f16_repeats_when_hot_while_the_control_varies():
    r = sc(world())
    assert r["R1_control"] == "the control varies" and r["R2_F16_hot"] == "F16 repeats when hot"
    assert r["levels"]["Q4_0 hot"] == "varies" and r["levels"]["F16 cool"] == "repeats"
    assert r["R3_reported"]["median_s_F16_over_Q4_0"] == 1.7


def test_f16_varies_when_hot():
    assert sc(world(dhh=20))["R2_F16_hot"] == "F16 varies when hot"
    assert sc(world(dhh=3))["R2_F16_hot"] == "F16 varies when hot"        # exactly the registered minimum


def test_partly_between_the_thresholds():
    assert sc(world(dhh=2))["R2_F16_hot"] == "partly" and sc(world(dhh=1))["R2_F16_hot"] == "F16 repeats when hot"


def test_control_that_does_not_vary_gives_no_reading():
    r = sc(world(d4h=2))
    assert r["R1_control"] == "no reading: the control did not vary" and r["R2_F16_hot"].startswith("no reading")


def test_one_pass_below_the_minimum_is_not_varies():
    w = world()
    w[0]["D4h_b"] = rows(2)                                     # control: pass a 20, pass b 2 -> partly, not varies
    assert sc(w)["R1_control"].startswith("no reading")


def test_hot_arm_that_is_not_hot_or_cool_arm_that_is_not_cool_is_invalid():
    assert "V3" in sc(world(hot=74.4))["reading"]
    assert sc(world(hot=74.5))["reading"].startswith("the control varies")
    assert "V3" in sc(world(cool=42.1))["reading"] and sc(world(cool=42.0))["reading"].startswith("the control varies")
    w = world(); w[2]["Dhh_a"] = None
    assert "V3" in sc(w)["reading"]


def test_invalid_when_fix_records_disagree_or_the_lane_is_wrong():
    w = world(); w[0]["Ch_a"][3] = row(3, -9.0)
    assert "V1" in sc(w)["reading"]
    w = world(); w[1]["D4c_a"] = LOG.replace("27/27", "26/27")
    assert "V2" in sc(w)["reading"]
    assert "V2" in sc(world(), threads=4)["reading"]


def test_thresholds_are_the_registered_ones():
    assert (S.HOT_C, S.COOL_C, S.VARIES_MIN, S.REPEAT_MAX) == (74.5, 42.0, 3, 1)
    assert S.level(3, 3) == "varies" and S.level(3, 2) == "partly" and S.level(1, 1) == "repeats" and S.level(2, 1) == "partly"


# ---------------------------------------------------------------- runner
class FakeOps:
    def __init__(self, temps):
        self.temps, self.i, self.starts, self.stops, self.url = list(temps), 0, [], 0, "http://x"

    def temp(self):
        v = self.temps[min(self.i, len(self.temps) - 1)]; self.i += 1; return v

    def start(self, model, env): self.starts.append((model, list(env)))
    def stop(self): self.stops += 1
    def log(self): return LOG


DOC = {"requests": [{"prompt": "p", "max_tokens": 5, "grammar": None, "id": i} for i in range(20)]}


def block_fn(url, arm, k):
    return [row(i, -1.0) for i in range(100)]


def test_heat_phase_stops_when_hot_and_counts_passes():
    ops = FakeOps([40.0, 50.0, 60.0, 70.0, 75.0, 99.0])
    clock = iter(range(0, 1000, 10)).__next__
    rec = R.heat_phase(ops, "m.gguf", block_fn, clock=lambda: clock())
    assert rec["reached"] and rec["passes"] == 3 and ops.starts == [("m.gguf", [])] and ops.stops == 1


def test_heat_phase_gives_up_after_the_time_limit():
    ops = FakeOps([40.0])
    t = iter(range(0, 100000, 400)).__next__
    rec = R.heat_phase(ops, "m.gguf", block_fn, clock=lambda: t())
    assert not rec["reached"] and 1 <= rec["passes"] <= 3 and rec["seconds"] >= R.HEAT_MAX_S


def test_heat_phase_refuses_to_start_at_the_safety_limit():
    ops = FakeOps([95.0])
    with pytest.raises(RuntimeError):
        R.heat_phase(ops, "m.gguf", block_fn)
    assert ops.starts == []


def test_arm_kinds_start_with_the_right_model_and_environment(tmp_path):
    for arm, want in (("C4_a", ("gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", ["ND_HMX_NHVX=1"])), ("Ch_a", ("gemma-3-1b-it-qat-F16.gguf", ["ND_HMX_NHVX=1"])),
                      ("Dhc_a", ("gemma-3-1b-it-qat-F16.gguf", [])), ("D4c_a", ("gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf", []))):
        ops = FakeOps([38.0]); r = R.run_arm(arm, tmp_path, ops, DOC, block_fn, lambda u, q: {})
        assert ops.starts == [want] and r["rows"] == 100 and (tmp_path / f"{arm}.done").exists()


def test_hot_arm_heats_first_then_starts_the_arm_and_logs_its_start_temperature(tmp_path):
    ops = FakeOps([60.0, 76.0, 76.5, 77.0])
    r = R.run_arm("Dhh_a", tmp_path, ops, DOC, block_fn, lambda u, q: {}, heat=lambda o, m, b: {"reached": True, "start_c": 60.0})
    s = json.loads((tmp_path / "Dhh_a.start.json").read_text())
    assert s["heat_phase"]["reached"] and s["cpu_max_c"] == 60.0 and r["start_c"] == 60.0


def test_runner_sends_two_warmups_and_never_overwrites(tmp_path):
    calls = []
    R.run_arm("D4c_a", tmp_path, FakeOps([38.0]), DOC, block_fn, lambda u, q: calls.append(q) or {})
    assert len(calls) == 2 == R.WARMUP
    with pytest.raises(RuntimeError):
        R.run_arm("D4c_a", tmp_path, FakeOps([38.0]), DOC, block_fn, lambda u, q: {})


def test_full_run_through_the_scorer(tmp_path):
    for a in S.ARMS:
        k, f, cond, _ = S.parts(a)
        vary = (k == "D" and not (f == "h")) or False
        def blk(url, arm, kk, vary=vary):
            return [row(i % 20, -1.0 - (0.001 * i if vary and (i % 20) < 20 else 0.0)) for i in range(100)]
        ops = FakeOps([76.0 if cond == "hot" else 38.0])
        R.run_arm(a, tmp_path, ops, DOC, blk, lambda u, q: {}, heat=lambda o, m, b: {"reached": True})
    r = S.read_dir(tmp_path, 6)
    assert r["reading"] == "the control varies; F16 repeats when hot", r


def test_changed_calls_are_counted_for_default_arms_only():
    r = sc(world())
    assert r["arms"]["D4c_a"]["changed"] == 100 and r["arms"]["Dhc_a"]["changed"] == 0
    assert r["arms"]["C4_a"]["changed"] is None and r["arms"]["Ch_b"]["changed"] is None


def test_a_fix_arm_with_missing_prompts_is_invalid():
    w = world(); w[0]["C4_a"] = [r for r in w[0]["C4_a"] if int(r["id"]) != 7]; w[0]["C4_b"] = [r for r in w[0]["C4_b"] if int(r["id"]) != 7]
    assert "V1" in sc(w)["reading"]


def test_heat_phase_stops_at_exactly_the_target():
    ops = FakeOps([40.0, 74.5, 99.0])
    rec = R.heat_phase(ops, "m.gguf", block_fn, clock=iter(range(0, 1000, 10)).__next__)
    assert rec["reached"] and rec["passes"] == 0          # t0 = 40, then the first loop reading is 74.5 = the target: stop, no pass served


@pytest.mark.parametrize("arm", ["Dhc_a", "C4_a"])
def test_retry_gate_is_after_loading_and_warmup(tmp_path, arm):
    ops = FakeOps([42.0, 53.0, 56.0])
    events = []

    def warmup(*_):
        assert ops.starts
        events.append("warmup")
        ops.temp()

    def counted(*_):
        pytest.fail("A missed temperature gate must stop the arm before counting")

    with pytest.raises(R.BaselineTooWarm):
        R.run_arm(arm, tmp_path, ops, DOC, counted, warmup, baseline_c=55)
    start = json.loads((tmp_path / f"{arm}.start.json").read_text())
    assert start["cpu_max_c"] == 56.0 and start["baseline_max_c"] == 55
    assert events == ["warmup", "warmup"] and ops.stops == 1
    assert not (tmp_path / f"{arm}.jsonl").exists()


@pytest.mark.parametrize("temp", [None, 74.4, 95.0])
def test_retry_hot_gate_failure_does_not_request_baseline_fallback(tmp_path, temp):
    ops = FakeOps([65.0, 75.0, temp])
    with pytest.raises(RuntimeError) as err:
        R.run_arm("Dhh_a", tmp_path, ops, DOC, block_fn, lambda *_: {}, heat=lambda *_: {}, baseline_c=55)
    assert not isinstance(err.value, R.BaselineTooWarm)
    assert ops.stops == 1 and not (tmp_path / "Dhh_a.jsonl").exists()


def test_retry_scoring_requires_one_baseline_limit_and_complete_records(tmp_path):
    records, _, starts = world(cool=56.0)
    for arm in S.ARMS:
        (tmp_path / f"{arm}.jsonl").write_text("\n".join(map(json.dumps, records[arm])))
        (tmp_path / f"{arm}.lane.log").write_text(LOG)
        (tmp_path / f"{arm}.start.json").write_text(json.dumps({"cpu_max_c": starts[arm], "baseline_max_c": 60}))
    assert S.read_dir(tmp_path, 6, baseline_c=60)["R2_F16_hot"] == "F16 repeats when hot"
    assert "V3" in S.read_dir(tmp_path, 6, baseline_c=55)["reading"]
    (tmp_path / "Dhh_a.jsonl").write_text("\n".join(map(json.dumps, records["Dhh_a"][:-1])))
    assert "V4" in S.read_dir(tmp_path, 6, baseline_c=60)["reading"]


# M9-S185 r3: uncounted heat top-up after the warm-ups
def _hot_arm(tmp_path, temps, topup):
    seen = []
    def blk(url, arm, k):
        seen.append(arm); return [row(i % 20, -1.0) for i in range(100)]
    ops = FakeOps(temps)
    return seen, ops, (lambda: R.run_arm("D4h_b", tmp_path, ops, DOC, blk, lambda u, q: {},
                                         heat=lambda o, m, b: {"reached": True}, baseline_c=55, topup=topup))


def test_topup_lifts_a_cooled_hot_arm_over_the_gate_and_counts_only_the_arm(tmp_path):
    # safety check 40, post-load check 70, then the top-up reads 71.9 (below), 73.0, 75.0 (reached); start reads 75.5
    seen, ops, go = _hot_arm(tmp_path, [40.0, 70.0, 71.9, 73.0, 75.0, 75.5], topup=True)
    r = go()
    s = json.loads((tmp_path / "D4h_b.start.json").read_text())
    assert s["heat_topup"]["reached"] and s["heat_topup"]["passes"] == 2 and s["cpu_max_c"] >= R.HOT_C
    assert seen == ["heat", "heat", "D4h_b"] and r["rows"] == 100
    assert len((tmp_path / "D4h_b.jsonl").read_text().splitlines()) == 100


def test_without_topup_the_same_arm_fails_the_hot_gate(tmp_path):
    _, _, go = _hot_arm(tmp_path, [40.0, 70.0, 71.9], topup=False)
    with pytest.raises(RuntimeError, match="below"):
        go()


def test_topup_stops_at_the_safety_limit_and_the_arm_is_refused(tmp_path):
    seen, _, go = _hot_arm(tmp_path, [40.0, 70.0, 71.0, 96.0, 96.0], topup=True)
    with pytest.raises(RuntimeError, match="unsafe"):
        go()
    assert "D4h_b" not in seen


def test_topup_never_runs_on_a_cool_arm(tmp_path):
    seen = []
    def blk(url, arm, k):
        seen.append(arm); return [row(i % 20, -1.0) for i in range(100)]
    R.run_arm("D4c_a", tmp_path, FakeOps([38.0]), DOC, blk, lambda u, q: {}, baseline_c=55, topup=True)
    assert seen == ["D4c_a"]

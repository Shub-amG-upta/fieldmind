"""bench/benchmark.py (scripts/benchmark.sh) and the monitor's new columns.
Outcome-based: assertions on the folders and files a run leaves, and on what
the monitor builds from real (mock) tick records."""

import gzip
import json
import subprocess
import sys
from pathlib import Path

import pytest

from bench.stage_monitor_multi import build, cell, load_truth, running_scores, episode_dir

ROOT = Path(__file__).resolve().parent.parent
needs_dev = pytest.mark.skipif(not (ROOT / "data/episodes_dev/dev_C01_wet_coal").exists(),
                               reason="dev episodes not generated")


def bench(tmp_root, *args):
    """The runner on the mock backend, writing under a temporary results root."""
    code = ("import sys, bench.benchmark as b; from pathlib import Path; "
            f"b.ROOT_RESULTS = Path({str(tmp_root)!r}); sys.argv = ['benchmark.py', *{list(args)!r}]; "
            "raise SystemExit(b.main())")
    return subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True,
                          timeout=600)


@pytest.fixture(scope="module")
def first(tmp_path_factory):
    root = tmp_path_factory.mktemp("bench")
    p = bench(root, "t", "dev_C01_wet_coal", "ep_N01_normal", "--backend", "mock", "--plain")
    assert p.returncode == 0, p.stdout[-2000:] + p.stderr[-2000:]
    return root / "t", p


@needs_dev
def test_a_test_folder_holds_every_episode_and_the_settings(first):
    d, p = first
    names = sorted(x.name for x in d.iterdir())
    for ep in ("dev_C01_wet_coal", "ep_N01_normal"):
        for kind in ("summary.json", "run.json.gz", "log"):
            assert f"{ep}_multi.{kind}" in names
    assert "RESULTS.md" in names and "test.json" in names
    assert not [n for n in names if n.endswith(".ticks.jsonl") or n.startswith(".tmp_")]
    t = json.loads((d / "test.json").read_text())
    assert t["params"]["arch"] == "multi" and t["params"]["overlay"] == "configs/fast.yaml"
    assert [(r["stem"], r["status"]) for r in t["runs"]] == [
        ("dev_C01_wet_coal_multi", "done"), ("ep_N01_normal_multi", "done")]
    res = (d / "RESULTS.md").read_text()
    assert "MOCK backend" in res and res.count("\n| dev_C01_wet_coal | 1 |") == 1


@needs_dev
def test_summary_counts_match_the_saved_run(first):
    d, _ = first
    s = json.loads((d / "dev_C01_wet_coal_multi.summary.json").read_text())
    run = json.loads(gzip.decompress((d / "dev_C01_wet_coal_multi.run.json.gz").read_bytes()))
    envs = [e for a in run["assessments"] for e in a["envelopes"]]
    envs += [t["envelope"] for a in run["assessments"] for t in a["multi"]["text"]]
    assert s["calls"]["calls"] == len(envs) > 0
    assert s["calls"]["tokens_in"] == sum(e["tokens"]["prefill"] for e in envs)
    assert s["calls"]["ticks"] == len(run["assessments"])
    assert s["meta"]["energy_mwh"] is None and "MOCK" in s["meta"]["where"]


@needs_dev
def test_same_name_resumes_again_adds_and_other_settings_are_refused(first, tmp_path):
    d, _ = first
    root = d.parent
    p = bench(root, "t", "dev_C01_wet_coal", "--backend", "mock", "--plain")
    assert p.returncode == 0 and "skipped" in p.stdout
    assert not list(d.glob("dev_C01_wet_coal_multi_r2.*"))
    p = bench(root, "t", "dev_C01_wet_coal", "--backend", "mock", "--plain", "--again")
    assert p.returncode == 0, p.stderr[-1500:]
    assert (d / "dev_C01_wet_coal_multi_r2.summary.json").exists()
    assert (d / "dev_C01_wet_coal_multi.summary.json").exists()          # run 1 untouched
    p = bench(root, "t", "dev_C01_wet_coal", "--backend", "mock", "--plain",
              "--merge-rule", "tiebreak")
    assert p.returncode != 0 and "other settings" in p.stderr
    assert json.loads((d / "test.json").read_text())["params"]["merge_rule"] == "model"


def test_bad_names_and_unknown_episodes_are_refused_before_anything_runs(tmp_path):
    p = bench(tmp_path, "../x", "ep_N01_normal", "--backend", "mock")
    assert p.returncode != 0 and "test name" in p.stderr
    p = bench(tmp_path, "x", "ep_Z99_none", "--backend", "mock")
    assert p.returncode != 0 and "unknown episode" in p.stderr
    p = bench(tmp_path, "x", "ep_N01_normal", "--backend", "mock", "--arch", "single",
              "--mode", "realtime")
    assert p.returncode != 0 and "multi-agent only" in p.stderr
    assert not list(tmp_path.iterdir())


# ---------------------------------------------------------------- the monitor
def _records(d: Path, stem: str) -> list[dict]:
    return json.loads(gzip.decompress((d / f"{stem}.run.json.gz").read_bytes()))["assessments"]


@needs_dev
def test_per_tick_marks_add_up_to_the_evaluators_group_top1(first):
    d, _ = first
    recs = _records(d, "dev_C01_wet_coal_multi")
    truth = load_truth(episode_dir("dev_C01_wet_coal"))
    rows = build(recs, truth)["rows"]
    scored = [r["acc"] for r in rows if r["acc"]["scored"]]
    t2 = running_scores(recs, truth)["t2"]
    # a different route to the same number: marks counted tick by tick
    assert len(scored) == t2["n_scored"] > 0
    assert round(sum(a["pub"] in ("✓", "≈") for a in scored) / len(scored), 3) == t2["group_top1"]
    assert round(sum(a["bel"] in ("✓", "≈") for a in scored) / len(scored), 3) == t2["belief_group"]
    assert all(a["conf"] is not None for a in scored)
    assert all(r["acc"]["pub"] in ("", "pre") for r in rows if not r["acc"]["scored"])


@needs_dev
def test_cells_carry_each_calls_input_tokens(first):
    d, _ = first
    recs = _records(d, "dev_C01_wet_coal_multi")
    model = build(recs)
    envs = [e for a in recs for e in a["envelopes"]] + \
           [t["envelope"] for a in recs for t in a["multi"]["text"]]
    assert sum(j["in_tok"] for j in model["jobs"]) == sum(e["tokens"]["prefill"] for e in envs)
    r = next(r for r in model["rows"] if any(j["tick"] == r["tick"] and j["agent"] == "diag_heat"
                                             for j in model["jobs"]))
    j = next(j for j in model["jobs"] if j["tick"] == r["tick"] and j["agent"] == "diag_heat")
    assert f" {j['in_tok']}t" in cell(r, "diag_heat", model["jobs"], 0.0)


@needs_dev
def test_real_time_answers_get_the_tokens_of_their_own_envelope(tmp_path, monkeypatch):
    import run_demo
    monkeypatch.chdir(ROOT)
    live = tmp_path / "t.jsonl"
    monkeypatch.setattr(sys, "argv", [
        "run_demo.py", "--backend", "mock", "--arch", "multi", "--overlay", "configs/fast.yaml",
        "--mode", "realtime", "--tick-s", "0.02", "--episodes-dir", "data/episodes_dev",
        "--episode", "dev_C01_wet_coal", "--live-ticks", str(live), "--tag", "t",
        "--out", str(tmp_path)])
    run_demo.main()
    recs = [json.loads(x) for x in live.read_text().splitlines()]
    # every job the run collected has an envelope, stale ones included (dropping stale jobs here
    # but not their envelopes made this fail whenever a run produced a stale answer). A job that
    # finishes after the last tick is never collected: no verdict, no envelope, not compared.
    jobs = [j for j in build(recs)["jobs"] if j.get("verdict") is not None]
    envs = [e for a in recs for e in a["envelopes"]] + \
           [t["envelope"] for a in recs for t in a["multi"]["text"]]
    assert jobs and all(j["in_tok"] for j in jobs)
    assert sum(j["in_tok"] for j in jobs) == sum(e["tokens"]["prefill"] for e in envs)


@needs_dev
def test_single_agent_ticks_show_diagnosis_and_verifier_calls(tmp_path):
    p = bench(tmp_path, "s", "dev_A01_fcv_seize", "--arch", "single", "--backend", "mock",
              "--plain")
    assert p.returncode == 0, p.stderr[-1500:]
    recs = _records(tmp_path / "s", "dev_A01_fcv_seize_single")
    model = build(recs, load_truth(episode_dir("dev_A01_fcv_seize")))
    assert model["arch"] == "single"
    n_env = sum(e["agent"] in ("diagnostician", "verifier") for a in recs for e in a["envelopes"])
    assert len(model["jobs"]) == n_env > 0
    assert {j["agent"] for j in model["jobs"]} <= {"diagnostician", "verifier"}


# ---------------------------------------------------------------- --arch bev
@pytest.fixture(scope="module")
def bev(tmp_path_factory):
    root = tmp_path_factory.mktemp("bev")
    p = bench(root, "b", "dev_A01_fcv_seize", "--arch", "bev", "--backend", "mock", "--plain")
    assert p.returncode == 0, p.stdout[-2000:] + p.stderr[-2000:]
    return root / "b"


@needs_dev
def test_bev_arch_saves_bev_files_with_the_deciders_counts(bev):
    t = json.loads((bev / "test.json").read_text())
    p = t["params"]
    assert p["arch"] == "bev" and p["overlay"] == "configs/bev3.yaml" and p["bev_device"] == "npu"
    assert p["models"]["bev"] == "bev-decider-0.4B-backbone-Q8_0.gguf" and p["merge_rule"] == "hybrid"
    assert [(r["stem"], r["status"]) for r in t["runs"]] == [("dev_A01_fcv_seize_bev", "done")]
    s = json.loads((bev / "dev_A01_fcv_seize_bev.summary.json").read_text())
    run = json.loads(gzip.decompress((bev / "dev_A01_fcv_seize_bev.run.json.gz").read_bytes()))
    n_env = sum(e["agent"] == "decider" for a in run["assessments"] for e in a["envelopes"])
    # counted two ways: the agent's own counters and the envelopes in the run file
    assert s["calls"]["decider"]["calls"] == n_env == s["calls"]["by_agent"]["decider"]["calls"] > 0
    assert s["calls"]["decider"]["failed"] == 0
    assert s["meta"]["replay_reproduces_published"] is True
    res = (bev / "RESULTS.md").read_text()
    assert "decider calls / failed / rejected" in res and f"| {n_env} / 0 / 0 |" in res
    assert "| yes |" in res


@needs_dev
def test_bev_monitor_shows_the_decider_and_its_picks(bev):
    from bench.stage_monitor_multi import header
    recs = _records(bev, "dev_A01_fcv_seize_bev")
    truth = load_truth(episode_dir("dev_A01_fcv_seize"))
    model = build(recs, truth)
    assert model["arch"] == "bev" and "decide·bev" in header("bev") and "rule" in header("bev")
    jobs = [j for j in model["jobs"] if j["agent"] == "decider"]
    envs = [e for a in recs for e in a["envelopes"] if e["agent"] == "decider"]
    assert len(jobs) == len(envs) > 0
    assert sum(j["in_tok"] for j in jobs) == sum(e["tokens"]["prefill"] for e in envs)
    accepted = {c["evidence_tick"] for a in recs for c in a["multi"]["compact"]
                if c.get("agent") == "decider" and c.get("ranking")}
    scored = {r["tick"] for r in model["rows"] if r["acc"]["scored"]}
    # a dec mark on exactly the scored ticks with an accepted decider answer
    assert {r["tick"] for r in model["rows"] if r["dec"]} == accepted & scored
    assert any(r["rule"] for r in model["rows"])


def test_bev_settings_are_refused_where_they_do_not_fit(tmp_path):
    p = bench(tmp_path, "x", "ep_N01_normal", "--backend", "mock", "--overlay", "configs/bev3.yaml")
    assert p.returncode != 0 and "use --arch bev" in p.stderr
    p = bench(tmp_path, "x", "ep_N01_normal", "--backend", "mock", "--arch", "bev",
              "--overlay", "configs/v3.yaml")
    assert p.returncode != 0 and "decider on" in p.stderr
    p = bench(tmp_path, "x", "ep_N01_normal", "--backend", "mock", "--arch", "bev",
              "--mode", "realtime")
    assert p.returncode != 0 and "multi-agent only" in p.stderr
    assert not list(tmp_path.iterdir())


def test_a_failed_decider_call_rejects_the_run_a_gate_rejection_does_not():
    from bench.benchmark import decider_problem
    ok = {"by_agent": {}, "decider": {"calls": 12, "failed": 0, "rejected": 3}}
    assert decider_problem(ok) is None
    assert decider_problem({**ok, "decider": {"calls": 0, "failed": 0, "rejected": 0}}) is None
    assert "failed" in decider_problem({**ok, "decider": {"calls": 12, "failed": 1, "rejected": 0}})
    assert decider_problem({"by_agent": {}}) is not None


@needs_dev
def test_older_test_settings_are_unchanged_by_the_bev_arch(first):
    d, _ = first
    p = json.loads((d / "test.json").read_text())["params"]
    assert "bev_device" not in p and set(p["models"]) == {"npu", "cpu"}


# ---------------------------------------------------------------- unplug-safe resume, run log, bev ideas
def _bench_cmd(root, *args):
    code = ("import sys, bench.benchmark as b; from pathlib import Path; "
            f"b.ROOT_RESULTS = Path({str(root)!r}); sys.argv = ['benchmark.py', *{list(args)!r}]; "
            "raise SystemExit(b.main())")
    return [sys.executable, "-c", code]


@needs_dev
def test_a_stopped_again_round_resumes_with_only_the_unfinished_episodes(tmp_path):
    import signal
    import time
    eps = ["ep_N01_normal", "dev_C01_wet_coal", "ep_N02_normal"]
    assert subprocess.run(_bench_cmd(tmp_path, "r", *eps, "--backend", "mock", "--plain"),
                          cwd=ROOT, capture_output=True).returncode == 0
    p = subprocess.Popen(_bench_cmd(tmp_path, "r", *eps, "--backend", "mock", "--plain", "--again"),
                         cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    first = tmp_path / "r/ep_N01_normal_multi_r2.summary.json"
    t0 = time.time()
    while not first.exists() and time.time() - t0 < 300:
        time.sleep(0.2)
    p.send_signal(signal.SIGINT)                      # what Ctrl-C (or a pulled plug + stop) does
    p.wait(300)
    d = tmp_path / "r"
    assert sorted(x.name for x in d.glob("*_r2.summary.json")) == ["ep_N01_normal_multi_r2.summary.json"]
    out = subprocess.run(_bench_cmd(tmp_path, "r", *eps, "--backend", "mock", "--plain", "--again"),
                         cwd=ROOT, capture_output=True, text=True).stdout
    assert "already repeated in round 1" in out
    assert sorted(x.name for x in d.glob("*_r2.summary.json")) == sorted(f"{e}_multi_r2.summary.json" for e in eps)
    assert not list(d.glob("*_r3.*"))                 # nothing repeated twice
    log = [json.loads(x) for x in (tmp_path / "RUN_LOG.jsonl").read_text().splitlines()]
    ev = [x["event"] for x in log]
    assert ev.count("batch_start") == 3 and "batch_end" in ev and "round" in ev
    assert {x["episode"] for x in log if x["event"] == "episode_done"} == set(eps)
    assert any(x["event"] == "batch_end" and "Ctrl-C" in x["status"] for x in log)
    assert (tmp_path / "RUN_LOG.md").read_text().count("| r | batch_start |") == 3


@needs_dev
def test_bev_ideas_columns_match_the_runs_own_counters(tmp_path):
    p = subprocess.run(_bench_cmd(tmp_path, "i", "dev_A01_fcv_seize", "--overlay", "configs/bev_ideas.yaml",
                                  "--bev", "explain=shadow,unknown=shadow", "--backend", "mock", "--plain"),
                       cwd=ROOT, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr[-1500:]
    d = tmp_path / "i"
    run = json.loads(gzip.decompress((d / "dev_A01_fcv_seize_multi.run.json.gz").read_bytes()))
    per = run["multi"]["bev"]["per_idea"]
    calls = sum(v.get("calls", 0) for v in per.values())
    res = (d / "RESULTS.md").read_text()
    assert "bev idea calls / failed / rejected" in res and f"| {calls} / 0 / 0 |" in res and calls > 0
    for idea, v in per.items():
        assert f"| dev_A01_fcv_seize | 1 | {idea} | {v.get('calls', 0)} |" in res
    t = json.loads((d / "test.json").read_text())["params"]
    assert t["bev"] == "explain=shadow,unknown=shadow" and t["models"]["bev"].startswith("bev-decider")


def test_a_failed_bev_idea_call_makes_the_run_invalid():
    from bench.benchmark import decider_problem
    ok = {"by_agent": {}, "bev_ideas": {"explain": {"calls": 9, "failed": 0, "rejected": 2}}}
    assert decider_problem(ok, decider=False) is None
    bad = {"by_agent": {}, "bev_ideas": {"explain": {"calls": 9, "failed": 1}, "notes": {"calls": 2}}}
    assert "explain 1" in decider_problem(bad, decider=False)


def _runner(tmp_path, arch, overlay, monkeypatch):
    import argparse
    from bench import benchmark as b
    from run_demo import load_config
    cfg = load_config(str(ROOT / "configs/base.yaml"), "mock", str(ROOT / overlay))
    t = b.Test(tmp_path, "x", {"models": {"npu": "n.gguf", "cpu": "c.gguf", "bev": "b.gguf"}})
    args = argparse.Namespace(arch=arch, backend="llamaserver", plain=True, again=False, bev_device="npu",
                              max_reconnects=3, cool_margin=5.0, cool_max=0)
    return b, b.Runner(t, cfg, args, ["ep_N01_normal"])


def test_bev_runs_start_both_llama_lanes(tmp_path, monkeypatch):
    b, r = _runner(tmp_path, "bev", "configs/bev3.yaml", monkeypatch)
    started = []
    log = "load_tensors: offloaded 29/29 layers\nHTP0 model buffer size = 1911.90 MiB\n"
    monkeypatch.setattr(b.board, "stop_lanes", lambda *a, **k: "")
    monkeypatch.setattr(b.board, "start_lane", lambda lane, m, *a, **k: started.append(lane) or
                        {"url": "http://x", "board_log": "l"})
    monkeypatch.setattr(b.board, "wait_health", lambda *a, **k: 1.0)
    monkeypatch.setattr(b.board, "lane_log", lambda lane, *a, **k: log if lane == "npu" else "cpu lane\n")
    monkeypatch.setattr(b.board, "lane_health", lambda *a, **k: True)
    r.start_lanes("s")
    assert started == ["npu", "cpu"]                 # the verifier's CPU lane too


def test_an_unplugged_board_is_waited_for_and_the_episode_started_again(tmp_path, monkeypatch):
    b, r = _runner(tmp_path, "multi", "configs/v3.yaml", monkeypatch)
    r.board = False                                  # no real board steps in run()
    results = iter(["retry", True])
    calls = []
    monkeypatch.setattr(r, "episode", lambda ep: calls.append(ep) or next(results))
    present = iter([False, False, True])
    monkeypatch.setattr(r, "board_present", lambda: next(present))
    monkeypatch.setattr(b.time, "sleep", lambda s: None)
    monkeypatch.setattr(r.stop, "wait", lambda s: False)
    r.run()
    assert calls == ["ep_N01_normal", "ep_N01_normal"] and r.error is None
    ev = [json.loads(x)["event"] for x in (tmp_path / "RUN_LOG.jsonl").read_text().splitlines()]
    assert ev == ["board_lost", "board_back", "batch_end"]


def test_connection_failures_are_recognised_as_a_lost_board():
    from bench.benchmark import DISCONNECT
    assert DISCONNECT.search("http.client.RemoteDisconnected: Remote end closed connection without response")
    assert DISCONNECT.search("adb: no devices/emulators found")
    assert not DISCONNECT.search("ValueError: unknown merge rule")


# ---------------------------------------------------------- board resources
# (reports/monitor_board_resources.md)
def test_per_tick_resources_are_saved_from_the_pulled_sample_file(tmp_path):
    """Runner.tick_resources: the full samples.txt (board uptime) + the tick file
    (laptop wall_t) -> <stem>.tick_resources.jsonl and the per-episode numbers.
    Clock: laptop = uptime + 1000. Samples at uptime 100 and 102 -> laptop 1100,
    1102. Ticks published at 1100.5 (ran 1 s: window [1099.5, 1100.5]) and 1101.0."""
    from types import SimpleNamespace
    from bench.benchmark import Runner, _per_tick_cells
    (tmp_path / "e_multi.samples.txt").write_text(
        "T 100.0 1\nP llama-server 1 8080 0 0 512000\nZ cpu-0 45000\nZ nsp0 70000\n"
        "M 16000000 10000000\n"
        "T 102.0 2\nP llama-server 1 8080 0 0 563200\nZ cpu-0 47000\nZ nsp0 74000\n"
        "M 16000000 9000000\n")
    ticks = tmp_path / "e_multi.ticks.jsonl"
    ticks.write_text(json.dumps({"tick": 9, "wall_t": 1100.5, "tick_latency_ms": 1000.0}) + "\n"
                     + json.dumps({"tick": 10, "wall_t": 1101.0, "tick_latency_ms": 400.0}) + "\n")
    me = SimpleNamespace(test=SimpleNamespace(dir=tmp_path))
    pt = Runner.tick_resources(me, "e_multi", ticks, {"clock": {"laptop_minus_uptime_s": 1000.0}})
    rows = [json.loads(x) for x in (tmp_path / "e_multi.tick_resources.jsonl").read_text().splitlines()]
    # tick 9 holds the 1100 sample (45 / 70 C, 6000000 kB = 5859.4 MB in use, RSS 500 MB);
    # tick 10 has none of its own (the 1102 sample comes after it): carried, 1.0 s old
    assert [(r["tick"], r["own"], r["cpu_c"], r["npu_c"], r["mem_used_mb"], r["rss_mb"]) for r in rows] == [
        (9, True, 45.0, 70.0, 5859.4, {"npu": 500.0}), (10, False, 45.0, 70.0, 5859.4, {"npu": 500.0})]
    assert rows[1]["age_s"] == 1.0 and pt["ticks_with_own_sample"] == 1 and pt["sample_period_s"] == 2.0
    assert _per_tick_cells(pt) == ("45.0 → 45.0", "70.0 → 70.0", "5859 / 15625", "+0 / – / –", "1 / 2", "2.00")
    # no clock link: nothing is matched, and the reason is recorded
    assert "error" in Runner.tick_resources(me, "e_multi", ticks, {"clock": None})
    assert _per_tick_cells(None) == ("–",) * 6 and _per_tick_cells({"error": "x"}) == ("–",) * 6


@needs_dev
def test_a_mock_run_has_no_board_numbers(first):
    d, _ = first
    names = [x.name for x in d.iterdir()]
    assert not [n for n in names if "tick_resources" in n or "samples" in n or "resources.json" in n]
    meta = json.loads((d / "dev_C01_wet_coal_multi.summary.json").read_text())["meta"]
    assert meta["live_resources"] is False and meta["resources"] is None
    assert "°C cpu start" not in (d / "RESULTS.md").read_text()
def test_npu_lane_env_only_on_the_npu_lane_and_whitelisted(monkeypatch):
    """nd 7.1: ND_LANE_ENV reaches the NPU lane only; unset = no settings; outside the whitelist = refused."""
    import pytest
    from bench.benchmark import npu_lane_env
    monkeypatch.delenv("ND_LANE_ENV", raising=False)
    assert npu_lane_env("npu") == []
    monkeypatch.setenv("ND_LANE_ENV", "GGML_HEXAGON_NHVX=1")
    assert npu_lane_env("npu") == ["GGML_HEXAGON_NHVX=1"]
    assert npu_lane_env("cpu") == []
    monkeypatch.setenv("ND_LANE_ENV", "LD_PRELOAD=/x.so")
    with pytest.raises(ValueError):
        npu_lane_env("npu")


def test_npu_lane_pkg_default_is_stock_and_only_npu_takes_a_test_package(monkeypatch):
    """M9-S193: ND_LANE_PKG unset -> stock package (behaviour unchanged); set -> NPU lane only; only nd_m3/ folders."""
    import pytest
    from bench import benchmark, board
    monkeypatch.delenv("ND_LANE_PKG", raising=False)
    assert benchmark.npu_lane_pkg("npu") == board.DEVICE_PKG
    monkeypatch.setenv("ND_LANE_PKG", "/data/local/tmp/llm/nd_m3/pin-hmxcap")
    assert benchmark.npu_lane_pkg("npu") == "/data/local/tmp/llm/nd_m3/pin-hmxcap"
    assert benchmark.npu_lane_pkg("cpu") == board.DEVICE_PKG
    monkeypatch.setenv("ND_LANE_PKG", "/data/local/tmp/llm/nd_m3/../llama.cpp")
    with pytest.raises(SystemExit):
        benchmark.npu_lane_pkg("npu")

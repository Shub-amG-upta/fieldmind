"""bench/stage_monitor_multi.py: the multi-agent viewer reads a run's tick
file. Outcome-based: assertions on the rows, cells and lane lines it produces
from tick records shaped like the ones run_demo.py --live-ticks writes."""

from bench.stage_monitor_multi import build, cell, lane_now, render, UNUSED_MARK

PLACE = {"diag_water": "npu", "diag_heat": "npu", "verifier": "cpu", "text_reader": "cpu"}


def _tick(k, triage="WATCH", submitted=(), results=(), compact=(), text=()):
    return {"tick": k, "timestamp": f"2026-08-21T06:{k:02d}:00", "state": "DEVIATION",
            "triage": triage, "hypotheses": [{"cause": "cause A"}],
            "multi": {"p0_ms": 50.0, "submitted": list(submitted), "results": list(results),
                      "compact": list(compact), "text": list(text)}}


def _sent(job, agent, side, wall_s):
    return {"job": job, "agent": agent, "side": side, "wall_s": wall_s}


def _got(job, agent, tick, lane, start, finish, stale=False):
    return {"job_id": job, "agent": agent, "evidence_tick": tick, "lane": lane,
            "queue_wait_ms": 1.0, "start_s": start, "finish_s": finish, "stale": stale}


RECORDS = [
    _tick(9, triage="QUIET"),
    _tick(10, submitted=[_sent("j1", "diag_water", "water", 30.0)]),
    _tick(11, submitted=[_sent("j2", "diag_water", "water", 60.0),
                         _sent("j3", "verifier", "all", 60.0)],
          results=[_got("j1", "diag_water", 10, "npu", 30.0, 32.5)],
          compact=[{"agent": "diagnostician", "side": "water", "evidence_tick": 10,
                    "answer": {"r": [[1, [1]]]}},
                   {"agent": "merge", "reused": []}]),
    _tick(12, results=[_got("j2", "diag_water", 11, "npu", 60.0, 64.0),
                       _got("j3", "verifier", 11, "cpu", 60.0, 61.0)],
          compact=[{"agent": "diagnostician", "side": "water", "evidence_tick": 11},
                   {"agent": "verifier", "evidence_tick": 11, "answer": {"v": []}},
                   {"agent": "merge", "reused": ["heat"]}]),
    _tick(13, submitted=[_sent("j4", "diag_heat", "heat", 120.0)]),
]


def _cells(records, now_s, busy=None):
    m = build(records)
    return {r["tick"]: [cell(r, a, m["jobs"], now_s, busy)
                        for a in ("diag_water", "diag_heat", "verifier", "text_reader")]
            for r in m["rows"]}


def test_cells_show_each_jobs_time_and_what_the_gate_made_of_it():
    c = _cells(RECORDS, now_s=123.0)
    assert c[9] == ["—", "—", "—", "—"]                 # quiet tick
    assert c[10][0] == "2.5s✓"                           # well-formed answer, used
    assert c[11][0] == "4.0s✗" and c[11][2] == "1.0s✓"  # no answer record -> not usable
    assert c[12][1] == "reuse" and c[12][0] == "·"       # heat kept its earlier answer
    assert c[13][1] == "▶3s"                             # sent at 120.0, now 123.0


def test_a_job_shows_as_running_until_its_answer_is_in_the_file():
    before = _cells(RECORDS[:3], now_s=70.0)
    assert before[11][0] == "▶10s" and before[11][2] == "▶10s"
    assert _cells(RECORDS[:3], now_s=70.0, busy=False)[11][0] == "answered"
    assert _cells(RECORDS[:4], now_s=95.0)[11][0] == "4.0s✗"


def test_lane_line_names_the_oldest_job_out_on_that_lane():
    jobs = build(RECORDS[:3])["jobs"]
    text, working = lane_now("npu", jobs, PLACE, True, 61.5)
    assert working and "tick 11" in text and "water diagnosis" in text and "1.5 s ago" in text
    text, working = lane_now("cpu", jobs, PLACE, True, 61.5)
    assert working and "verifier" in text
    # the board says idle: the call is over, whatever the tick file still lacks
    text, working = lane_now("npu", jobs, PLACE, False, 61.5)
    assert not working and "answered" in text
    # two jobs out on one lane: the oldest is the one running, the other waits
    two = RECORDS + [_tick(14, submitted=[_sent("j5", "diag_water", "water", 150.0)])]
    text, working = lane_now("npu", build(two)["jobs"], PLACE, True, 151.0)
    assert working and "tick 13" in text and "heat diagnosis" in text and "+1 waiting" in text
    # nothing out on either lane after the answers arrived
    jobs = build(RECORDS[:4])["jobs"]
    assert lane_now("npu", jobs, PLACE, False, 95.0) == ("idle", False)
    assert lane_now("cpu", jobs, PLACE, None, 95.0) == ("idle", False)


def test_render_puts_units_and_ticks_on_one_screen():
    meta = {"episode": "ep_X", "tick_s": 30.0, "host": "laptop", "placement": PLACE,
            "models": {"npu": "Llama", "cpu": "Gemma"}, "poll": True, "last_tick": 139}
    out = render(build(RECORDS), meta, {"npu": True, "cpu": False}, 123.0, (200, 60),
                 colour=False)
    text = "\n".join(out)
    assert "tick 13 of 139" in text and "model calls answered 3 · still out 1" in text
    npu = next(l for l in out if l.startswith(" NPU"))
    assert "tick 13" in npu and "heat diagnosis" in npu and "running" in npu
    assert next(l for l in out if l.startswith(" CPU")).rstrip().endswith("idle")
    assert sum(l.lstrip().split(" ")[0].rstrip("•").isdigit() for l in out) == len(RECORDS)


# ---------------------------------------------------------------- back to back
def _lockstep_tick(k):
    """A lockstep tick: no `submitted`; job times in `results` are SIMULATED."""
    return {"tick": k, "timestamp": f"2026-08-21T06:{k:02d}:00", "state": "ALARM",
            "triage": "INVESTIGATE", "hypotheses": [{"cause": "cause A"}],
            "tick_latency_ms": 9000.0,
            "envelopes": [
                {"agent": "diagnostician", "status": "ok", "latency_ms": 2500.0, "backend": "npu"},
                {"agent": "diagnostician", "status": "invalid_schema", "latency_ms": 5200.0,
                 "backend": "npu"},
                {"agent": "verifier", "status": "ok", "latency_ms": 1300.0, "backend": "cpu"}],
            "multi": {"p0_ms": 60.0,
                      "results": [_got("j1", "diag_water", k, "npu", 1000.0, 1099.0),
                                  _got("j2", "diag_heat", k, "npu", 1099.0, 1150.0),
                                  _got("j3", "verifier", k, "cpu", 1150.0, 1190.0)],
                      "compact": [{"agent": "diagnostician", "side": "water", "evidence_tick": k,
                                   "answer": {"r": [[1, [1]]]}},
                                  {"agent": "diagnostician", "side": "heat", "evidence_tick": k},
                                  {"agent": "merge", "reused": []},
                                  {"agent": "verifier", "evidence_tick": k, "answer": {"v": []}}],
                      "text": [{"notefact": {"status": "rejected"},
                                "envelope": {"agent": "text_reader", "status": "ok",
                                             "latency_ms": 1800.0, "backend": "cpu"}}]}}


def test_back_to_back_cells_show_the_real_call_times_not_the_simulated_clock():
    from bench.stage_monitor_multi import is_lockstep
    recs = [_lockstep_tick(20)]
    assert is_lockstep(recs) and not is_lockstep(RECORDS)
    c = _cells(recs, now_s=0.0)
    # envelope latency_ms (2.5, 5.2, 1.3, 1.8 s), never results' 99 / 51 / 40 s
    assert c[20] == ["2.5s✓", "5.2s✗", "1.3s✓", "1.8s✗"]
    jobs = build(recs)["jobs"]
    assert sorted((j["agent"], j["lane"]) for j in jobs) == [
        ("diag_heat", "npu"), ("diag_water", "npu"), ("text_reader", "cpu"), ("verifier", "cpu")]
    # the lane works on the tick that is not in the file yet
    text, working = lane_now("npu", jobs, PLACE, True, 0.0, running_tick=21)
    assert working and "tick 21" in text


def test_back_to_back_viewer_counts_the_calls_of_a_real_lockstep_run(tmp_path, monkeypatch):
    import json
    import sys
    from pathlib import Path

    import pytest

    import run_demo
    from bench.stage_monitor_multi import is_lockstep
    root = Path(__file__).resolve().parent.parent
    dev = root / "data/episodes_dev"
    if not (dev / "dev_B02_tube_leak_fast").exists():
        pytest.skip("dev episodes not generated")
    monkeypatch.chdir(root)
    live = tmp_path / "ticks.jsonl"
    monkeypatch.setattr(sys, "argv", [
        "run_demo.py", "--backend", "mock", "--arch", "multi", "--overlay", "configs/fast.yaml",
        "--mode", "lockstep", "--episodes-dir", str(dev), "--episode", "dev_B02_tube_leak_fast",
        "--live-ticks", str(live), "--tag", "t", "--out", str(tmp_path)])
    run_demo.main()
    run = json.loads((tmp_path / "runs_mock_t.json").read_text())[0]
    recs = [json.loads(x) for x in live.read_text().splitlines()]
    assert is_lockstep(recs)
    jobs = build(recs)["jobs"]
    n = lambda pre: sum(j["agent"].startswith(pre) for j in jobs)
    assert n("diag_") == run["diag_calls"] > 0
    assert n("verifier") == run["ver_calls"] and n("text_reader") == run["text_calls"] > 0
    assert all(j["verdict"] in ("ok", "empty", "bad") and j["finish_s"] is not None for j in jobs)
    meta = {"episode": "dev", "tick_s": 30.0, "host": "laptop", "placement": PLACE,
            "models": {}, "poll": False, "lockstep": True, "finished": True}
    assert "BACK TO BACK" in "\n".join(render(build(recs), meta, {}, 10.0, (200, 400), colour=False))


def test_a_decider_cell_shows_its_time_and_whether_the_gate_accepted_it():
    def tick(k, rec):
        env = {"agent": "decider", "status": "ok", "backend": "bev", "latency_ms": 372.0,
               "tokens": {"prefill": 398, "decode": 0}}
        return {"tick": k, "timestamp": f"2026-08-21T06:{k:02d}:00", "state": "DEVIATION",
                "triage": "WATCH", "hypotheses": [{"cause": "c", "case_ref": "RCA-01"}],
                "envelopes": [env], "multi": {"p0_ms": 10.0, "results": [], "text": [],
                                              "compact": [rec]}}
    recs = [tick(5, {"agent": "decider", "evidence_tick": 5, "ranking": ["RCA-01", "RCA-16"],
                     "choice": "RCA-01"}),
            tick(6, {"agent": "decider", "evidence_tick": 6, "why": "an offered case has no probability"})]
    m = build(recs)
    assert m["arch"] == "bev"
    c = {r["tick"]: cell(r, "decider", m["jobs"], 0.0) for r in m["rows"]}
    assert c == {5: "0.4s 398t✓", 6: "0.4s 398t✗"}


def test_the_deciders_pick_is_marked_only_on_scored_ticks():
    truth = {"target": "RCA-01", "tgroup": "G1", "gmap": {"RCA-01": "G1", "RCA-16": "G1"},
             "onset": 600, "scored": True, "gt": {}}

    def tick(k, pick):
        return {"tick": k, "timestamp": "2026-08-21T06:00:00", "state": "DEVIATION", "triage": "WATCH",
                "hypotheses": [{"cause": "c", "case_ref": "RCA-07"}], "belief_ranking": [{"case_ref": "RCA-07"}],
                "envelopes": [], "multi": {"p0_ms": 1.0, "results": [], "text": [], "compact": [
                    {"agent": "decider", "evidence_tick": k, "ranking": [pick], "choice": pick}]}}
    rows = build([tick(5, "RCA-16"), tick(30, "RCA-16"), tick(31, "RCA-09")], truth)["rows"]
    assert [r["dec"] for r in rows] == ["", "≈", "✗"]       # tick 5 is before onset (150 s < 600 s)
    assert [r["dec"] for r in build([tick(30, "RCA-16")], None)["rows"]] == [""]   # no truth: no mark



def test_no_red_anywhere_and_unused_answers_get_only_a_subtle_marker():
    meta = {"episode": "ep_X", "tick_s": 30.0, "host": "laptop", "placement": PLACE,
            "models": {"npu": "Llama", "cpu": "Gemma"}, "poll": True, "last_tick": 139}
    coloured = render(build(RECORDS), meta, {"npu": True, "cpu": False}, 123.0, (200, 60), colour=True)
    assert not any("\033[31m" in l or "\033[91m" in l for l in coloured)       # no red, bright or not
    plain = render(build(RECORDS), meta, {"npu": True, "cpu": False}, 123.0, (200, 60), colour=False)
    marked = {int(l[:5]) for l in plain if l[:5].strip().isdigit() and l[5] == UNUSED_MARK}
    assert marked == {11}          # tick 11's water answer had no gate record: not used (✗)


def test_bev_columns_are_highlighted_in_teal():
    from bench.stage_monitor_multi import ANSI
    env = {"agent": "decider", "status": "ok", "backend": "bev", "latency_ms": 372.0,
           "tokens": {"prefill": 398, "decode": 0}}
    rec = {"tick": 5, "timestamp": "2026-08-21T06:05:00", "state": "DEVIATION", "triage": "WATCH",
           "hypotheses": [{"cause": "c", "case_ref": "RCA-01"}], "envelopes": [env],
           "multi": {"p0_ms": 10.0, "results": [], "text": [], "compact": [
               {"agent": "decider", "evidence_tick": 5, "ranking": ["RCA-01"], "choice": "RCA-01"}]}}
    meta = {"episode": "ep_X", "tick_s": 30.0, "host": "laptop", "lockstep": True,
            "placement": dict(PLACE, decider="bev"), "models": {"npu": "L", "cpu": "G", "bev": "B"},
            "poll": False, "lanes": ("npu", "cpu", "bev"), "health": {"bev": True}}
    out = render(build([rec]), meta, {}, 1.0, (220, 40), colour=True)
    row = next(l for l in out if "0.4s 398t✓" in l)
    assert ANSI["teal"] + "    0.4s 398t✓" in row                     # the decider's cell
    assert any(l.startswith(ANSI["teal"]) and " BEV " in l for l in out)  # the BEV unit line


# ---------------------------------------------------------- board resources
# (reports/monitor_board_resources.md) Ticks 10-13 published at 1000.5, 1001.0,
# 1002.0, 1002.2 (laptop s); samples at 1000.6 and 1001.8 (both inside ticks 11
# and 12), none inside tick 10 (before the first sample) or tick 13.
def _res_records():
    return [dict(r, wall_t=w, tick_latency_ms=100.0)
            for r, w in zip(RECORDS[1:], (1000.5, 1001.0, 1002.0, 1002.2))]


SAMPLES = [{"t": 1000.6, "cpu_c": 50.0, "npu_c": 61.5, "mem_total_mb": 15000.0, "mem_used_mb": 9000.0,
            "rss_mb": {"npu": 500.0, "cpu": 1400.0}},
           {"t": 1001.8, "cpu_c": 52.5, "npu_c": 64.0, "mem_total_mb": 15000.0, "mem_used_mb": 9100.0,
            "rss_mb": {"npu": 530.0, "cpu": 1400.0}}]


def _res_meta(state="live", samples=SAMPLES):
    from bench.board_resources import match
    by = {r["tick"]: r for r in match(_res_records(), samples)}
    return {"episode": "ep_X", "tick_s": 30.0, "host": "laptop", "placement": PLACE,
            "models": {"npu": "Llama", "cpu": "Gemma"}, "poll": False, "last_tick": 139,
            "res": {"state": state, "samples": samples, "by_tick": by, "now_t": 1003.0}}


def _row(out, tick):
    return next(l for l in out if l[:5].strip() == str(tick))


def test_ticks_show_temperature_and_memory_with_carried_values_in_brackets():
    out = render(build(_res_records()), _res_meta(), {}, 123.0, (260, 60), colour=False)
    head = next(l for l in out if l.lstrip().startswith("tick "))
    assert "cpu°C  npu°C  memMB  rssMB  top cause" in head
    # tick 11 (1000.5, 1001.0]: the 1000.6 sample -> 50.0 / 61.5, 9000 MB, RSS 500 + 1400
    assert "  50.0   61.5   9000   1900  cause A" in _row(out, 11)
    # tick 12: the 1001.8 sample -> 52.5 / 64.0, 9100, 530 + 1400
    assert "  52.5   64.0   9100   1930  cause A" in _row(out, 12)
    # tick 13 (1002.0, 1002.2]: no sample inside -> tick 12's sample, in brackets
    assert "(52.5) (64.0)   9100   1930  cause A" in _row(out, 13)
    # tick 10: no sample at or before its end -> nothing, not a guess
    assert "     –      –      –      –  cause A" in _row(out, 10)


def test_board_row_and_each_lanes_memory_line():
    out = render(build(_res_records()), _res_meta(), {}, 123.0, (260, 60), colour=False)
    board = next(l for l in out if l.startswith(" BOARD"))
    # now = the last sample (1001.8), 1.2 s before now_t 1003.0
    assert "CPU 52.5 °C · NPU 64.0 °C · memory in use 9,100 / 15,000 MB · sample 1.2 s ago" in board
    since = out[out.index(board) + 1]
    # over ticks 11-13 (tick 10 has none): NPU 61.5 -> peak 64.0
    assert "NPU °C first tick 61.5, peak 64.0" in since and "own sample 2/4" in since
    npu = out.index(next(l for l in out if l.startswith(" NPU")))
    assert out[npu + 1].strip() == "memory: RSS 530 MB (first tick 500, peak 530, change +30)"


def test_no_board_means_dashes_and_a_reason_never_numbers():
    for state, why in (("mock", "no board on this backend"), ("off", "live feed off"),
                       ("live", "waiting for the first board sample")):
        out = render(build(_res_records()), _res_meta(state, samples=[]), {}, 123.0, (260, 60),
                     colour=False)
        assert why in next(l for l in out if l.startswith(" BOARD"))
        assert "     –      –      –      –  cause A" in _row(out, 12)
        assert not any("memory: RSS" in l for l in out)


def test_the_viewer_finds_the_samples_next_to_the_tick_file(tmp_path):
    import json
    from bench.stage_monitor_multi import Screen
    ticks = tmp_path / "ep_X_multi.ticks.jsonl"
    ticks.write_text("".join(json.dumps(r) + "\n" for r in _res_records()))
    (tmp_path / "ep_X_multi.samples.live.jsonl").write_text(
        "".join(json.dumps(s) + "\n" for s in SAMPLES))
    cfg = {"multi": {"lanes": {"npu": {"model_file": "Llama-Q4_0.gguf"},
                               "cpu": {"model_file": "Gemma-Q4_0.gguf"}}, "fixed_placement": PLACE},
           "agent": {"tick_period_s": 30.0}, "llm": {}}
    sc = Screen(cfg, "multi", 30.0, None)
    sc.follow(ticks, "ep_X")
    out = sc.frame((260, 60), colour=False)
    assert "  52.5   64.0   9100   1930  cause A" in _row(out, 12)
    assert "NPU 64.0 °C" in next(l for l in out if l.startswith(" BOARD"))

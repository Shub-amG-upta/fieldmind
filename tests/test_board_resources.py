"""bench/board_resources.py: board samples matched to ticks. Hand-built ticks
and samples; every expected value is worked out by hand in the comments."""

from bench.board_resources import match, summary


def _s(t, cpu, npu, mem, npu_rss, cpu_rss=1500.0):
    return {"t": t, "cpu_c": cpu, "npu_c": npu, "mem_total_mb": 15000.0,
            "mem_used_mb": mem, "rss_mb": {"npu": npu_rss, "cpu": cpu_rss}}


# Ticks published at 10.0, 10.5, 12.0, 12.2 (laptop s); the first ran 1.0 s, so
# windows: [9.0, 10.0], (10.0, 10.5], (10.5, 12.0], (12.0, 12.2].
TICKS = [{"tick": 9, "wall_t": 10.0, "tick_latency_ms": 1000.0},
         {"tick": 10, "wall_t": 10.5, "tick_latency_ms": 400.0},
         {"tick": 11, "wall_t": 12.0, "tick_latency_ms": 1400.0},
         {"tick": 12, "wall_t": 12.2, "tick_latency_ms": 150.0}]
# Samples at 8.0 (before every window), 9.0 (window start, closed), 10.0 (on
# tick 9's end: belongs to tick 9), 11.0 and 11.5 (tick 11), none in tick 10/12.
SAMPLES = [_s(8.0, 40.0, 41.0, 5000.0, 500.0),
           _s(9.0, 42.0, 60.0, 5100.0, 500.0),
           _s(10.0, 44.0, 55.0, 5200.0, 510.0),
           _s(11.0, 47.0, 70.0, 5600.0, 520.0),
           _s(11.5, 46.0, 72.0, 5400.0, 530.0)]


def test_each_tick_gets_the_hottest_sample_inside_its_window():
    r = {x["tick"]: x for x in match(TICKS, SAMPLES)}
    # tick 9: samples 9.0 and 10.0 -> CPU max(42, 44) = 44, NPU max(60, 55) = 60
    assert (r[9]["n_samples"], r[9]["own"], r[9]["cpu_c"], r[9]["npu_c"]) == (2, True, 44.0, 60.0)
    # tick 11: samples 11.0 and 11.5 -> CPU 47, NPU 72
    assert (r[11]["n_samples"], r[11]["cpu_c"], r[11]["npu_c"]) == (2, 47.0, 72.0)


def test_a_tick_without_a_sample_carries_the_last_one_and_says_how_old_it_is():
    r = {x["tick"]: x for x in match(TICKS, SAMPLES)}
    # tick 10 (10.0, 10.5]: nothing inside; last earlier sample 10.0 -> 44 / 55, 0.5 s old
    assert (r[10]["own"], r[10]["cpu_c"], r[10]["npu_c"], r[10]["age_s"]) == (False, 44.0, 55.0, 0.5)
    # tick 12 (12.0, 12.2]: last sample 11.5 -> 46 / 72, 0.7 s old
    assert (r[12]["own"], r[12]["npu_c"], r[12]["age_s"]) == (False, 72.0, 0.7)


def test_memory_is_the_last_sample_at_or_before_the_tick_end():
    r = {x["tick"]: x for x in match(TICKS, SAMPLES)}
    # tick 11 ends at 12.0: last sample 11.5 -> 5400 MB in use, npu RSS 530
    assert r[11]["mem_used_mb"] == 5400.0 and r[11]["rss_mb"] == {"npu": 530.0, "cpu": 1500.0}
    # tick 9 ends at 10.0: the 10.0 sample counts (t <= end) -> 5200, not the peak 5600
    assert r[9]["mem_used_mb"] == 5200.0


def test_no_sample_yet_or_no_clock_gives_none_never_a_guess():
    early = match([{"tick": 9, "wall_t": 5.0, "tick_latency_ms": 100.0}], SAMPLES)[0]
    assert early["cpu_c"] is None and early["mem_used_mb"] is None and early["age_s"] is None
    no_clock = [dict(s, t=None) for s in SAMPLES]
    assert all(x["npu_c"] is None for x in match(TICKS, no_clock))


def test_summary_spans_growth_and_how_many_ticks_had_their_own_sample():
    rows = match(TICKS, SAMPLES)
    s = summary(rows, SAMPLES)
    # NPU per tick: 60, 55, 72, 72 -> first 60, peak 72, last 72
    assert s["npu_c"] == {"start": 60.0, "peak": 72.0, "end": 72.0}
    # memory per tick: 5200, 5200, 5400, 5400
    assert s["mem_used_mb"] == {"start": 5200.0, "peak": 5400.0, "end": 5400.0, "total": 15000.0}
    # npu RSS per tick: 510, 510, 530, 530 -> growth +20
    assert s["rss_mb"]["npu"]["growth"] == 20.0 and s["rss_mb"]["cpu"]["growth"] == 0.0
    assert (s["n_ticks"], s["ticks_with_own_sample"], s["ticks_with_no_sample"]) == (4, 2, 0)
    # sample gaps 1.0, 1.0, 1.0, 0.5 -> median 1.0
    assert s["sample_period_s"] == 1.0

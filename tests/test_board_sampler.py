"""bench/board_sampler.py: the parse of the on-board sample file, on a
hand-written file whose answers are worked out by hand below."""
from bench.board_sampler import parse

# 3 samples, 2 s apart. NPU llama-server (port 8080): 0 -> 150 -> 400 ticks;
# bev-decide (8082): 10 -> 10 -> 60; RSS peaks 2,048,000 kB and 900,000 kB.
# /proc/stat totals: +1000 jiffies per step, idle+iowait +600 (iowait +100 of it)
# -> busy 40 % (50 % if iowait were counted as busy).
# Supply: 1.5 A x 4.0 V = 6 W for 2 x 2 s -> 24 J. Sampler: 4 -> 10 ticks.
SAMPLE = """\
T 100.0 50.0
C cpu 1000 0 1000 5000 0 0 0 0 0 0
P llama-server 11 8080 0 0 2000000
P bev-decide 13 8082 5 5 900000
S 99 1 1 1 1
F policy0 1800000
Z cpu-0-0 45000
Z nsp0 50000
T 102.0 51.0
C cpu 1200 0 1200 5500 100 0 0 0 0 0
P llama-server 11 8080 100 50 2048000
P bev-decide 13 8082 5 5 900000
S 99 2 2 1 1
F policy0 2200000
Z cpu-0-0 61000
Z nsp0 58000
W battery 1500000 4000000
T 104.0 52.0
C cpu 1400 0 1400 6000 200 0 0 0 0 0
P llama-server 11 8080 250 150 1024000
P bev-decide 13 8082 30 30 800000
S 99 3 3 2 2
F policy0 2000000
Z cpu-0-0 55000
Z nsp0 52000
W battery -1500000 4000000
"""


def test_parse_per_process_cpu_rss_and_board_load():
    r = parse(SAMPLE)
    assert r["samples"] == 3 and r["duration_s"] == 4.0
    npu, bev = r["processes"]["npu"], r["processes"]["bev"]
    assert npu["cpu_s"] == 4.0 and npu["peak_rss_mb"] == 2000.0       # 400 ticks / 100
    assert npu["cores_busy_mean"] == 1.0                               # 4 s of CPU in 4 s
    assert bev["cpu_s"] == 0.5 and bev["peak_rss_mb"] == 878.9
    assert r["cpu_busy_pct"] == 40.0
    assert r["freq"]["policy0"] == {"mean_mhz": 2000.0, "max_mhz": 2200.0}
    assert r["temps"]["cpu_max_c"] == 61.0 and r["temps"]["npu_max_c"] == 58.0
    assert r["sampler_cpu_s"] == 0.06


def test_parse_supply_energy_and_its_absence():
    r = parse(SAMPLE)
    assert r["supply_power"]["battery"] == {"supply_energy_j": 24.0, "mean_w": 6.0}
    no_w = "\n".join(l for l in SAMPLE.splitlines() if not l.startswith("W"))
    assert parse(no_w)["supply_power"] is None and parse(no_w)["npu_counter"] is None


def test_parse_needs_two_samples_and_follows_a_restart():
    assert "error" in parse(SAMPLE.split("T 102.0")[0])
    restarted = SAMPLE.replace("P llama-server 11 8080 250 150", "P llama-server 12 8080 20 10")
    r = parse(restarted)
    assert r["processes"]["npu"]["restarted"] and r["processes"]["npu"]["cpu_s"] == 0.0


# ---------------------------------------------------------------- per tick
# (reports/monitor_board_resources.md) Memory: MemTotal 16,000,000 kB; MemAvailable
# 12,000,000 -> 11,000,000 -> 11,500,000 kB, so in use 4,000,000 / 5,000,000 /
# 4,500,000 kB = 3906.2 / 4882.8 / 4394.5 MB; available minimum 11,000,000 kB = 10742.2 MB.
M_LINES = {"T 100.0": "M 16000000 12000000", "T 102.0": "M 16000000 11000000",
           "T 104.0": "M 16000000 11500000"}


def _with_mem(text=SAMPLE):
    out = []
    for block in text.split("T ")[1:]:
        head = "T " + block.split("\n", 1)[0].split()[0]
        out.append("T " + block.rstrip("\n") + "\n" + M_LINES[head] + "\n")
    return "".join(out)


def test_parse_board_memory_in_use_and_measured_period():
    r = parse(_with_mem())
    assert r["memory"] == {"total_mb": 15625.0, "used_start_mb": 3906.2, "used_peak_mb": 4882.8,
                           "used_end_mb": 4394.5, "avail_min_mb": 10742.2}
    assert r["period_s"] == 2.0                      # T lines 100, 102, 104
    assert parse(SAMPLE)["memory"] is None           # files from before the M line


def test_series_gives_each_sample_a_laptop_time_and_its_lane_figures():
    from bench.board_sampler import series
    s = series(_with_mem(), {"laptop_minus_uptime_s": 1000.0, "err_s": 0.01})
    assert [x["t"] for x in s] == [1100.0, 1102.0, 1104.0]
    assert [(x["cpu_c"], x["npu_c"]) for x in s] == [(45.0, 50.0), (61.0, 58.0), (55.0, 52.0)]
    assert [x["mem_used_mb"] for x in s] == [3906.2, 4882.8, 4394.5]
    assert s[1]["rss_mb"] == {"npu": 2000.0, "bev": 878.9}            # 2,048,000 / 900,000 kB
    assert series(SAMPLE)[0]["t"] is None                              # no clock link: no time


def test_live_tail_hands_over_only_finished_samples_and_counts_bytes():
    from bench.board_sampler import LiveTail
    text = _with_mem()
    tail = LiveTail({"out": "x", "clock": {"laptop_minus_uptime_s": 0.0}}, "unused")
    cut1 = text.index("Z nsp0 58000")                  # inside the second block
    got = tail.feed(text[:cut1])
    assert [x["up"] for x in got] == [100.0]           # the second block is still being written
    got = tail.feed(text[cut1:])
    assert [x["up"] for x in got] == [102.0]           # the third waits for a fourth T line
    assert tail.pos == len(text.encode())
    assert tail.feed("T 106.0 53.0\n")[0]["npu_c"] == 52.0
    # one read holding two finished blocks and a started one: both finished come out
    whole = LiveTail({"out": "x", "clock": None}, "unused")
    assert [x["up"] for x in whole.feed(text)] == [100.0, 102.0]


def test_the_sampler_script_reads_a_sys_tree_without_cat(tmp_path):
    """bench/board_sampler.sh run here (POSIX sh) against a fake sysfs: every
    zone, policy, readable supply and the M line come out as the file holds them."""
    import os
    import shutil
    import subprocess
    import time
    from pathlib import Path
    if not shutil.which("sh") or not Path("/proc/meminfo").exists():
        import pytest
        pytest.skip("needs a POSIX sh and /proc")
    sys_ = tmp_path / "sys"
    zones = [("cpuss-0", "48000"), ("nsphvx-1", "76800"), ("ddr", "50500")]
    for i, (t, v) in enumerate(zones):
        z = sys_ / f"class/thermal/thermal_zone{i}"
        z.mkdir(parents=True)
        (z / "type").write_text(t + "\n")
        (z / "temp").write_text(v + "\n")
    pol = sys_ / "devices/system/cpu/cpufreq/policy2"
    pol.mkdir(parents=True)
    (pol / "scaling_cur_freq").write_text("614400\n")
    bat = sys_ / "class/power_supply/battery"
    bat.mkdir(parents=True)
    (bat / "current_now").write_text("-1500000\n")
    (bat / "voltage_now").write_text("4000000\n")
    (sys_ / "class/power_supply/usb").mkdir()           # no current_now: not listed
    meminfo = tmp_path / "meminfo"                      # MemFree differs from MemAvailable
    meminfo.write_text("MemTotal:       16000000 kB\nMemFree:         3000000 kB\n"
                       "MemAvailable:   11000000 kB\nBuffers:          100 kB\n")
    out, stop = tmp_path / "s.txt", tmp_path / "s.stop"
    script = Path(__file__).resolve().parent.parent / "bench/board_sampler.sh"
    p = subprocess.Popen(["sh", str(script), str(out), str(stop), "0.2"],
                         env={**os.environ, "SAMPLER_SYS": str(sys_), "SAMPLER_MEMINFO": str(meminfo)})
    time.sleep(1.0)
    stop.write_text("")
    p.wait(10)
    first = out.read_text().split("T ")[1].splitlines()
    assert [l for l in first if l[0] in "ZFW"] == [
        "F policy2 614400", "Z cpuss-0 48000", "Z nsphvx-1 76800", "Z ddr 50500",
        "W battery -1500000 4000000"]
    assert [l for l in first if l.startswith("M ")] == ["M 16000000 11000000"]
    r = parse(out.read_text())
    assert r["temps"]["cpu_max_c"] == 48.0 and r["temps"]["npu_max_c"] == 76.8
    assert r["samples"] >= 2 and r["memory"]["used_peak_mb"] == 4882.8      # 5,000,000 kB

"""bench/nd_energy_cut.py on a synthetic night: 1 W idle, 3 W during one arm, a board clock that drifts 60 s against the laptop, a wide sync bracket."""
import datetime as dt

from bench import nd_energy_cut as S

T0 = dt.datetime(2026, 11, 22, 22, 0, 0).timestamp()          # laptop time of board uptime 1000 s at the first sync


def night(arm_start, arm_end, drift=60.0, span=3600, half=5.0):
    """1 s samples from board uptime 1000 for `span` s; 3 W between laptop times arm_start..arm_end (offset drifts linearly)."""
    off = lambda b: T0 - 1000 + drift * (b - 1000) / span              # noqa: E731  laptop - board
    rows, syncs = [], []
    for k in range(span + 1):
        b = 1000.0 + k
        w = 3.0 if arm_start <= b + off(b) <= arm_end else 1.0
        rows.append(f"{b:.2f},{w / 9 * 1e6:.0f},9000000")
    for b in (1000.0, 1000.0 + span / 2, 1000.0 + span):
        lap = b + off(b)
        syncs.append(f"{lap - half:.3f},{b:.2f},{lap + half:.3f}")   # a wide bracket: only its mid-point is right
    return "\n".join(rows), "\n".join(["laptop_before,board_uptime,laptop_after"] + syncs)


def ts(t):
    return dt.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S")


def test_energy_of_an_arm_follows_the_drifting_clock():
    a0, a1 = T0 + 1800, T0 + 1860                                     # 60 s at 3 W = 180 J, mid-night (drift ~30 s)
    fg, sy = night(a0, a1)
    s = S.samples(fg, S.offsets(sy))
    log = f"{ts(a0)} arm X_a (hold, env '') start, cpu 40 C\n{ts(a1)} X_a done: 60 rows"
    r = S.cut(s, S.windows(log), {"X_a": 30})["X_a"]
    assert abs(r["gross_J"] - 180) < 3 and abs(r["gross_J_per_call"] - 6) < 0.1 and r["window_s"] == 60.0


def test_log_formats_and_warmup():
    log = "\n".join([
        "2026-11-22 22:00:00 run results/nd/m9_s135_sm8650/D_a.jsonl",
        "2026-11-22 22:05:00 done results/nd/m9_s135_sm8650/D_a.jsonl rc=0 rows=100",
        "2026-11-22 23:00:00 arm W_a (warm, env '') start, cpu 40 C",
        "2026-11-22 23:04:00 W_a: warm-up done (60 calls, not counted), cpu 70 C",
        "2026-11-22 23:10:00 W_a done: 120 rows, ok 120, cpu after 75 C",
        "2026-11-22 23:20:00 arm Io_b (out) env 'ND_HMX_INLINE=out' start, cpu 35 C",
        "2026-11-22 23:30:00 Io_b done: hwinfo: threads 4; {...}"])
    w = S.windows(log)
    assert set(w) == {"D_a", "W_a", "Io_b"}
    assert w["D_a"][1] - w["D_a"][0] == 300
    assert w["W_a"][1] - w["W_a"][0] == 360                           # starts at "warm-up done", not at the arm start
    assert w["Io_b"][1] - w["Io_b"][0] == 600


def test_window_outside_the_log_gives_no_number():
    fg, sy = night(T0 + 10, T0 + 20)
    s = S.samples(fg, S.offsets(sy))
    r = S.cut(s, {"late": (T0 + 7200, T0 + 7300)}, {"late": 10})["late"]
    assert r["gross_J"] is None and r["why"]


def test_m9_s162_and_s164_log_lines_give_windows():
    log = "\n".join([
        "2026-11-23 20:00:00 arm AD_a (none) start",
        "2026-11-23 20:01:00 AD_a block 3: canary equal, switched false, cpu 40 C",
        "2026-11-23 20:02:00 AD_a block 4: canary equal, switched false, cpu 41 C",
        "2026-11-23 21:00:00 3B H_a start (env '', --device HTP0 -ngl 99) temps 66.0 60.0",
        "2026-11-23 21:03:20 3B H_a done: ppl 11.8344 chunks 100 nonfinite 0 hwinfo 4; temps after 70.0 60.0"])
    w = S.windows(log)
    assert w["AD_a"][1] - w["AD_a"][0] == 120 and w["H_a"][1] - w["H_a"][0] == 200

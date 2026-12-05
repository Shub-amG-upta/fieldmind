"""Fuel-gauge readings on the SM8750 (reports/nd/energy_fuelgauge_prereg.md).

    python analysis.py [dir]        reads <arm>.json, <arm>.csv, <arm>.jsonl for N6, C, N3; prints JSON
    python analysis.py --selftest

Every figure is a fuel-gauge reading on a board whose gauge failed the validity probe; it is labelled so.
"""
from __future__ import annotations
import json, statistics, sys
from pathlib import Path

SCALE = 1e-12      # µA × µV -> W (DERIVED: units of current_now and voltage_now)
MAX_GAP_S = 5.0    # as fieldmind-bc bench/energy.py (DESIGN, range 1-10 s)
SETTLE_S = 2.0     # dropped after each phase change (pre-registered)
FLOOR_W = 0.5      # probe floor (pre-registered)
K_NOISE = 5.0      # step must be >= K_NOISE x idle noise (pre-registered)
MAX_SYNC_DIFF_S = 0.2
LABEL = "fuel-gauge reading (failed validity probe)"


def offset(sync: str) -> tuple[float, float]:
    """laptop - board, and the half-width of the bracket."""
    a, b, c = (float(x) for x in sync.split(","))
    return (a + c) / 2 - b, (c - a) / 2


def samples(csv_text: str, off: float) -> list[tuple[float, float]]:
    out = []
    for line in csv_text.splitlines():
        p = line.strip().split(",")
        if len(p) != 3:
            continue
        try:
            u, i, v = float(p[0]), float(p[1]), float(p[2])
        except ValueError:
            continue
        out.append((u + off, i * v * SCALE))
    return sorted(out)


def trapezoid(s, t0, t1):
    if t1 <= t0 or not s or s[0][0] > t0 or s[-1][0] < t1:
        return None

    def at(t):
        for (ta, wa), (tb, wb) in zip(s, s[1:]):
            if ta <= t <= tb:
                return wa if tb == ta else wa + (wb - wa) * (t - ta) / (tb - ta)
    pts = [(t0, at(t0))] + [x for x in s if t0 < x[0] < t1] + [(t1, at(t1))]
    gaps = [b[0] - a[0] for a, b in zip(pts, pts[1:])]
    if max(gaps) > MAX_GAP_S:
        return None
    return sum((b[0] - a[0]) * (a[1] + b[1]) / 2 for a, b in zip(pts, pts[1:]))


def arm_result(meta: dict, s: list, n_calls: int, call_s: list[float]) -> dict:
    c0, c1 = meta["calls"]
    j = trapezoid(s, c0, c1)
    idle = [w for t, w in s if meta["idle0"][0] + SETTLE_S <= t <= meta["idle0"][1]] + \
           [w for t, w in s if meta["idle1"][0] + SETTLE_S <= t <= meta["idle1"][1]]
    callw = [w for t, w in s if c0 + SETTLE_S <= t <= c1]
    if j is None or len(idle) < 20 or n_calls == 0:
        return {"arm": meta["arm"], "number": None, "why": "window not covered, too few idle samples, or no calls"}
    dur = c1 - c0
    idle_w = statistics.fmean(idle); noise = statistics.pstdev(idle)
    mean_w = j / dur; step = mean_w - idle_w
    readable = step >= FLOOR_W and step >= K_NOISE * noise
    return {"arm": meta["arm"], "label": LABEL, "calls": n_calls, "window_s": round(dur, 2),
            "median_call_s": round(statistics.median(call_s), 3) if call_s else None,
            "gross_J": round(j, 3), "mean_W": round(mean_w, 4), "idle_W": round(idle_w, 4), "idle_noise_W": round(noise, 4),
            "step_W": round(step, 4), "above_idle_J": round(step * dur, 3),
            "gross_J_per_call": round(j / n_calls, 4), "above_idle_J_per_call": round(step * dur / n_calls, 4),
            "rect_mean_W": round(statistics.fmean(callw), 4) if callw else None,
            "distinct_values_in_calls": len(set(round(w, 6) for w in callw)),
            "readable": readable, "reading": "readable" if readable else "below the gauge's resolution"}


def ratios(res: dict, pairs=(("N6", "C"), ("N3", "C"), ("N3", "N6"))) -> dict:
    out = {}
    for a, b in pairs:
        ra, rb = res.get(a), res.get(b)
        if not ra or not rb or ra.get("gross_J_per_call") is None or rb.get("gross_J_per_call") is None:
            out[f"{a}/{b}"] = "missing"; continue
        r = {"gross_per_call": round(ra["gross_J_per_call"] / rb["gross_J_per_call"], 3) if rb["gross_J_per_call"] else None,
             "above_idle_per_call": round(ra["above_idle_J_per_call"] / rb["above_idle_J_per_call"], 3) if rb["above_idle_J_per_call"] else None}
        r["status"] = "ratio" if ra["readable"] and rb["readable"] else "not meaningful: an arm is below the gauge's resolution"
        out[f"{a}/{b}"] = r
    return out


def load(d: Path, arms=("N6", "C", "N3"), pairs=(("N6", "C"), ("N3", "C"), ("N3", "N6"))) -> dict:
    res = {}
    for arm in arms:
        if not (d / f"{arm}.json").exists():
            continue
        meta = json.loads((d / f"{arm}.json").read_text())
        o1, h1 = offset(meta["sync_start"]); o2, h2 = offset(meta["sync_end"])
        if abs(o1 - o2) > MAX_SYNC_DIFF_S:
            res[arm] = {"arm": arm, "number": None, "why": f"clock offsets differ by {abs(o1-o2):.3f} s"}; continue
        rows = [json.loads(l) for l in (d / f"{arm}.jsonl").read_text().splitlines() if l.strip()]
        ok = [r for r in rows if r.get("status") == "ok"]
        call_s = [r["latency_ms"] / 1000 for r in ok if isinstance(r.get("latency_ms"), (int, float))]
        r = arm_result(meta, samples((d / f"{arm}.csv").read_text(), (o1 + o2) / 2), len(ok), call_s)
        r["clock_offset_diff_s"] = round(abs(o1 - o2), 4)
        res[arm] = r
    return {"arms": res, "ratios": ratios(res, pairs)}


def selftest() -> int:
    fails = 0
    def check(name, cond):
        nonlocal fails; print(("PASS " if cond else "FAIL ") + name); fails += 0 if cond else 1
    # 1 W idle, 3 W during calls 30..60 s; samples every 0.1 s as µA x µV at 9 V
    csv = "\n".join(f"{t/10:.1f},{(3 if 30 <= t/10 < 60 else 1)/9*1e6:.0f},9000000" for t in range(0, 900))
    s = samples(csv, 1000.0)
    meta = {"arm": "X", "idle0": [1000, 1030], "calls": [1030, 1060], "idle1": [1060, 1089]}
    r = arm_result(meta, s, 10, [3.0] * 10)
    check("gross energy of a 3 W, 30 s window is 90 J", abs(r["gross_J"] - 90) < 0.5)
    check("idle level 1 W", abs(r["idle_W"] - 1) < 0.01)
    check("step 2 W, readable", abs(r["step_W"] - 2) < 0.05 and r["readable"])
    check("above idle per call 6 J", abs(r["above_idle_J_per_call"] - 6) < 0.2)
    flat = samples("\n".join(f"{t/10:.1f},{1/9*1e6 + (500 if t % 2 else -500):.0f},9000000" for t in range(900)), 1000.0)
    check("flat trace is below resolution", not arm_result(meta, flat, 10, [3.0] * 10)["readable"])
    gap = [x for x in s if not (1040 < x[0] < 1047)]
    check("a 7 s gap gives no number", arm_result(meta, gap, 10, [3.0] * 10).get("number", 0) is None)
    ra = ratios({"N6": r, "C": dict(r, gross_J_per_call=r["gross_J_per_call"] * 2, above_idle_J_per_call=r["above_idle_J_per_call"] * 2),
                 "N3": dict(r, readable=False)})
    check("ratio N6/C = 0.5 when both readable", ra["N6/C"]["gross_per_call"] == 0.5 and ra["N6/C"]["status"] == "ratio")
    check("ratio with an unreadable arm is flagged", ra["N3/C"]["status"].startswith("not meaningful"))
    print(f"{8 - fails} passed, {fails} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    # optional: --arms A,B,C --pairs A/B,C/D (M9-34, M9-36); default: the original N6, C, N3
    a = sys.argv[1:]
    arms = a[a.index("--arms") + 1].split(",") if "--arms" in a else ("N6", "C", "N3")
    pairs = tuple(tuple(x.split("/")) for x in a[a.index("--pairs") + 1].split(",")) if "--pairs" in a else (("N6", "C"), ("N3", "C"), ("N3", "N6"))
    d = next((Path(x) for x in a if not x.startswith("--") and x not in (",".join(arms), ",".join("/".join(q) for q in pairs))), Path(__file__).parent)
    print(json.dumps(load(d, arms, pairs), indent=1))

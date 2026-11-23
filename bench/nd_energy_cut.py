"""Energy per arm from a continuous fuel-gauge log (M9 energy note 1; task 11.43). Every figure is a fuel-gauge reading (failed validity
probe), used as read.

    python -m bench.nd_energy_cut <continuous dir: fg.csv, syncs.csv> <driver log> <run out dir: <arm>.jsonl>

Board time -> laptop time by piecewise-linear interpolation of the clock offsets measured at each sync (laptop mid-point - board uptime),
so slow drift over a night is followed. Each arm's window is read from its driver's log: nd_queue's "run <dir>/<arm>.jsonl" ... "done
<dir>/<arm>.jsonl" (M9-S135), or "arm <arm> (...) start" ... "<arm> done:" (M9-S139, M9-S143); for an arm whose log has
"<arm>: warm-up done", the window starts there (the warm-up calls are not counted). Energy = trapezoid of I x V over the window
(the registered analysis.py's integration); per call = / ok calls in <arm>.jsonl. Windows include each driver's per-call overheads
(and, for held arms, the hold waits), which the output reports as window seconds.
"""
from __future__ import annotations

import bisect
import datetime as dt
import importlib.util
import json
import re
import sys
from pathlib import Path

_AN = Path(__file__).resolve().parent.parent / "results/nd/energy_fuelgauge_sm8750/analysis.py"
LABEL = "fuel-gauge reading (failed validity probe)"
SCALE = 1e-12          # µA x µV -> W (as analysis.py)
MAX_GAP_S = 5.0        # as analysis.py


def _trapezoid():
    """The registered integration, from analysis.py itself (falls back to a local copy if the file is not checked out)."""
    if _AN.exists():
        spec = importlib.util.spec_from_file_location("fg_analysis", _AN)
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        return mod.trapezoid

    def trapezoid(s, t0, t1):
        if t1 <= t0 or not s or s[0][0] > t0 or s[-1][0] < t1:
            return None

        def at(t):
            for (ta, wa), (tb, wb) in zip(s, s[1:]):
                if ta <= t <= tb:
                    return wa if tb == ta else wa + (wb - wa) * (t - ta) / (tb - ta)
        pts = [(t0, at(t0))] + [x for x in s if t0 < x[0] < t1] + [(t1, at(t1))]
        if max(b[0] - a[0] for a, b in zip(pts, pts[1:])) > MAX_GAP_S:
            return None
        return sum((b[0] - a[0]) * (a[1] + b[1]) / 2 for a, b in zip(pts, pts[1:]))
    return trapezoid


def offsets(syncs_csv: str) -> list[tuple[float, float]]:
    """[(board_uptime, laptop - board)] sorted by board time."""
    out = []
    for ln in syncs_csv.splitlines():
        p = ln.strip().split(",")
        try:
            a, b, c = (float(x) for x in p)
        except ValueError:
            continue
        out.append((b, (a + c) / 2 - b))
    return sorted(out)


def to_laptop(board_t: float, offs: list[tuple[float, float]]) -> float:
    if len(offs) == 1 or board_t <= offs[0][0]:
        return board_t + offs[0][1]
    if board_t >= offs[-1][0]:
        return board_t + offs[-1][1]
    k = bisect.bisect_right([b for b, _ in offs], board_t)
    (b0, o0), (b1, o1) = offs[k - 1], offs[k]
    return board_t + o0 + (o1 - o0) * (board_t - b0) / (b1 - b0)


def samples(fg_csv: str, offs) -> list[tuple[float, float]]:
    out = []
    for ln in fg_csv.splitlines():
        p = ln.strip().split(",")
        if len(p) != 3:
            continue
        try:
            u, i, v = float(p[0]), float(p[1]), float(p[2])
        except ValueError:
            continue
        out.append((to_laptop(u, offs), i * v * SCALE))
    return sorted(out)


_TS = r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)"
_START = [re.compile(_TS + r" run \S*/([\w-]+)\.jsonl$"), re.compile(_TS + r" arm ([\w-]+) \(.*\bstart\b"),
          re.compile(_TS + r" 3B ([\w-]+) start \(env")]                       # M9-S164 (perplexity runs)
_DONE = [re.compile(_TS + r" done \S*/([\w-]+)\.jsonl\b"), re.compile(_TS + r" ([\w-]+) done:"),
         re.compile(_TS + r" ([\w-]+) block 4: "),                               # M9-S162 (the arm ends after its 5th block)
         re.compile(_TS + r" 3B ([\w-]+) done:")]                                # M9-S164
_WARM = re.compile(_TS + r" ([\w-]+): warm-up done")


def _epoch(ts: str) -> float:
    return dt.datetime.strptime(ts, "%Y-%m-%d %H:%M:%S").timestamp()


def windows(driver_log: str) -> dict[str, tuple[float, float]]:
    start, warm, done = {}, {}, {}
    for ln in driver_log.splitlines():
        for rx in _START:
            m = rx.match(ln)
            if m:
                start[m.group(2)] = _epoch(m.group(1))
        m = _WARM.match(ln)
        if m:
            warm[m.group(2)] = _epoch(m.group(1))
        for rx in _DONE:
            m = rx.match(ln)
            if m:
                done[m.group(2)] = _epoch(m.group(1))
    return {a: (warm.get(a, start[a]), done[a]) for a in start if a in done and done[a] > warm.get(a, start[a])}


def cut(s, wins: dict, calls: dict) -> dict:
    trap = _trapezoid()
    out = {}
    for arm, (t0, t1) in sorted(wins.items(), key=lambda x: x[1][0]):
        j = trap(s, t0, t1)
        n = calls.get(arm, 0)
        out[arm] = {"label": LABEL, "window_s": round(t1 - t0, 1), "calls_ok": n,
                    "gross_J": round(j, 3) if j is not None else None,
                    "mean_W": round(j / (t1 - t0), 4) if j is not None else None,
                    "gross_J_per_call": round(j / n, 4) if j is not None and n else None,
                    "why": None if j is not None else "window not covered by the log (or a gap > 5 s)"}
    return out


def main(argv=None) -> int:
    a = argv or sys.argv[1:]
    if len(a) != 3:
        print(__doc__); return 2
    cont, log, run = Path(a[0]), Path(a[1]), Path(a[2])
    offs = offsets((cont / "syncs.csv").read_text())
    s = samples((cont / "fg.csv").read_text(), offs)
    wins = windows(log.read_text(errors="replace"))
    calls = {}
    for arm in wins:
        p = run / f"{arm}.jsonl"
        if p.exists():
            calls[arm] = sum(json.loads(x).get("status") == "ok" for x in p.read_text().splitlines() if x.strip())
    print(json.dumps({"label": LABEL, "syncs": len(offs), "samples": len(s), "arms": cut(s, wins, calls)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

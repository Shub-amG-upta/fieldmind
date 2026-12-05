"""Post hoc (option D of the quantization plan; NOT registered): the share of changed calls by chip temperature, per weight format, from the temperature log of a
M9-S178 / S179 run directory.

    python -m bench.nd_heat_format results/nd/m9_s178_sm8650 [--sub gem]
Per call: T = the nearest 2-s CPU temperature sample (within 10 s) to the call's start (first call at the queue's "run" line time in m9.log, each next call when the previous
ended); changed = the call's full record differs from its format's fix record (the format's two C arms, which must agree). D arms only. Output: per format and 5-degree bin the
changed calls out of calls, and a two-parameter logistic fit P(changed) = sigmoid(a + b (T - 60) / 10) per format. No threshold, no reading: descriptive only.
"""
from __future__ import annotations

import json
import math
import re
import sys
import time
from pathlib import Path

from bench.nd_s172 import SKIP, call_times, record, reference, temp_at

BINS = [(0, 50), (50, 55), (55, 60), (60, 65), (65, 70), (70, 75), (75, 80), (80, 200)]


def logistic(pts: list[tuple[float, int]]):
    import numpy as np
    if len({c for _, c in pts}) < 2:
        return None
    X = np.array([[1.0, (T - 60) / 10] for T, _ in pts]); y = np.array([c for _, c in pts], float)
    th = np.zeros(2)
    for _ in range(100):
        p = 1 / (1 + np.exp(-np.clip(X @ th, -40, 40)))
        g = X.T @ (y - p); H = X.T @ (X * (p * (1 - p))[:, None]) + 1e-6 * np.eye(2)
        step = np.linalg.solve(H, g); th += step
        if np.abs(step).max() < 1e-8:
            break
    return [round(float(th[0]), 3), round(float(th[1]), 3)]


def analyse(d: Path, sub: str = "") -> dict:
    dd = d / sub if sub else d
    log = (d / "m9.log").read_text()
    starts = {}
    for m in re.finditer(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) run \S*?/([A-Za-z0-9_]+)\.jsonl", log, re.M):
        starts[m.group(2)] = time.mktime(time.strptime(m.group(1), "%Y-%m-%d %H:%M:%S"))
    samples = [(float(a), float(b)) for a, b in (l.split() for l in open(d / "temps.tsv")) if b != "None"]
    arms = {p.stem: [json.loads(x) for x in open(p) if x.strip()] for p in dd.glob("*.jsonl") if re.fullmatch(r"[CD][48h]_[ab]", p.stem)}
    out: dict = {}
    for f in sorted({a[1] for a in arms}):
        c = [arms[a] for a in arms if a.startswith(f"C{f}_")]
        if len(c) != 2:
            continue
        ref = reference(c)
        pts = []
        for a, rows in arms.items():
            if not a.startswith(f"D{f}_") or a not in starts:
                continue
            for i, (r, T) in enumerate(zip(rows, temp_at(call_times(rows, starts[a]), samples))):
                k = record(r)
                if i >= SKIP and k is not None and T is not None and r["id"] in ref:
                    pts.append((T, int(k != ref[r["id"]])))
        bins = {}
        for lo, hi in BINS:
            sel = [ch for T, ch in pts if lo <= T < hi]
            if sel:
                bins[f"{lo}-{hi}" if hi < 200 else f">={lo}"] = [sum(sel), len(sel)]
        out[f] = {"calls": len(pts), "changed": sum(ch for _, ch in pts), "bins": bins, "logistic_a_b": logistic(pts),
                  "T_range": [round(min(T for T, _ in pts), 1), round(max(T for T, _ in pts), 1)] if pts else None}
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    sub = a[a.index("--sub") + 1] if "--sub" in a else ""
    print(json.dumps(analyse(Path(a[0]), sub), indent=1))

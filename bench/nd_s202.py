"""M9-S202 (D3): calibrate on day 1, predict day 2 (amendment M9-S202, reports/nd/m9_cause_prereg.md; written before any call).

Day 1 and day 2 are one session each of 300 ST-1 calls (25 passes, default build) from a cool start, with a temperature row before
every call (`bench.nd_stress run --temp-every 1`). Per call: T = the latest cpu_max_c at or before the call; changed = the call's
token record differs from its prompt's modal record in that session (the session's first 2 calls and failed calls set aside,
bench.nd_s125_129.odd_flags). Day 1 fits P(changed) = sigmoid(a + b (T - 60) / 10) by maximum likelihood. Day 2: calls in 10 C
bins of T; for each bin with >= 20 calls, predicted = sum p, SD = sqrt(sum p (1 - p)); inside if |observed - predicted| <=
max(2 SD, 15). Reading: "the calibrated law predicts the next day" if every such bin is inside; "partly" if at least half are;
else "does not predict"; "no reading" if day 2 has no bin with >= 20 calls.

    python -m bench.nd_s202 score <day1 dir> <day2 dir>     (each dir holds S202.jsonl and S202.temps.jsonl)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

MIN_BIN, BIN_C, FLOOR, T0 = 20, 10.0, 15, 60.0


def calls(rows: list[dict], temps: list[dict]) -> list[tuple[float, int]]:
    """(T, changed) per scored call. temps rows carry 'call' (the call index they precede) and cpu_max_c."""
    from bench.nd_s125_129 import odd_flags
    rows = [r for r in rows if "id" in r]
    flags = odd_flags(rows)
    tl = sorted((t["call"], t.get("cpu_max_c")) for t in temps if t.get("cpu_max_c") is not None and "call" in t)
    out, j, cur = [], 0, None
    for i, (r, f) in enumerate(zip(rows, flags)):
        n = r.get("call", i)
        while j < len(tl) and tl[j][0] <= n:
            cur = tl[j][1]
            j += 1
        if f is not None and cur is not None:
            out.append((float(cur), int(f)))
    return out


def fit(data: list[tuple[float, int]], iters: int = 100) -> tuple[float, float]:
    x = np.array([(t - T0) / 10 for t, _ in data]); y = np.array([c for _, c in data], float)
    X = np.column_stack([np.ones_like(x), x]); w = np.zeros(2)
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(X @ w)))
        g = X.T @ (y - p); H = X.T @ (X * (p * (1 - p))[:, None]) + 1e-9 * np.eye(2)
        step = np.linalg.solve(H, g); w += step
        if np.abs(step).max() < 1e-10:
            break
    return float(w[0]), float(w[1])


def predict(a: float, b: float, data: list[tuple[float, int]]) -> list[dict]:
    bins: dict = {}
    for t, c in data:
        k = math.floor(t / BIN_C) * BIN_C
        p = 1 / (1 + math.exp(-(a + b * (t - T0) / 10)))
        e = bins.setdefault(k, {"bin_c": k, "calls": 0, "observed": 0, "predicted": 0.0, "var": 0.0})
        e["calls"] += 1; e["observed"] += c; e["predicted"] += p; e["var"] += p * (1 - p)
    out = []
    for k in sorted(bins):
        e = bins[k]
        band = max(2 * math.sqrt(e["var"]), FLOOR)
        out.append({"bin_c": k, "calls": e["calls"], "observed": e["observed"], "predicted": round(e["predicted"], 1),
                    "band": round(band, 1), "inside": abs(e["observed"] - e["predicted"]) <= band, "counted": e["calls"] >= MIN_BIN})
    return out


def score(day1: list[tuple[float, int]], day2: list[tuple[float, int]]) -> dict:
    a, b = fit(day1)
    bins = predict(a, b, day2)
    counted = [x for x in bins if x["counted"]]
    inside = sum(x["inside"] for x in counted)
    if not counted:
        reading = "no reading: day 2 has no bin with >= 20 calls"
    elif inside == len(counted):
        reading = "the calibrated law predicts the next day"
    elif inside * 2 >= len(counted):
        reading = "partly"
    else:
        reading = "does not predict"
    return {"fit": {"a": round(a, 3), "b_per_10C": round(b, 3), "day1_calls": len(day1)}, "day2_calls": len(day2),
            "bins": bins, "bins_counted": len(counted), "bins_inside": inside, "reading": reading}


def load_dir(d: Path) -> list[tuple[float, int]]:
    rows = [json.loads(x) for x in open(d / "S202.jsonl") if x.strip()]
    temps = [json.loads(x) for x in open(d / "S202.temps.jsonl") if x.strip()]
    return calls(rows, temps)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "score":
        print(json.dumps(score(load_dir(Path(sys.argv[2])), load_dir(Path(sys.argv[3]))), indent=1))
    else:
        print(__doc__)

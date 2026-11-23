"""M9-S172 (pre-registered, reports/nd/m9_cause_prereg.md; both chips): does a wait buy a timing margin that heat erodes?
Forward test of P(changed) = sigmoid(a + b*(T - 60)/10 - c*wait/100), T = CPU max temperature at the call (°C), wait in µs.
    python -m bench.nd_s172 read <out dir> [threads]
Arms (palindromic): C_a (ND_HMX_NHVX=1, 100 calls) W0_a W30_a W60_a W100_a (300 calls each; Wn = ND_LINE=out ND_LINE_US=n, W0 nothing)
| W100_b W60_b W30_b W0_b C_b. "Changed" = the call's full record differs from the fix's record for that prompt (C_a and C_b, which must
agree). Each call's time = its arm's first-call time (the queue's "run" line) + the cumulative latencies; its T = the nearest 2-s
temperature sample (within 10 s, else the call is set aside).
Fit (maximum likelihood) on the four _a W arms only; predict each _b W arm's number of changed calls from its own calls' T and wait.
An arm is "predicted" if |observed - predicted| <= max(2 * sd, TOL_CALLS), sd = sqrt(sum p(1-p)).
Reading: "the margin law holds forward" if b > 0, c > 0 and >= 3 of 4 _b arms are predicted; "fails forward" if <= 1; else "partly".
"""
from __future__ import annotations

import bisect
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path

W_ARMS_A = ("W0_a", "W30_a", "W60_a", "W100_a")
W_ARMS_B = ("W100_b", "W60_b", "W30_b", "W0_b")
ARMS = ("C_a",) + W_ARMS_A + W_ARMS_B + ("C_b",)
WAIT = {"W0": 0, "W30": 30, "W60": 60, "W100": 100}
REPS = {"C": 5, "W": 15}
TOL_CALLS = 15        # a choice, not derived: 5 % of an arm's 300 calls, so a model off by a few calls is not failed on noise
MAX_GAP_S = 10.0      # a call farther than this from any temperature sample is set aside
MIN_MATCHED = 0.90    # validity: share of W calls with a temperature
SKIP = 2


def cls_of(arm: str) -> str:
    return arm.rsplit("_", 1)[0]


def env_of(arm: str) -> str:
    c = cls_of(arm)
    if c == "C":
        return "ND_HMX_NHVX=1"
    return "" if WAIT[c] == 0 else f"ND_LINE=out ND_LINE_US={WAIT[c]}"


def record(r: dict) -> str | None:
    return json.dumps(r["tokens"], sort_keys=True) if r.get("status") == "ok" and r.get("tokens") else None


def reference(c_rows: list[list[dict]]) -> dict:
    ref: dict = {}
    for rows in c_rows:
        for r in rows[SKIP:]:
            k = record(r)
            if k is not None:
                ref.setdefault(r["id"], set()).add(k)
    bad = [i for i, v in ref.items() if len(v) > 1]
    if bad:
        raise ValueError(f"the fix reference varies on {len(bad)} prompts")
    return {i: next(iter(v)) for i, v in ref.items()}


def call_times(rows: list[dict], t_run: float) -> list[float]:
    """Start time of each call: the first call starts at t_run; each next one when the previous ended (latency_ms)."""
    out, t = [], t_run
    for r in rows:
        out.append(t)
        t += (r.get("latency_ms") or 0) / 1000.0
    return out


def temp_at(times: list[float], samples: list[tuple[float, float]]) -> list[float | None]:
    xs = [s[0] for s in samples]
    out = []
    for t in times:
        k = bisect.bisect_left(xs, t)
        best = min((j for j in (k - 1, k) if 0 <= j < len(xs)), key=lambda j: abs(xs[j] - t), default=None)
        out.append(samples[best][1] if best is not None and abs(xs[best] - t) <= MAX_GAP_S else None)
    return out


def points(rows: list[dict], temps: list[float | None], ref: dict, wait: int) -> list[tuple[float, int, int]]:
    """(T, wait, changed) per usable call: first SKIP calls aside, failed calls aside, calls without a temperature aside."""
    pts = []
    for i, (r, T) in enumerate(zip(rows, temps)):
        k = record(r)
        if i < SKIP or k is None or T is None or r["id"] not in ref:
            continue
        pts.append((T, wait, int(k != ref[r["id"]])))
    return pts


def _p(th, T, w):
    z = th[0] + th[1] * (T - 60) / 10 - th[2] * w / 100
    return 1 / (1 + math.exp(-max(min(z, 40), -40)))


def fit(pts: list[tuple[float, int, int]]) -> tuple[float, float, float]:
    """Maximum likelihood by Newton's method (3 parameters; no extra dependency)."""
    import numpy as np
    X = np.array([[1.0, (T - 60) / 10, -w / 100] for T, w, _ in pts]); y = np.array([c for *_, c in pts], float)
    th = np.zeros(3)
    for _ in range(100):
        p = 1 / (1 + np.exp(-np.clip(X @ th, -40, 40)))
        g = X.T @ (y - p); Hm = X.T @ (X * (p * (1 - p))[:, None]) + 1e-6 * np.eye(3)
        step = np.linalg.solve(Hm, g); th += step
        if np.abs(step).max() < 1e-8:
            break
    return float(th[0]), float(th[1]), float(th[2])


def predict(th, pts) -> dict:
    ps = [_p(th, T, w) for T, w, _ in pts]
    pred = sum(ps); sd = math.sqrt(sum(p * (1 - p) for p in ps)); obs = sum(c for *_, c in pts)
    ok = abs(obs - pred) <= max(2 * sd, TOL_CALLS)
    return {"calls": len(pts), "predicted": round(pred, 1), "sd": round(sd, 2), "observed": obs, "predicted_ok": ok}


def read(arm_pts: dict[str, list], validity: dict) -> dict:
    out: dict = {"validity": validity}
    if not all(validity.values()):
        out["reading"] = "no reading"
        return out
    th = fit([p for a in W_ARMS_A for p in arm_pts[a]])
    out["fit_on_a"] = {"a": round(th[0], 3), "b_per_10C": round(th[1], 3), "c_per_100us": round(th[2], 3)}
    out["forward_b"] = {a: predict(th, arm_pts[a]) for a in W_ARMS_B}
    n_ok = sum(v["predicted_ok"] for v in out["forward_b"].values())
    signs = th[1] > 0 and th[2] > 0
    out["n_predicted"] = n_ok
    out["reading"] = ("the margin law holds forward" if signs and n_ok >= 3 else
                      "the margin law fails forward" if (not signs) or n_ok <= 1 else "partly")
    return out


_RUN = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) run (\S+)\.jsonl", re.M)
_S171 = re.compile(r"nd s171: ND_HMX_KEEPHVX=\S+ ND_LINE_US=\S+ wait_us=(\d+) bits=(\d+)")
_LINE = re.compile(r"nd line: ND_LINE=\S+ bits=(\d+)")


def flags_ok(log: str, arm: str) -> bool:
    c = cls_of(arm)
    s, l = _S171.findall(log), _LINE.findall(log)
    if not s or not l:
        return False
    if c == "C" or WAIT.get(c) == 0:
        return all(int(b) == 0 for _, b in s) and all(int(b) == 0 for b in l)
    return all(int(u) == WAIT[c] for u, _ in s) and all(int(b) == 256 for b in l)


def read_dir(d: Path, want_threads: int) -> dict:
    from bench.nd_s135 import arm_stats, threads_ok, D_MIN_VARYING, FIX_MAX_VARYING
    log = (d / "m9.log").read_text(errors="replace")
    t_run = {Path(f).name: datetime.strptime(t, "%Y-%m-%d %H:%M:%S").timestamp() for t, f in _RUN.findall(log)}
    samples = []
    for line in (d / "temps.tsv").read_text().splitlines():
        a, b = line.split()[:2]
        if b != "None":
            samples.append((float(a), float(b)))
    rows = {a: [json.loads(x) for x in open(d / f"{a}.jsonl") if x.strip()] for a in ARMS}
    ref = reference([rows["C_a"], rows["C_b"]])
    arm_pts, matched = {}, []
    for a in W_ARMS_A + W_ARMS_B:
        temps = temp_at(call_times(rows[a], t_run[a]), samples)
        matched += [t is not None for t in temps]
        arm_pts[a] = points(rows[a], temps, ref, WAIT[cls_of(a)])
    lane = {a: (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else "" for a in ARMS}
    st = {a: arm_stats(rows[a]) for a in ARMS}
    validity = {"C_fixes": all(st[a]["varying"] <= FIX_MAX_VARYING for a in ("C_a", "C_b")),
                "W0_varies": all(st[a]["varying"] >= D_MIN_VARYING for a in ("W0_a", "W0_b")),
                "threads_ok": all(threads_ok(lane[a], want_threads) for a in ARMS),
                "flags_ok": all(flags_ok(lane[a], a) for a in ARMS),
                "temps_matched": sum(matched) / max(1, len(matched)) >= MIN_MATCHED}
    r = read(arm_pts, validity)
    r["changed_share"] = {a: round(sum(c for *_, c in arm_pts[a]) / max(1, len(arm_pts[a])), 3) for a in arm_pts}
    return r


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 4), indent=1))
    else:
        print(__doc__)

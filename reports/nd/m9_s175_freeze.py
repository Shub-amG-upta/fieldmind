"""Freeze a chip's margin law and wait-only model from its M9-S172 pass a (amendment M9-S175 / M9-S176: "computed exactly as above").

Same calls and same code path as bench/nd_s172.py: reference from the fix arms, call times from the queue's "run" lines, nearest 2-s
temperature within 10 s, first 2 calls set aside, failed calls set aside; maximum-likelihood fit on the four _a W arms.
The wait-only model is the same fit without the temperature term.

    python reports/nd/m9_s175_freeze.py <m9_s172 dir> <m9.log> <temps.tsv> <fix arms, comma-separated>

Prints the fitted parameters and the counts behind them; it writes nothing (the caller adds the values to m9_s175_frozen.json).
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from bench import nd_s172 as S  # noqa: E402


def fit_wait_only(pts):
    import numpy as np
    X = np.array([[1.0, -w / 100] for _, w, _ in pts]); y = np.array([c for *_, c in pts], float)
    th = np.zeros(2)
    for _ in range(100):
        p = 1 / (1 + np.exp(-np.clip(X @ th, -40, 40)))
        g = X.T @ (y - p); Hm = X.T @ (X * (p * (1 - p))[:, None]) + 1e-6 * np.eye(2)
        step = np.linalg.solve(Hm, g); th += step
        if np.abs(step).max() < 1e-8:
            break
    return float(th[0]), float(th[1])


def pass_a_points(d: Path, log: Path, temps: Path, fix_arms: list[str]):
    t_run = {Path(f).name: datetime.strptime(t, "%Y-%m-%d %H:%M:%S").timestamp()
             for t, f in S._RUN.findall(log.read_text(errors="replace"))}
    samples = [(float(a), float(b)) for a, b in (l.split()[:2] for l in temps.read_text().splitlines()) if b != "None"]
    load = lambda a: [json.loads(x) for x in open(d / f"{a}.jsonl") if x.strip()]
    ref = S.reference([load(a) for a in fix_arms])
    pts, matched, per_arm = [], [], {}
    for a in S.W_ARMS_A:
        rows = load(a)
        temps_a = S.temp_at(S.call_times(rows, t_run[a]), samples)
        matched += [t is not None for t in temps_a]
        p = S.points(rows, temps_a, ref, S.WAIT[S.cls_of(a)])
        per_arm[a] = (len(p), sum(c for *_, c in p))
        pts += p
    return pts, per_arm, sum(matched) / max(1, len(matched)), len(ref)


if __name__ == "__main__":
    d, log, temps, fixes = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4].split(",")
    pts, per_arm, matched, n_ref = pass_a_points(d, log, temps, fixes)
    a, b, c = S.fit(pts)
    wa, wc = fit_wait_only(pts)
    print(json.dumps({"fix_arms": fixes, "reference_prompts": n_ref, "temps_matched": round(matched, 4),
                      "per_arm_calls_changed": per_arm, "n": len(pts),
                      "law": {"a": a, "b_per_10C": b, "c_per_100us": c},
                      "wait_only": {"a": wa, "c_per_100us": wc}}, indent=1))

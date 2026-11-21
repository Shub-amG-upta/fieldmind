"""Flip-fitted answer-change law (S, post hoc, 22 Nov; no board calls).

The 21 Nov law fits the run-to-run NOISE (all positions) and derives the flip chance q(n, g) from it. M9-S116 showed that
this under-predicts new prompts' change rate ~2x, and the same happens in-sample on M9-S116's own rows (noise fitted on
them, pairs' own gaps): the noise fit is dominated by positions with comfortable gaps, while flips happen at near-ties.
Here the SAME physical form is fitted to what it predicts, the flips (discrete-time hazard up to the first divergence):

    q(n, g) = pi(n) * S_nu( g / s(n, g) ),  pi = logistic(a0 + a1 ln n),  s = exp(a + b ln n + c ln(g + 0.05))

    python bench/nd_hazard/flipfit.py            # ND_ROOT = a full nd-paper checkout (sweeps + M9-S116 rows)
"""
from __future__ import annotations

import collections
import json
import math
import os
import sys

import numpy as np
from scipy import stats
from scipy.optimize import minimize

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SETS, gap, load, pairs_events  # noqa: E402

G0 = 0.05           # DESIGN (as the 21 Nov law): gap offset inside the log, not fitted
SKIP = 2            # first 2 calls of a session set aside (M9-17)


def bad(r: dict) -> bool:
    """Garbage run ('@@' or a non-finite log-probability), as bench/nd_hazard/s116.py."""
    if "@@" in (r.get("reply") or ""):
        return True
    for t in r.get("tokens") or []:
        lp = t.get("logprob")
        if lp is None or (isinstance(lp, float) and not math.isfinite(lp)):
            return True
        if any(v is None or (isinstance(v, float) and not math.isfinite(v)) for v in (t.get("top") or {}).values()):
            return True
    return False


def source_of(pid) -> int:
    """Prompt ids are T<length>_s<source>: the source number (leave-one-source-out groups); -1 if not that form."""
    tail = str(pid).rsplit("_s", 1)
    return int(tail[1]) if len(tail) == 2 and tail[1].isdigit() else -1


def events(rows: list[dict]) -> np.ndarray:
    """(pair id, n, g, flipped, source) for every position up to and including the first divergence, clean runs only."""
    out = []
    for k, (pid, n, _, ev) in enumerate(pairs_events([r for r in rows if not bad(r)], skip=SKIP)):
        for _, g, _, d in ev:
            out.append((k, float(n), 1.0 if g is None else float(g), float(d), source_of(pid)))
    return np.array(out, float)


def q(th: np.ndarray, n: np.ndarray, g: np.ndarray) -> np.ndarray:
    a0, a1, a, b, c, lnu = th
    pi = 1 / (1 + np.exp(-(a0 + a1 * np.log(n))))
    s = np.exp(a + b * np.log(n) + c * np.log(g + G0))
    return np.clip(pi * stats.t.sf(g / s, np.exp(lnu) + 1.0), 1e-9, 1 - 1e-9)


def fit(E: np.ndarray, start=(0.0, 0.0, -4.0, 0.1, 0.1, 0.5), starts=(0.0, -5.0, 3.0)) -> np.ndarray:
    n, g, y = E[:, 1], E[:, 2], E[:, 3]

    def nll(th):
        p = q(th, n, g)
        return -np.sum(y * np.log(p) + (1 - y) * np.log(1 - p))
    best = None
    for a0 in starts:                       # a few starts: the zero-inflation intercept is weakly identified
        r = minimize(nll, np.array((a0, *start[1:])), method="L-BFGS-B",
                     bounds=[(-40, 40), (-10, 10), (-15, 5), (-3, 3), (-3, 3), (-3, 5)])
        if best is None or r.fun < best.fun:
            best = r
    return best.x


def pair_rate(th: np.ndarray, E: np.ndarray) -> tuple[float, float]:
    """Mean predicted vs observed change rate over the pairs in E (each pair: its own positions to the first divergence)."""
    pid = E[:, 0].astype(int)
    keep = collections.defaultdict(lambda: 1.0)
    obs = collections.defaultdict(float)
    for i, qi, yi in zip(pid, q(th, E[:, 1], E[:, 2]), E[:, 3]):
        keep[i] *= (1 - qi)
        obs[i] = max(obs[i], yi)
    ks = sorted(keep)
    return float(np.mean([1 - keep[k] for k in ks])), float(np.mean([obs[k] for k in ks]))


def ref_predict(th: np.ndarray, ref_rows: list[dict]) -> dict:
    """M9-S116's registered route: one reference call per prompt (rep 1, else rep 0, clean), all its tokens' gaps."""
    by = collections.defaultdict(list)
    for r in ref_rows:
        by[r["id"]].append(r)
    out = {}
    for pid, calls in by.items():
        c = next((c for rep in (1, 0) for c in calls if c.get("rep") == rep and c.get("status") == "ok" and c.get("tokens") and not bad(c)), None)
        if c is None:
            continue
        g = np.array([x if (x := gap(t)) is not None else 1.0 for t in c["tokens"]], float)
        out[pid] = 1 - float(np.prod(1 - q(th, np.full(len(g), float(c["length"])), g)))
    return out


def clean_pairs(rows: list[dict]) -> dict:
    """Observed: per prompt, the share of same-session pairs of clean runs whose token ids differ."""
    import itertools
    by_s = collections.defaultdict(list)
    for r in rows:
        by_s[r["session"]].append(r)
    d = collections.defaultdict(list)
    for rs in by_s.values():
        by = collections.defaultdict(list)
        for r in rs[SKIP:]:
            if r.get("status") == "ok" and r.get("tokens") and not bad(r):
                by[r["id"]].append(r)
        for pid, v in by.items():
            d[pid] += [int([t["id"] for t in a["tokens"]] != [t["id"] for t in b["tokens"]]) for a, b in itertools.combinations(v, 2)]
    return {k: float(np.mean(v)) for k, v in d.items() if v}


S116 = {"v75_t4": ("sm8650", "D"), "v75_t3": ("sm8650", "T3"), "v79_t6": ("sm8750", "D"), "v79_t5": ("sm8750", "T5")}


def main() -> int:
    root = os.environ.get("ND_ROOT", ".") + "/results/nd/"
    out = {}
    for name in S116:
        folder, files, chip, thr = SETS[name]
        E = events([r for f in files for r in load(folder, f)])
        th = fit(E)
        ins = pair_rate(th, E)
        # leave one source out on the sweep
        loso_p, loso_o = [], []
        for s in np.unique(E[:, 4]):
            m = E[:, 4] == s
            t2 = fit(E[~m], start=tuple(th), starts=(th[0],))
            p, o = pair_rate(t2, E[m])
            loso_p.append(p); loso_o.append(o)
        # out of sample: M9-S116 (registered reference route; clean part only)
        c, arm = S116[name]
        ref = [json.loads(x) for x in open(f"{root}m9_s116_{c}/{arm}_R.jsonl")]
        test = [json.loads(x) for f in ("LA", "LB") for x in open(f"{root}m9_s116_{c}/{arm}_{f}.jsonl")]
        pr, ob = ref_predict(th, ref), clean_pairs(test)
        ks = sorted(set(pr) & set(ob))
        out[name] = {"params": [round(float(v), 4) for v in th], "nu": round(float(np.exp(th[5]) + 1), 2),
                     "in_sample": [round(v, 4) for v in ins],
                     "loso_sweep": [round(float(np.mean(loso_p)), 4), round(float(np.mean(loso_o)), 4)],
                     "s116_clean": [round(float(np.mean([pr[k] for k in ks])), 4), round(float(np.mean([ob[k] for k in ks])), 4)],
                     "s116_prompts": len(ks)}
        print(name, json.dumps(out[name]), flush=True)
    json.dump(out, open(os.environ.get("ND_OUT", "flipfit.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())

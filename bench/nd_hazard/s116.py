"""M9-S116 (pre-registered, reports/nd/m9_cause_prereg.md): does the answer-change law predict NEW prompts?

The law (reports/nd/prediction_formulas_2026-11-21.md) was fitted post hoc on the length sweeps (TEP prompts). Here its
parameters are frozen BEFORE any M9-S116 call, then it predicts, from one reference session's top-1 / top-2 gaps, how often
two later runs of each new prompt (boiler-agent text, never used in any fit) differ. The predictions are written, with
their sha256 and laptop time, before the first test pass starts.

    python bench/nd_hazard/s116.py sources reports/data/nd_requests.json --out reports/data/nd_s116_sources.json
    python bench/nd_hazard/s116.py params --out reports/data/nd_s116_params.json        # needs ND_ROOT, ND_LOCAL
    python bench/nd_hazard/s116.py predict PARAMS SETTING R.jsonl --out pred.json
    python bench/nd_hazard/s116.py score PARAMS pred.json LA.jsonl LB.jsonl --out score.json
"""
from __future__ import annotations

import argparse
import collections
import datetime
import hashlib
import itertools
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zit  # noqa: E402
from common import gap  # noqa: E402

LENGTHS = [1400, 480, 2500, 1000, 1900]   # DESIGN (M9-S116): pass-A order; all five are sweep lengths (lookup baseline)
PER_SOURCE = 6                            # DESIGN: agent prompts joined per source (shortest join > 2,500 tokens)
SKIP = 2                                  # first 2 calls of every session set aside (M9-17)
TOL_RATE = 0.03                           # DESIGN: P1 tolerance floor (out-of-sample errors so far 0.006-0.039)
TOL_CELL = 0.05                           # DESIGN: P2 per-length tolerance floor
MIN_CELLS = 4                             # DESIGN: P2 needs 4 of the 5 lengths within tolerance
SETTINGS = ("v75_t4", "v75_t3", "v79_t6", "v79_t5")


def bad(r: dict) -> bool:
    """A garbage run: '@@' in the reply or a non-finite log-probability (the v79 6-thread NaN runs)."""
    if "@@" in (r.get("reply") or ""):
        return True
    for t in r.get("tokens") or []:
        lp = t.get("logprob")
        if lp is None or (isinstance(lp, float) and not math.isfinite(lp)):
            return True
        if any(v is None or (isinstance(v, float) and not math.isfinite(v)) for v in (t.get("top") or {}).values()):
            return True
    return False


def sha(path: str) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


# ---------------------------------------------------------------- sources
def sources(doc: dict) -> dict:
    rq = doc["requests"]
    k = len(rq) // PER_SOURCE
    out = [{"id": i, "from_ids": [r["id"] for r in rq[i * PER_SOURCE:(i + 1) * PER_SOURCE]],
            "prompt": "\n\n".join(r["prompt"] for r in rq[i * PER_SOURCE:(i + 1) * PER_SOURCE])} for i in range(k)]
    return {"note": f"M9-S116 sources: the boiler-agent prompts of reports/data/nd_requests.json in file order, joined "
                    f"{PER_SOURCE} at a time with a blank line ({k} sources; the last {len(rq) - k * PER_SOURCE} unused). "
                    "Text only; plant data synthetic. Never used to fit the law.", "requests": out}


# ---------------------------------------------------------------- pairs (the outcome)
def pairs(rows: list[dict]):
    """(prompt id, length, differs) for every same-session pair of ok calls with tokens, session's first SKIP rows aside."""
    by_s = collections.defaultdict(list)
    for r in rows:
        by_s[r.get("session")].append(r)
    for sess, rs in by_s.items():
        by = collections.defaultdict(list)
        for r in rs[SKIP:]:
            if r.get("status") == "ok" and r.get("tokens"):
                by[r["id"]].append(r)
        for pid, calls in by.items():
            for a, b in itertools.combinations(calls, 2):
                yield pid, a["length"], int([t["id"] for t in a["tokens"]] != [t["id"] for t in b["tokens"]])


# ---------------------------------------------------------------- frozen parameters
def _glaw(rows):
    from scipy.optimize import minimize
    x = np.array([[math.log(r["length"]), bad(r)] for r in rows[SKIP:] if r.get("status") == "ok" and r.get("tokens")], float)
    if x[:, 1].sum() == 0:
        return None

    def f(th):
        p = np.clip(1 / (1 + np.exp(-(th[0] + th[1] * x[:, 0]))), 1e-9, 1 - 1e-9)
        return -np.sum(x[:, 1] * np.log(p) + (1 - x[:, 1]) * np.log(1 - p))
    return [float(v) for v in minimize(f, [0, 0]).x]


def params() -> dict:
    import zit2
    from common import SETS, load
    out = {}
    for name in SETTINGS:
        folder, files, chip, thr = SETS[name]
        rows_by_file = [load(folder, f) for f in files]
        rows = [r for rs in rows_by_file for r in rs]
        N, _, _ = zit2.tables2([r for r in rows if not bad(r)])
        par = zit.fit_noise(N)
        obs = [p for rs in rows_by_file for p in pairs(rs)]
        by_len = collections.defaultdict(list)
        for _, n, d in obs:
            by_len[n].append(d)
        out[name] = {"chip": chip, "threads": thr, "fit_data": f"results/nd/{folder}/{{{','.join(files)}}}.jsonl",
                     "pi": [float(v) for v in par["pi"]], "t": [float(v) for v in par["t"]],
                     "garbage": _glaw(rows),
                     "baseline_constant": float(np.mean([d for _, _, d in obs])),
                     "baseline_lookup": {str(n): float(np.mean(by_len[n])) for n in LENGTHS}}
    return {"note": "M9-S116 frozen parameters: zero-inflated scaled-t noise (zit.fit_noise on zit2.tables2, clean runs), "
                    "garbage law logit = g0 + g1 ln n (None = no garbage run in the fit data), and the two baselines "
                    "(the sweep's pooled pair-divergence rate; the sweep's rate at each test length).",
            "settings": out}


# ---------------------------------------------------------------- prediction
def p_change(prm: dict, n: int, gaps: list[float]) -> float:
    par = {"pi": prm["pi"], "t": prm["t"]}
    g = np.array(gaps, float)
    keep = float(np.prod(1 - zit.q_flip(par, np.full(len(g), float(n)), g))) if len(g) else 1.0
    gam = 0.0 if prm.get("garbage") is None else 1 / (1 + math.exp(-(prm["garbage"][0] + prm["garbage"][1] * math.log(n))))
    return 1 - (1 - gam) ** 2 * keep


def reference(calls: list[dict]):
    """The prompt's reference call: rep 1 if ok and clean, else rep 0 if ok and clean, else None."""
    for rep in (1, 0):
        for c in calls:
            if c.get("rep") == rep and c.get("status") == "ok" and c.get("tokens") and not bad(c):
                return c
    return None


def predict(prm: dict, ref_rows: list[dict]) -> dict:
    by = collections.defaultdict(list)
    for r in ref_rows:
        by[r["id"]].append(r)
    per, excluded = {}, []
    for pid, calls in sorted(by.items()):
        c = reference(calls)
        if c is None:
            excluded.append(pid)
            continue
        gaps = [g if (g := gap(t)) is not None else 1.0 for t in c["tokens"]]
        per[pid] = {"length": c["length"], "p": p_change(prm, c["length"], gaps), "ref_rep": c["rep"]}
    by_len = collections.defaultdict(list)
    for v in per.values():
        by_len[v["length"]].append(v["p"])
    return {"per_prompt": per, "excluded": excluded, "pooled": float(np.mean([v["p"] for v in per.values()])),
            "by_length": {str(n): float(np.mean(v)) for n, v in sorted(by_len.items())}}


# ---------------------------------------------------------------- scoring (the registered readings)
def _mean_se(xs):
    xs = np.array(xs, float)
    return float(xs.mean()), (float(xs.std(ddof=1) / math.sqrt(len(xs))) if len(xs) > 1 else float("inf"))


def score(prm: dict, pred: dict, rows: list[dict]) -> dict:
    per = pred["per_prompt"]
    obs = collections.defaultdict(list)
    law, const, look, y = [], [], [], []
    for pid, n, d in pairs(rows):
        if pid not in per:
            continue
        obs[pid].append(d)
        law.append(per[pid]["p"]); const.append(prm["baseline_constant"]); look.append(prm["baseline_lookup"][str(n)]); y.append(d)
    pids = sorted(obs)
    o_rate, o_se = _mean_se([np.mean(obs[k]) for k in pids])
    p_rate = float(np.mean([per[k]["p"] for k in pids]))
    tol = max(TOL_RATE, 2 * o_se)
    cells = {}
    for n in sorted({per[k]["length"] for k in pids}):
        ks = [k for k in pids if per[k]["length"] == n]
        o, se = _mean_se([np.mean(obs[k]) for k in ks])
        p = float(np.mean([per[k]["p"] for k in ks]))
        cells[str(n)] = {"prompts": len(ks), "pred": p, "obs": o, "tol": max(TOL_CELL, 2 * se), "ok": abs(o - p) <= max(TOL_CELL, 2 * se)}
    y = np.array(y, float)
    brier = {k: float(np.mean((np.array(v) - y) ** 2)) for k, v in (("law", law), ("constant", const), ("lookup", look))}
    within = sum(c["ok"] for c in cells.values())
    return {"prompts": len(pids), "pairs": int(len(y)), "pred": p_rate, "obs": o_rate, "obs_se": o_se, "tol": tol,
            "P1_rate": "pass" if abs(o_rate - p_rate) <= tol else "fail",
            "cells": cells, "P2_shape": "pass" if within >= MIN_CELLS else "fail", "cells_within": within,
            "brier": brier, "P3_skill": "pass" if brier["law"] < min(brier["constant"], brier["lookup"]) else "fail"}


def reading(arms: dict) -> dict:
    """Across arms: P4 ordering (the arm predicted higher is observed higher) and the headline."""
    out = {}
    if len(arms) == 2:
        (a, sa), (b, sb) = arms.items()
        if sa["pred"] == sb["pred"]:
            out["P4_order"] = "n/a (equal predictions)"
        else:
            hi, lo = (sa, sb) if sa["pred"] > sb["pred"] else (sb, sa)
            out["P4_order"] = "pass" if hi["obs"] > lo["obs"] else "fail"
    p1 = [s["P1_rate"] == "pass" for s in arms.values()]
    out["headline"] = ("the law predicts the new prompts' change rate" if all(p1) else
                       "partly: the rate is predicted in some arms only" if any(p1) else
                       "the law does not predict the new prompts' change rate")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    s = sub.add_parser("sources"); s.add_argument("requests"); s.add_argument("--out", required=True)
    p = sub.add_parser("params"); p.add_argument("--out", required=True)
    q = sub.add_parser("predict"); q.add_argument("params"); q.add_argument("setting"); q.add_argument("ref"); q.add_argument("--out", required=True)
    c = sub.add_parser("score"); c.add_argument("params"); c.add_argument("arms", nargs="+", help="SETTING:pred.json:LA.jsonl,LB.jsonl")
    c.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rd = lambda path: [json.loads(x) for x in open(path)]  # noqa: E731
    if a.what == "sources":
        json.dump(sources(json.load(open(a.requests))), open(a.out, "w"), indent=1)
    elif a.what == "params":
        json.dump(params(), open(a.out, "w"), indent=1)
    elif a.what == "predict":
        prm = json.load(open(a.params))["settings"][a.setting]
        res = predict(prm, rd(a.ref)) | {"setting": a.setting, "params_sha256": sha(a.params), "ref_sha256": sha(a.ref),
                                         "written_laptop_time": datetime.datetime.now().isoformat(timespec="seconds")}
        json.dump(res, open(a.out, "w"), indent=1)
        print(json.dumps({k: res[k] for k in ("setting", "pooled", "by_length", "excluded")}))
    else:
        P = json.load(open(a.params))["settings"]
        arms = {}
        for spec in a.arms:
            setting, pred_path, files = spec.split(":")
            rows = [r for f in files.split(",") for r in rd(f)]
            arms[setting] = score(P[setting], json.load(open(pred_path)), rows)
        res = {"arms": arms} | reading(arms)
        json.dump(res, open(a.out, "w"), indent=1)
        print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

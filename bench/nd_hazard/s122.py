"""M9-S122 (pre-registered, reports/nd/m9_cause_prereg.md): does the flip-fitted law (v2) predict a THIRD prompt family?

v2 (prediction_formulas_v2_2026-11-22.md) was chosen after M9-S116 failed on the rate, so its M9-S116 numbers are post hoc.
Here its constants are fitted on everything before (the length sweeps, TEP prompts, and M9-S116, boiler-agent prompts) and
FROZEN, then it predicts GSM8K word problems joined 32 per source (never used in any fit) from one reference session, before
the test passes run. Readings P1-P4 as M9-S116 (bench/nd_hazard/s116.py), plus P5: which pairs change (AUC within length).

    python bench/nd_hazard/s122.py sources reports/data/nd_gsm8k_requests.json --out reports/data/nd_s122_sources.json
    python bench/nd_hazard/s122.py params --out reports/data/nd_s122_params.json        # ND_ROOT = full checkout
    python bench/nd_hazard/s122.py predict PARAMS SETTING R.jsonl --out pred.json
    python bench/nd_hazard/s122.py score PARAMS SETTING:pred.json:LA.jsonl,LB.jsonl ... --out score.json
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flipfit  # noqa: E402
import s116  # noqa: E402
from common import SETS, gap, load  # noqa: E402

PER_SOURCE = 32       # DESIGN (M9-S122): GSM8K questions joined per source; 9 sources of 2,649-3,085 Llama-3.2 tokens
AUC_MIN = 0.70        # DESIGN: P5 passes if the mean within-length AUC of the per-prompt predictions is >= 0.70
LENGTHS = s116.LENGTHS
SETTINGS = s116.SETTINGS
S116_ARMS = {"v75_t4": ("sm8650", "D"), "v75_t3": ("sm8650", "T3"), "v79_t6": ("sm8750", "D"), "v79_t5": ("sm8750", "T5")}


def sources(doc: dict) -> dict:
    rq = doc["requests"]
    k = len(rq) // PER_SOURCE
    out = [{"id": i, "from_ids": [r["id"] for r in rq[i * PER_SOURCE:(i + 1) * PER_SOURCE]],
            "prompt": "\n\n".join(r["prompt"] for r in rq[i * PER_SOURCE:(i + 1) * PER_SOURCE])} for i in range(k)]
    return {"note": f"M9-S122 sources: the GSM8K questions of reports/data/nd_gsm8k_requests.json in file order, joined "
                    f"{PER_SOURCE} at a time with a blank line ({k} sources; the last {len(rq) - k * PER_SOURCE} unused). "
                    "Never used to fit the law.", "requests": out}


def _events(rows_list):
    """Pool flip events of several row sets, keeping pair ids distinct."""
    out, off = [], 0
    for rows in rows_list:
        E = flipfit.events(rows)
        if len(E):
            E[:, 0] += off
            off = int(E[:, 0].max()) + 1
            out.append(E)
    return np.concatenate(out)


def params() -> dict:
    root = os.environ.get("ND_ROOT", ".") + "/results/nd/"
    out = {}
    for name in SETTINGS:
        folder, files, chip, thr = SETS[name]
        sweep = [load(folder, f) for f in files]
        c, arm = S116_ARMS[name]
        new = [[json.loads(x) for x in open(f"{root}m9_s116_{c}/{arm}_{s}.jsonl")] for s in ("R", "LA", "LB")]
        th = flipfit.fit(_events(sweep + new))
        allrows = [r for rs in sweep + new for r in rs]
        obs = [p for rs in sweep + new for p in s116.pairs(rs)]
        by_len = collections.defaultdict(list)
        for _, n, d in obs:
            by_len[n].append(d)
        out[name] = {"chip": chip, "threads": thr, "theta": [float(v) for v in th],
                     "fit_data": [f"results/nd/{folder}/{{{','.join(files)}}}.jsonl", f"results/nd/m9_s116_{c}/{arm}_{{R,LA,LB}}.jsonl"],
                     "garbage": s116._glaw(allrows),
                     "baseline_constant": float(np.mean([d for _, _, d in obs])),
                     "baseline_lookup": {str(n): float(np.mean(by_len[n])) for n in LENGTHS}}
    return {"note": "M9-S122 frozen parameters: v2 flip-fitted law (flipfit.q, theta = a0 a1 a b c ln(nu-1)) on the length sweeps "
                    "and M9-S116 pooled, garbage law logit = g0 + g1 ln n on the same rows (None = no garbage run), and the "
                    "two baselines (pooled pair rate of the fit rows; their rate at each test length).", "settings": out}


def p_change(prm: dict, n: int, gaps: list[float]) -> float:
    g = np.array(gaps, float)
    keep = float(np.prod(1 - flipfit.q(np.array(prm["theta"]), np.full(len(g), float(n)), g))) if len(g) else 1.0
    gam = 0.0 if prm.get("garbage") is None else 1 / (1 + math.exp(-(prm["garbage"][0] + prm["garbage"][1] * math.log(n))))
    return 1 - (1 - gam) ** 2 * keep


def predict(prm: dict, ref_rows: list[dict]) -> dict:
    by = collections.defaultdict(list)
    for r in ref_rows:
        by[r["id"]].append(r)
    per, excluded = {}, []
    for pid, calls in sorted(by.items()):
        c = s116.reference(calls)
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


def auc(p, y) -> float | None:
    p, y = np.asarray(p, float), np.asarray(y, int)
    pos, neg = p[y == 1], p[y == 0]
    if not len(pos) or not len(neg):
        return None
    return float(np.mean([(a > b) + 0.5 * (a == b) for a in pos for b in neg]))


def auc_within(pred: dict, rows: list[dict]) -> dict:
    per = pred["per_prompt"]
    D = collections.defaultdict(lambda: ([], []))
    for pid, n, d in s116.pairs(rows):
        if pid in per:
            D[n][0].append(per[pid]["p"])
            D[n][1].append(d)
    by = {str(n): auc(*D[n]) for n in sorted(D)}
    vals = [v for v in by.values() if v is not None]
    return {"by_length": by, "mean": float(np.mean(vals)) if vals else None}


def score(prm: dict, pred: dict, rows: list[dict]) -> dict:
    s = s116.score(prm, pred, rows)
    a = auc_within(pred, rows)
    s["auc_within_length"] = a
    s["P5_which"] = "no reading" if a["mean"] is None else ("pass" if a["mean"] >= AUC_MIN else "fail")
    return s


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    s = sub.add_parser("sources"); s.add_argument("requests"); s.add_argument("--out", required=True)
    p = sub.add_parser("params"); p.add_argument("--out", required=True)
    q = sub.add_parser("predict"); q.add_argument("params"); q.add_argument("setting"); q.add_argument("ref"); q.add_argument("--out", required=True)
    c = sub.add_parser("score"); c.add_argument("params"); c.add_argument("arms", nargs="+"); c.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rd = lambda path: [json.loads(x) for x in open(path)]  # noqa: E731
    if a.what == "sources":
        json.dump(sources(json.load(open(a.requests))), open(a.out, "w"), indent=1)
    elif a.what == "params":
        json.dump(params(), open(a.out, "w"), indent=1)
    elif a.what == "predict":
        prm = json.load(open(a.params))["settings"][a.setting]
        res = predict(prm, rd(a.ref)) | {"setting": a.setting, "params_sha256": s116.sha(a.params), "ref_sha256": s116.sha(a.ref),
                                         "written_laptop_time": datetime.datetime.now().isoformat(timespec="seconds")}
        json.dump(res, open(a.out, "w"), indent=1)
        print(json.dumps({k: res[k] for k in ("setting", "pooled", "by_length", "excluded")}))
    else:
        P = json.load(open(a.params))["settings"]
        arms = {}
        for spec in a.arms:
            setting, pred_path, files = spec.split(":")
            arms[setting] = score(P[setting], json.load(open(pred_path)), [r for f in files.split(",") for r in rd(f)])
        res = {"arms": arms} | s116.reading(arms)
        res["P5"] = {k: v["P5_which"] for k, v in arms.items()}
        json.dump(res, open(a.out, "w"), indent=1)
        print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

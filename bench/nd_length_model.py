"""Post hoc (NOT registered): does answer length predict how often an NPU answer's TEXT changes? (S, 21 Nov)

Model: at the default, every generated token has a small chance of flipping its choice (a near-tie decided by the NPU's
run-to-run wobble); once one token flips, the rest of the reply follows a different path. If the per-token flip hazard is p,
two runs of an L-token answer differ with probability 1 - (1 - p)^L.

A. Empirical hazard: for pairs of calls to the same prompt (same session, first 2 calls set aside), the position of the first
   differing token; p = divergences / positions at risk. Fitted on runs that saved token ids (ST-1, M9-S76).
B. Prediction vs observation: the pairwise text-difference rate predicted from p and each task's answer length, against the
   observed rate on tasks of very different length (MMLU ~2 tokens, ST-1 16, agent ~33, GSM8K ~200).
C. Mechanistic (uses no divergences): per-run noise on each token's top-1/top-2 gap (sigma, from pairs with an identical
   prefix) and each token's gap g give a per-token disagreement chance 2r(1-r), r = Phi(-g/sigma); per-prompt prediction
   1 - prod(1 - 2r(1-r)) against the observed per-prompt divergence rate.

    python -m bench.nd_length_model --root <checkout with results/nd of both chips> [--root-local <S checkout>]
"""
from __future__ import annotations

import argparse
import collections
import itertools
import json
import math
import os
import statistics
import sys

SKIP = 2


def rows(path):
    return [json.loads(line) for line in open(path)] if os.path.exists(path) else []


def by_prompt(rs, key="session"):
    out = collections.defaultdict(list)
    for r in rs[SKIP:]:
        if r.get("status") == "ok":
            out[(r.get(key), r["id"])].append(r)
    return out


def hazard(rs):
    """Divergences and positions at risk over all same-session pairs (token ids)."""
    div = risk = 0
    for calls in by_prompt(rs).values():
        seqs = [[t["id"] for t in c.get("tokens") or []] for c in calls]
        for a, b in itertools.combinations(seqs, 2):
            L = min(len(a), len(b))
            j = next((i for i in range(L) if a[i] != b[i]), None)
            if j is None:
                risk += L
            else:
                risk += j + 1
                div += 1
    return div, risk


def text_pairs(rs, length_of):
    """Observed pairwise text-difference rate, and the per-pair answer length used for prediction."""
    diff = tot = 0
    lens = []
    for calls in by_prompt(rs).values():
        for a, b in itertools.combinations(calls, 2):
            tot += 1
            diff += (a.get("reply") or "") != (b.get("reply") or "")
            lens.append(min(length_of(a), length_of(b)))
    return diff, tot, lens


def phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def gap(tok):
    v = sorted((x for x in (tok.get("top") or {}).values() if isinstance(x, (int, float)) and math.isfinite(x)), reverse=True)
    return v[0] - v[1] if len(v) > 1 else None


def mechanistic(rs):
    """sigma from gap differences at identical-prefix positions; per-prompt predicted vs observed pair divergence."""
    diffs = []
    groups = by_prompt(rs)
    for calls in groups.values():
        for a, b in itertools.combinations(calls, 2):
            ta, tb = a.get("tokens") or [], b.get("tokens") or []
            for x, y in zip(ta, tb):
                if x["id"] != y["id"]:
                    break
                ga, gb = gap(x), gap(y)
                if ga is not None and gb is not None:
                    diffs.append(ga - gb)
    if len(diffs) < 10:
        return None
    sigma = statistics.pstdev(diffs) / math.sqrt(2)
    pred, obs = [], []
    for calls in groups.values():
        mode = collections.Counter(json.dumps([t["id"] for t in c.get("tokens") or []]) for c in calls).most_common(1)[0][0]
        ref = next(c for c in calls if json.dumps([t["id"] for t in c.get("tokens") or []]) == mode)
        keep = 1.0
        for t in ref.get("tokens") or []:
            g = gap(t)
            if g is None:
                continue
            r = phi(-g / sigma) if sigma > 0 else 0.0
            keep *= 1 - 2 * r * (1 - r)
        pred.append(1 - keep)
        seqs = [[t["id"] for t in c.get("tokens") or []] for c in calls]
        pairs = list(itertools.combinations(seqs, 2))
        obs.append(sum(a != b for a, b in pairs) / len(pairs) if pairs else 0.0)
    return {"sigma_gap_nats": round(sigma, 5), "pairs_used": len(diffs), "pred_mean": round(statistics.mean(pred), 4),
            "obs_mean": round(statistics.mean(obs), 4),
            "spearman": round(spearman(pred, obs), 3) if len(pred) > 2 else None, "prompts": len(pred)}


def spearman(x, y):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    rx, ry = rank(x), rank(y)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else float("nan")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="checkout with results/nd/{st1_sm8750,m9_req100_sm8750,m9_gsm8k_*,m9_mmlu_sm8750}")
    ap.add_argument("--root-local", default=".", help="checkout with results/nd/st1_sm8650")
    a = ap.parse_args(argv)
    G = lambda p: os.path.join(a.root, "results", "nd", p)  # noqa: E731
    L = lambda p: os.path.join(a.root_local, "results", "nd", p)  # noqa: E731
    out = {}
    tok_len = lambda r: len(r.get("tokens") or [])  # noqa: E731
    dec_len = lambda r: int(r.get("decode") or 0)  # noqa: E731
    for chip, st1, agent, gsm, mmlu in (
            ("v79", G("st1_sm8750/D.jsonl"), [G("m9_req100_sm8750/D_a.jsonl"), G("m9_req100_sm8750/D_b.jsonl")],
             [G("m9_gsm8k_sm8750/D_s1.jsonl"), G("m9_gsm8k_sm8750/D_s2.jsonl")],
             [G("m9_mmlu_sm8750/D_s1.jsonl"), G("m9_mmlu_sm8750/D_s2.jsonl")]),
            ("v75", L("st1_sm8650/D.jsonl"), [], [G("m9_gsm8k_sm8650/D_s1.jsonl"), G("m9_gsm8k_sm8650/D_s2.jsonl")], [])):
        res = {}
        fit_div = fit_risk = 0
        for name, paths in (("ST-1 (16 tokens)", [st1]), ("agent M9-S76", agent)):
            d = r = 0
            for p in paths:
                dd, rr = hazard(rows(p))
                d, r = d + dd, r + rr
            if r:
                res[f"hazard {name}"] = {"divergences": d, "positions": r, "p": d / r}
                fit_div, fit_risk = fit_div + d, fit_risk + r
        p_hat = fit_div / fit_risk if fit_risk else None
        res["p_fitted (ST-1 + agent)"] = p_hat
        tasks = [("MMLU letter", mmlu, dec_len), ("ST-1 16 tokens", [st1], tok_len), ("agent JSON", agent, tok_len),
                 ("GSM8K working", gsm, dec_len)]
        for name, paths, lf in tasks:
            d = t = 0
            lens = []
            for p in paths:
                dd, tt, ll = text_pairs(rows(p), lf)
                d, t, lens = d + dd, t + tt, lens + ll
            if not t:
                continue
            pred = statistics.mean(1 - (1 - p_hat) ** n for n in lens) if p_hat is not None and lens else None
            res[name] = {"pairs": t, "observed_text_diff": round(d / t, 4), "median_len": statistics.median(lens),
                         "predicted": round(pred, 4) if pred is not None else None}
        res["mechanistic ST-1"] = mechanistic(rows(st1))
        if agent:
            res["mechanistic agent"] = mechanistic(rows(agent[0]) + rows(agent[1])[SKIP:])
        out[chip] = res
    print(json.dumps(out, indent=1, default=lambda x: round(x, 6) if isinstance(x, float) else str(x)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

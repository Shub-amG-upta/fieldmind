"""M9-S167 (pre-registered, reports/nd/m9_cause_prereg.md, weakness #6): a powered randomised heat run on the SM8650.
M9-S150's design with 80 blocks (40 C + 40 H) instead of 30, block order from seed 167. Scoring is M9-S125's (bench.nd_s125_129
score125: one-sided Fisher, H odd share > C odd share, ALPHA 0.05), on this run's rows only.
    python -m bench.nd_s167 plan
    python -m bench.nd_s167 score <S167.jsonl> <blocks.tsv>
80 blocks: power 0.84 to detect the pooled M9-S130 + M9-S150 effect (C 0.854, H 0.910, OR 1.73) at p < 0.05 (simulation,
2,000 draws, Fisher one-sided; 60 blocks 0.73, 70 blocks 0.78); the earlier 30-block runs had about 0.44.
"""
from __future__ import annotations

import json
import sys

import numpy as np

from bench.nd_s125_129 import score125

SEED, N_BLOCKS = 167, 80   # DESIGN (M9-S167): new seed; 80 blocks chosen by the power simulation above, before any call


def plan() -> list[str]:
    half = N_BLOCKS // 2
    return [("C", "H")[int(i)] for i in np.random.default_rng(SEED).permutation([0] * half + [1] * half)]


def score(rows: list[dict], blocks: list[tuple[int, str, float | None]]) -> dict:
    r = score125(rows, blocks)
    r["blocks_run"] = len(blocks)
    r["complete"] = len(blocks) == N_BLOCKS
    return r


FIRST_K = 4   # DESIGN (secondary, fixed 2026-11-23 before any call): the first 4 calls of each 12-call block


def score_first(rows: list[dict], blocks: list[tuple[int, str, float | None]], k: int = FIRST_K) -> dict:
    """Secondary (pre-registered before any call, reported, not the reading): the same one-sided Fisher on only the first k calls
    of each block, where a C block is still cool (post hoc in M9-S125 / S130 / S150, `reports/nd/rawdata_review_2026-11-23.md`)."""
    from scipy.stats import fisher_exact
    from bench.nd_s125_129 import odd_flags, BLOCK
    rows = [r for r in rows if "id" in r]
    f = odd_flags(rows)
    tot = {"C": [0, 0], "H": [0, 0]}
    for b, kind, _ in blocks:
        for x in f[b * BLOCK:b * BLOCK + k]:
            if x is not None:
                tot[kind][0] += x; tot[kind][1] += 1
    (oh, nh), (oc, nc) = tot["H"], tot["C"]
    p = float(fisher_exact([[oh, nh - oh], [oc, nc - oc]], alternative="greater").pvalue) if nh and nc else None
    return {"k": k, "H": {"odd": oh, "calls": nh}, "C": {"odd": oc, "calls": nc}, "p_one_sided": p}


if __name__ == "__main__":
    if sys.argv[1:2] == ["plan"]:
        print(" ".join(plan()))
    elif sys.argv[1:2] == ["score"]:
        blocks = []
        for line in open(sys.argv[3]):
            b, kind, t0 = line.split()[:3]
            blocks.append((int(b), kind, None if t0 == "None" else float(t0)))
        rows = [json.loads(x) for x in open(sys.argv[2]) if x.strip()]
        r = score(rows, blocks); r["secondary_first4"] = score_first(rows, blocks)
        print(json.dumps(r, indent=1))
    else:
        print(__doc__)

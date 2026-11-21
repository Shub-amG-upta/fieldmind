"""M9-S126 (registered check on M9-S122's test passes): does re-asking only the riskiest 20 % of prompts catch the changes?

    python bench/nd_hazard/s126.py <pred.json> <LA.jsonl> <LB.jsonl>

Prompts are ranked by the prediction M9-S122 wrote BEFORE its test passes; the top 20 % (rounded) are "flagged". Catch rate =
changed same-session pairs (token ids differ, first 2 calls of a session aside; s116.pairs) in flagged prompts / all changed
pairs. Reading "the margin flag works" if the catch rate is >= 2 x the flagged share (>= 40 %).
"""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s116  # noqa: E402

SHARE = 0.20      # DESIGN (M9-S126): re-ask budget, the share of prompts flagged
FACTOR = 2.0      # DESIGN: "works" if the catch rate is at least FACTOR x SHARE


def catch(pred: dict, rows: list[dict]) -> dict:
    per = pred["per_prompt"]
    chg = collections.Counter()
    for pid, _, d in s116.pairs(rows):
        if pid in per:
            chg[pid] += d
    ks = sorted(per, key=lambda k: (-per[k]["p"], str(k)))
    top = set(ks[:max(1, round(SHARE * len(ks)))])
    total = sum(chg.values())
    rate = sum(chg[k] for k in top) / total if total else None
    return {"prompts": len(ks), "flagged": len(top), "changed_pairs": total, "caught": sum(chg[k] for k in top),
            "catch_rate": rate,
            "reading": "no reading (no changed pairs)" if rate is None else
                       ("the margin flag works" if rate >= FACTOR * SHARE else "the margin flag does not work")}


if __name__ == "__main__":
    pred = json.load(open(sys.argv[1]))
    rows = [json.loads(x) for f in sys.argv[2:] for x in open(f)]
    print(json.dumps(catch(pred, rows), indent=1))

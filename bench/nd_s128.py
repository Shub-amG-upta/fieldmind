"""M9-S128 (pre-registered, note 1): the agent at the default under stress. The registered reading from two nd_decisions
summaries: H_a vs H_b (stress) against M9-S93's default pair D_a vs D_b (published top cause differing ticks).

    python -m bench.nd_s128 read <decisions_H.json> <decisions_D_m9s93.json>
"""
from __future__ import annotations

import json
import sys

ALPHA = 0.05   # DESIGN (M9-S128): one-sided Fisher exact level


def reading(h: dict, ref: dict) -> dict:
    from scipy.stats import fisher_exact
    a, n_a = h["rules"]["published"]["top1_differ"], h["ticks_aligned"]
    b, n_b = ref["rules"]["published"]["top1_differ"], ref["ticks_aligned"]
    p = float(fisher_exact([[a, n_a - a], [b, n_b - b]], alternative="greater").pvalue)
    return {"stress_top1_differ": a, "stress_ticks": n_a, "m9s93_top1_differ": b, "m9s93_ticks": n_b, "p_one_sided": p,
            "reply_differ": h.get("reply_differ"), "actions_differ": h.get("published_only", {}).get("actions"),
            "state_differ": h.get("published_only", {}).get("state"),
            "reading": "stress raises the decision changes" if p < ALPHA else "no measurable rise"}


if __name__ == "__main__":
    load = lambda p: json.loads(open(p).read())["summary"]  # noqa: E731
    print(json.dumps(reading(load(sys.argv[2]), load(sys.argv[3])) if sys.argv[1] == "read" else {}, indent=1))

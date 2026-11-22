"""M9-S131 (pre-registered): CPU load at the default threads (SM8650). Odd calls by reply text (primary) and by record,
first 2 calls of each session aside; reading: "load raises the variation" if pooled load-arm text-odd > pooled quiet
(Fisher one-sided p < 0.05), else "no load effect".
    python -m bench.nd_s131 read Q=<Q_a.jsonl>,<Q_b.jsonl> L=<L_a.jsonl>,<L_b.jsonl>
"""
from __future__ import annotations

import collections
import json
import sys

SKIP, ALPHA = 2, 0.05


def odd(rows: list[dict], key) -> tuple[int, int]:
    kept = [r for r in rows[SKIP:] if r.get("status") == "ok"]
    by = collections.defaultdict(collections.Counter)
    for r in kept:
        by[r["id"]][key(r)] += 1
    mode = {k: c.most_common(1)[0][0] for k, c in by.items()}
    return sum(key(r) != mode[r["id"]] for r in kept), len(kept)


def text(r):
    return r.get("reply")


def record(r):
    return json.dumps(r.get("tokens"), sort_keys=True)


def read(arms: dict[str, list[list[dict]]]) -> dict:
    from scipy.stats import fisher_exact
    out = {}
    for a, files in arms.items():
        t = [odd(rs, text) for rs in files]
        r = [odd(rs, record) for rs in files]
        out[a] = {"text_odd": sum(x for x, _ in t), "calls": sum(n for _, n in t), "record_odd": sum(x for x, _ in r)}
    lo, ln, qo, qn = out["L"]["text_odd"], out["L"]["calls"], out["Q"]["text_odd"], out["Q"]["calls"]
    p = float(fisher_exact([[lo, ln - lo], [qo, qn - qo]], alternative="greater").pvalue)
    out["p_one_sided"] = p
    out["reading"] = "load raises the variation" if p < ALPHA else "no load effect"
    return out


if __name__ == "__main__":
    arms = {s.split("=")[0]: [[json.loads(x) for x in open(f)] for f in s.split("=")[1].split(",")] for s in sys.argv[2:]}
    print(json.dumps(read(arms), indent=1))

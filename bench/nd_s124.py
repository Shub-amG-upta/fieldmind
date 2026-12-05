"""M9-S124 (pre-registered): two llama.cpp NPU processes at once. Scoring and the registered readings.

    python -m bench.nd_s124 score D1=<d1.jsonl> D2=<a.jsonl>,<b.jsonl> F2=<a.jsonl>,<b.jsonl>

Per file (one client = one server session): calls after the first 2, odd calls (token record differs from the prompt's
most common record, bench.nd_stress._key), and odd calls that are NOT a prompt's first occurrence in the session (the known
deterministic first-call quirk, reports/nd/m9_firstcall_posthoc.md, is not run-to-run variation). Readings: (a) D2 vs D1,
Fisher exact one-sided on odd calls (p < 0.05 -> "two processes raise the variation"); (b) F2 "the fix holds with two
processes" (0 odd outside first occurrences in both files) / "the fix breaks with two processes".
"""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_stress  # noqa: E402

ALPHA = 0.05   # DESIGN (M9-S124): one-sided Fisher exact level for reading (a)


def file_score(rows: list[dict]) -> dict:
    rows = sorted((r for r in rows if "id" in r), key=lambda r: r.get("call", 0))
    kept = rows[nd_stress.SKIP:]
    seq = collections.defaultdict(list)
    first_seen = {}
    failed = garbage = 0
    for i, r in enumerate(kept):
        garbage += nd_stress.garbage(r)
        k = nd_stress._key(r)
        if k is None:
            failed += 1
            continue
        first_seen.setdefault(r["id"], i)
        seq[r["id"]].append((i, k))
    odd, odd_first = 0, 0
    for pid, calls in seq.items():
        mode = collections.Counter(k for _, k in calls).most_common(1)[0][0]
        for i, k in calls:
            if k != mode:
                odd += 1
                odd_first += int(i == first_seen[pid])
    return {"calls": len(kept), "ok": sum(len(v) for v in seq.values()), "odd": odd, "odd_first_occurrence": odd_first,
            "odd_not_first": odd - odd_first, "failed": failed, "garbage": garbage,
            "prompts_varying": sum(len({k for _, k in v}) > 1 for v in seq.values())}


def reading(arms: dict[str, list[dict]]) -> dict:
    from scipy.stats import fisher_exact
    out = {}
    d1, d2 = arms.get("D1"), arms.get("D2")
    if d1 and d2:
        a, n_a = sum(f["odd"] for f in d2), sum(f["ok"] for f in d2)
        b, n_b = sum(f["odd"] for f in d1), sum(f["ok"] for f in d1)
        p = float(fisher_exact([[a, n_a - a], [b, n_b - b]], alternative="greater").pvalue)
        out["a_two_vs_one"] = {"D2_odd": a, "D2_ok": n_a, "D1_odd": b, "D1_ok": n_b, "p_one_sided": p,
                               "reading": "two processes raise the variation" if p < ALPHA else "no difference"}
    f2 = arms.get("F2")
    if f2:
        bad = sum(f["odd_not_first"] for f in f2)
        out["b_fix"] = {"odd_not_first": bad, "odd_first_occurrence": sum(f["odd_first_occurrence"] for f in f2),
                        "reading": "the fix holds with two processes" if bad == 0 else "the fix breaks with two processes"}
    return out


def main(argv=None) -> int:
    a = sys.argv[1:] if argv is None else argv
    if not a or a[0] != "score":
        print(__doc__)
        return 2
    arms = {}
    for spec in a[1:]:
        arm, files = spec.split("=", 1)
        arms[arm] = [file_score([json.loads(x) for x in open(f) if x.strip()]) for f in files.split(",") if os.path.exists(f)]
    print(json.dumps({"files": arms} | reading(arms), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

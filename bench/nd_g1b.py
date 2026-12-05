"""M9-G1b scorer: do Genie calls that run at the same moment change their answers more often than the same pairs run one after the other?

    python -m bench.nd_g1b read results/nd/m9_g1b_sm8750/pairs.jsonl

Reference reply per prompt = its modal reply over the sequential calls (both slots). A call is "changed" if its reply differs from that
reference. Reading: changed / answered calls, concurrent against sequential, two-sided Fisher exact test at ALPHA. Registered in
reports/nd/m9_cause_prereg.md, "Amendment M9-G1b", before any call.
"""
from __future__ import annotations

import collections
import json
import sys

HOLD_C = 80.0
ALPHA = 0.01
MIN_OK = 0.95            # each mode answers >= 95 % of its calls
MIN_CON_OVERLAP = 0.90   # >= 90 % of concurrent pairs: the two calls overlap in wall time
MAX_SEQ_OVERLAP = 0.05   # <= 5 % of sequential pairs overlap
MIN_HELD = 0.95          # >= 95 % of calls start at cpu_max_c <= HOLD_C
MIN_REF = 10             # every prompt has >= 10 answered sequential calls (its reference)


def _ov(a: dict, b: dict) -> bool:
    return all(x.get(k) is not None for x in (a, b) for k in ("t_start_s", "t_end_s")) and \
        a["t_start_s"] < b["t_end_s"] and b["t_start_s"] < a["t_end_s"]


def read(rows: list[dict]) -> dict:
    ok = [r for r in rows if r.get("status") == "ok" and (r.get("reply") or "").strip()]   # M9-S213r: an empty reply is not answered
    seq_replies = collections.defaultdict(list)
    for r in ok:
        if r["mode"] == "seq":
            seq_replies[r["id"]].append(r["reply"])
    ref = {i: collections.Counter(v).most_common(1)[0][0] for i, v in seq_replies.items()}
    by_mode = {m: [r for r in rows if r.get("mode") == m] for m in ("con", "seq")}
    ans = {m: [r for r in v if r in ok] for m, v in by_mode.items()}
    changed = {m: sum(r["reply"] != ref.get(r["id"]) for r in v) for m, v in ans.items()}
    steps = collections.defaultdict(dict)
    for r in rows:
        steps[(r["mode"], r["step"])][r["slot"]] = r
    ov = {m: [_ov(p["A"], p["B"]) for (mm, _), p in steps.items() if mm == m and "A" in p and "B" in p] for m in ("con", "seq")}
    temps = [r.get("start_cpu_c") for r in rows]
    validity = {
        "answered": all(len(ans[m]) >= MIN_OK * max(1, len(by_mode[m])) and by_mode[m] for m in ("con", "seq")),
        "concurrent_overlap": bool(ov["con"]) and sum(ov["con"]) / len(ov["con"]) >= MIN_CON_OVERLAP,
        "sequential_apart": bool(ov["seq"]) and sum(ov["seq"]) / len(ov["seq"]) <= MAX_SEQ_OVERLAP,
        "held": sum(t is not None and t <= HOLD_C for t in temps) / max(1, len(temps)) >= MIN_HELD,
        "references": bool(rows) and all(len(seq_replies.get(i, [])) >= MIN_REF for i in {r["id"] for r in rows}),   # M9-S213r: a prompt with none fails too
    }
    out = {"validity": validity,
           "concurrent": {"answered": len(ans["con"]), "changed": changed["con"]},
           "sequential": {"answered": len(ans["seq"]), "changed": changed["seq"]},
           "overlap_share": {m: round(sum(v) / len(v), 3) if v else None for m, v in ov.items()}}
    if not all(validity.values()):
        out["reading"] = "no reading: invalid (" + ", ".join(k for k, v in validity.items() if not v) + ")"
        return out
    from scipy.stats import fisher_exact
    n1, o1, n2, o2 = len(ans["con"]), changed["con"], len(ans["seq"]), changed["seq"]
    p = float(fisher_exact([[o1, n1 - o1], [o2, n2 - o2]], alternative="two-sided")[1])
    out["p_two_sided"] = p
    out["reading"] = ("concurrent Genie calls change their answers more often" if p < ALPHA and o1 / n1 > o2 / n2 else
                      "concurrent Genie calls change their answers less often" if p < ALPHA and o1 / n1 < o2 / n2 else
                      "no concurrency effect shown")
    return out


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read([json.loads(x) for x in open(sys.argv[2]) if x.strip()]), indent=1))
    else:
        print(__doc__)

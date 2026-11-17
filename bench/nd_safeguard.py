"""#57 / M9-53: the combined safeguard (TA E8) on the agent's held-out boiler diagnoses.

    python -m bench.nd_safeguard score <requests.json> <dir> [--passes a,b]

Physical arms on the board (one session each, 200 prompts x 3): O (original, default threads), K (kernel fix: the safe
thread count), L (the per-layer-sync build, default threads), S1 (always one thread). The policies that react to a check
are **replayed** from those recorded calls, paired by (prompt, repeat) within the same pass:
  X  = O, but a call whose check fires is re-asked once on K (the K call of the same prompt and repeat)
  CF = O, re-asked on K when any check fires (output and citation checks)
  A  = L, re-asked on K when any check fires; if the re-asked call also fails a check, abstain
Checks: c1 the call failed (server error, incl. "@" garbage the grammar rejects); c2 the reply does not parse to a decision;
c3 the decision cites a case line or fact line that the prompt did not show (L6-style). X uses c1 + c2; CF and A use all.
Measures per policy and pass: accuracy over answered calls, changed decisions across repeats, failed calls, silent wrong
answers (wrong and passing every check), abstentions, median and p95 time per answer (a re-ask adds its K call's time).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_diag  # noqa: E402

WARMUP = nd_diag.WARMUP
ACC_TOL = 0.01      # DESIGN (range 0.005-0.02): accuracy difference treated as equal; about 6 answers in 600


def checks(row: dict | None, req: dict) -> dict:
    """c1 failed, c2 unparsable, c3 cites a line not shown. A missing row counts as failed."""
    if row is None or row.get("status") != "ok":
        return {"c1": True, "c2": False, "c3": False, "decision": None}
    d = nd_diag.decision(row.get("reply"), req["case_ids"])
    c3 = False
    try:
        rank = json.loads(row["reply"]).get("r") or []
        n_facts = len(nd_diag.sections(req["prompt"])["facts"])
        for entry in rank:
            line, facts = entry[0], (entry[1] if len(entry) > 1 else [])
            if not (isinstance(line, int) and 1 <= line <= len(req["case_ids"])):
                c3 = True
            if any(not (isinstance(f, int) and 1 <= f <= n_facts) for f in facts):
                c3 = True
    except (TypeError, ValueError, AttributeError, IndexError):
        pass
    return {"c1": False, "c2": d is None, "c3": c3, "decision": d}


def _index(rows: list[dict]) -> dict:
    return {(r["id"], r["rep"]): r for r in rows[WARMUP:]}


def replay(policy: str, base: dict, fallback: dict | None, req: dict, key) -> dict:
    """One answer under a policy: decision, abstained, failed, time (ms), passed_checks."""
    r = base.get(key)
    c = checks(r, req)
    t = (r or {}).get("latency_ms") or 0.0
    use = ("c1", "c2") if policy == "X" else ("c1", "c2", "c3")
    fired = policy in ("X", "CF", "A") and any(c[k] for k in use)
    if not fired:
        return {"decision": c["decision"], "abstain": False, "failed": c["c1"], "time": t,
                "passed": not any(c[k] for k in ("c1", "c2", "c3"))}
    f = (fallback or {}).get(key)
    cf = checks(f, req)
    t += (f or {}).get("latency_ms") or 0.0
    if any(cf[k] for k in use):
        if policy == "A":
            return {"decision": None, "abstain": True, "failed": False, "time": t, "passed": True}
        return {"decision": cf["decision"], "abstain": False, "failed": cf["c1"], "time": t, "passed": False}
    return {"decision": cf["decision"], "abstain": False, "failed": False, "time": t, "passed": True}


def score_policy(policy: str, doc: dict, base_rows: list[dict], fb_rows: list[dict] | None, gmap: dict, held: dict) -> dict:
    req = {r["id"]: r for r in doc["requests"]}
    base, fb = _index(base_rows), (_index(fb_rows) if fb_rows else None)
    dec = collections.defaultdict(list)
    right = wrong_silent = abstain = failed = 0
    answered = 0
    times = []
    for key in sorted(base, key=lambda k: (k[1], k[0])):
        q = req[key[0]]
        a = replay(policy, base, fb, q, key)
        times.append(a["time"])
        if a["abstain"]:
            abstain += 1
            dec[key[0]].append("abstain")
            continue
        if a["failed"]:                 # as nd_diag: a failed call has no decision and is not counted as "changed"
            failed += 1
            continue
        dec[key[0]].append(a["decision"])
        answered += 1
        tg = nd_diag.target_group(q["target"], gmap, held)
        ok = a["decision"] not in (None, "none") and tg is not None and gmap.get(a["decision"], a["decision"]) == tg
        right += ok
        wrong_silent += (not ok) and a["passed"]
    times.sort()
    return {"answers": len(times), "answered": answered, "accuracy": round(right / answered, 4) if answered else None,
            "changed": sum(len(set(v)) > 1 for v in dec.values()), "failed": failed, "abstained": abstain,
            "silent_wrong": wrong_silent, "median_s": round(statistics.median(times) / 1000, 3) if times else None,
            "p95_s": round(times[int(0.95 * (len(times) - 1))] / 1000, 3) if times else None}


POLICIES = {"O": ("O", None), "K": ("K", None), "L": ("L", None), "S1": ("S1", None),
            "X": ("O", "K"), "CF": ("O", "K"), "A": ("L", "K")}


def reading(p: dict) -> str:
    """M9-53, fixed before any run (per pass). Silent-wrong answers are reported, not used here: with the agent's
    ~0.64 accuracy they are dominated by ordinary model errors, not by the variation."""
    need = ("O", "K", "L", "X", "A", "S1")
    if any(k not in p or p[k]["median_s"] is None or p[k]["accuracy"] is None for k in need):
        return "incomplete"
    parts = ("O", "K", "L", "X")
    best = max(p[k]["accuracy"] for k in parts)
    if (p["A"]["changed"] == 0 and p["A"]["failed"] == 0 and p["A"]["accuracy"] >= best - ACC_TOL
            and p["A"]["median_s"] < p["S1"]["median_s"]):
        return "all-in beats each part at less time than always-safe"
    if (p["K"]["changed"] == 0 and p["K"]["failed"] == 0 and p["K"]["accuracy"] >= p["A"]["accuracy"] - ACC_TOL
            and p["K"]["median_s"] <= p["A"]["median_s"]):
        return "the kernel fix alone is enough"
    return "other"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    s = sub.add_parser("score")
    s.add_argument("requests")
    s.add_argument("dir")
    s.add_argument("--passes", default="a,b")
    a = ap.parse_args(argv)
    from bench.case_groups import load_group_map
    gmap, held = load_group_map()
    doc = json.load(open(a.requests))
    out = {}
    for ps in a.passes.split(","):
        load = lambda arm: [json.loads(ln) for ln in open(os.path.join(a.dir, f"{arm}_{ps}.jsonl"))]  # noqa: E731
        res = {}
        for pol, (b, f) in POLICIES.items():
            try:
                res[pol] = score_policy(pol, doc, load(b), load(f) if f else None, gmap, held)
            except FileNotFoundError:
                pass
        out[ps] = {"policies": res, "reading": reading(res)}
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

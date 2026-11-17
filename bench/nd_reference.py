"""M9-50 (E2, "are the differences wrong?"): how far does the varying NPU output (6 threads) move from the repeatable NPU
output (3 threads), measured against the gap between two correct backends (NPU at 3 threads against the CPU lane)?

    python -m bench.nd_reference analyse C.jsonl N3.jsonl N6.jsonl

Per prompt, the reference is the most common full token record of an arm (first 2 calls of each arm set aside). Two token
sequences are compared position by position while their token ids agree: |logprob difference| of the chosen token at each
agreeing position, and the index of the first differing token (None if one is a prefix of the other). Null logprobs (NaN
"@" garbage) are skipped and counted. Text only; plant data is synthetic.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench.nd_tune import record_hash  # noqa: E402

WARMUP = 2


def compare(a: list[dict], b: list[dict]) -> dict:
    """|logprob difference| at each position where the token ids agree, until the first differing token."""
    deltas, nulls, first = [], 0, None
    for k in range(min(len(a), len(b))):
        if a[k]["id"] != b[k]["id"]:
            first = k
            break
        la, lb = a[k].get("logprob"), b[k].get("logprob")
        if la is None or lb is None:
            nulls += 1
            continue
        deltas.append(abs(la - lb))
    return {"deltas": deltas, "nulls": nulls, "first_diff": first, "same": a == b}   # same = the full record, logprobs included


def references(rows: list[dict]) -> dict:
    """Per prompt id: the most common full token record among the ok calls after the warm-up."""
    by = collections.defaultdict(list)
    for r in rows[WARMUP:]:
        if r.get("status") == "ok" and r.get("tokens"):
            by[r["id"]].append(r)
    out = {}
    for pid, calls in by.items():
        hs = [record_hash(c["tokens"]) for c in calls]
        top = collections.Counter(hs).most_common(1)[0][0]
        out[pid] = next(c for c, h in zip(calls, hs) if h == top)
    return out


def _stats(xs: list[float]) -> dict:
    xs = sorted(xs)
    return {"n": len(xs), "median": statistics.median(xs) if xs else None,
            "p90": xs[int(0.9 * len(xs))] if xs else None, "share_zero": (sum(x == 0 for x in xs) / len(xs)) if xs else None}


def calls_vs(rows: list[dict], ref: dict) -> dict:
    """Every ok call after the warm-up against the reference record of its prompt."""
    deltas, nulls, differ, firsts, reply_differ, n = [], 0, 0, [], 0, 0
    for r in rows[WARMUP:]:
        if r.get("status") != "ok" or not r.get("tokens") or r["id"] not in ref:
            continue
        c = compare(r["tokens"], ref[r["id"]]["tokens"])
        n += 1
        deltas += c["deltas"]
        nulls += c["nulls"]
        if not c["same"]:
            differ += 1
            if c["first_diff"] is not None:
                firsts.append(c["first_diff"])
        reply_differ += r.get("reply") != ref[r["id"]].get("reply")
    return {"calls": n, "calls_differing_tokens": differ, "calls_differing_reply": reply_differ,
            "abs_logprob_delta": _stats(deltas), "null_positions_skipped": nulls,
            "first_diff_median": statistics.median(firsts) if firsts else None}


def refs_vs(ref_a: dict, ref_b: dict) -> dict:
    """One reference record per prompt against another."""
    deltas, nulls, differ, reply_differ, firsts = [], 0, 0, 0, []
    common = sorted(set(ref_a) & set(ref_b), key=str)
    for pid in common:
        c = compare(ref_a[pid]["tokens"], ref_b[pid]["tokens"])
        deltas += c["deltas"]
        nulls += c["nulls"]
        differ += not c["same"]
        reply_differ += ref_a[pid].get("reply") != ref_b[pid].get("reply")
        if c["first_diff"] is not None:
            firsts.append(c["first_diff"])
    return {"prompts": len(common), "prompts_differing_tokens": differ, "prompts_differing_reply": reply_differ,
            "abs_logprob_delta": _stats(deltas), "null_positions_skipped": nulls,
            "first_diff_median": statistics.median(firsts) if firsts else None}


def reading(n6_vs_n3: dict, n3_vs_c: dict) -> str:
    """M9-50: the 6-thread drift (median |delta| against the 3-thread reference) against the backend gap (3-thread
    reference against the CPU reference)."""
    a, b = n6_vs_n3["abs_logprob_delta"]["median"], n3_vs_c["abs_logprob_delta"]["median"]
    if a is None or b is None:
        return "incomplete"
    return ("within the backend gap" if a <= b else "larger than the backend gap")


def analyse(c_rows: list[dict], n3_rows: list[dict], n6_rows: list[dict]) -> dict:
    rc, r3 = references(c_rows), references(n3_rows)
    res = {"cpu_vs_cpu_reference": calls_vs(c_rows, rc), "n3_vs_n3_reference": calls_vs(n3_rows, r3),
           "n6_vs_n3_reference": calls_vs(n6_rows, r3), "n3_reference_vs_cpu_reference": refs_vs(r3, rc)}
    res["reading"] = reading(res["n6_vs_n3_reference"], res["n3_reference_vs_cpu_reference"])
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    a_ = sub.add_parser("analyse")
    a_.add_argument("cpu")
    a_.add_argument("n3")
    a_.add_argument("n6")
    a = ap.parse_args(argv)
    load = lambda p: [json.loads(ln) for ln in open(p) if ln.strip()]  # noqa: E731
    print(json.dumps(analyse(load(a.cpu), load(a.n3), load(a.n6)), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

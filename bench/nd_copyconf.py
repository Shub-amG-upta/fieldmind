"""#56 (TA E6): does the model copy line 1 more when the agent's own belief is more confident? Post hoc on the echo replay
rows (`sched-study:results/echo/R_*.jsonl`, 450 requests x 4 orderings per arm, Gagan's Mac, Metal; not NPU results).

    python -m bench.nd_copyconf <echo_requests.json> <R_arm.jsonl>...

Rule, fixed in this file before any number was computed (commit before the run):
- confidence = the first value on the prompt's "WORLD MODEL: belief (from code):" line (the code's top hypothesis, as the
  model saw it).
- bins: low < 0.6, mid 0.6-0.9, high >= 0.9. DESIGN: chosen after looking at the confidence values only (most sit at the
  0.98 cap: boiler median 0.98, minimum 0.32), never at any outcome. Range of choices considered: 2-4 bins.
- per arm, per ordering group (original; shuffled = shuffle_a + shuffle_b; line1_last), per bin: calls with a parsable
  rank-1 line, share whose rank-1 is line 1 (Wilson 95 %), and on scored calls (a fault target and evidence tick at or
  after onset) the share whose rank-1 case is exactly the target and the share where line 1 is exactly the target.
  Exact match only: the look-alike groups for the other two plants live on `sched-study`, not here.
- also per bin: share of requests whose line-1 case is the belief's top case (does line 1 already say what the belief
  says?).
- reading (per arm, original order): "copies more when confident" if high-bin line-1 share exceeds low-bin share and
  their Wilson intervals do not overlap; "no confidence effect" if the intervals overlap; "copies less when confident"
  otherwise. A bin with fewer than 20 calls gives "too few low-confidence calls".
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench.nd_stats import wilson  # noqa: E402

BINS = (("low", 0.0, 0.6), ("mid", 0.6, 0.9), ("high", 0.9, math.inf))
GROUP = {"original": "original", "shuffle_a": "shuffled", "shuffle_b": "shuffled", "line1_last": "line1_last"}
MIN_N = 20
BELIEF = re.compile(r"WORLD MODEL: belief \(from code\): ([^\n]*)")


def belief(prompt: str) -> tuple[str | None, float | None]:
    m = BELIEF.search(prompt)
    f = re.findall(r"([A-Za-z0-9_.-]+) ([0-9]*\.?[0-9]+)", m.group(1)) if m else []
    return (f[0][0], float(f[0][1])) if f else (None, None)


def bin_of(c: float | None) -> str | None:
    if c is None:
        return None
    return next(name for name, lo, hi in BINS if lo <= c < hi)


def rank1(reply: str | None) -> int | None:
    try:
        r = json.loads(reply or "").get("r") or []
        return int(r[0][0]) if r and isinstance(r[0], list) and r[0] else None
    except (ValueError, AttributeError, TypeError, IndexError):
        return None


def _cases(row: dict) -> dict[int, str]:
    c = row["cases"]
    if isinstance(c, str):
        c = json.loads(c.replace("'", '"'))
    return {int(k): v for k, v in c.items()}


def score(doc: dict, rows: list[dict]) -> dict:
    req = {str(r["id"]): r for r in doc["requests"]}
    acc = collections.defaultdict(lambda: collections.Counter())
    for row in rows:
        if row.get("status") != "ok":
            continue
        line = rank1(row.get("reply"))
        if line is None:
            continue
        q = req[str(row["id"])]
        top, conf = belief(q["prompt"])
        b = bin_of(conf)
        if b is None:
            continue
        cases = _cases(row)
        c = acc[(row["label"], GROUP[row["ordering"]], b)]
        c["n"] += 1
        c["line1"] += line == 1
        c["line1_is_belief_top"] += cases.get(1) == top
        tgt = q.get("target")
        if tgt not in (None, "NONE") and float(q["evidence_tick"]) * float(q["tick_s"]) >= float(q["onset_s"]):
            c["scored"] += 1
            c["right"] += cases.get(line) == tgt
            c["line1_right"] += cases.get(1) == tgt
    out: dict = {}
    for (label, grp, b), c in sorted(acc.items()):
        lo, hi = wilson(c["line1"], c["n"])
        s = c["scored"]
        out.setdefault(label, {}).setdefault(grp, {})[b] = {
            "n": c["n"], "line1": round(c["line1"] / c["n"], 3), "line1_lo": round(lo, 3), "line1_hi": round(hi, 3),
            "line1_is_belief_top": round(c["line1_is_belief_top"] / c["n"], 3), "scored": s,
            "right": round(c["right"] / s, 3) if s else None, "line1_right": round(c["line1_right"] / s, 3) if s else None}
    for label, g in out.items():
        g["reading"] = reading(g.get("original", {}))
    return out


def reading(orig: dict) -> str:
    lo, hi = orig.get("low"), orig.get("high")
    if not lo or not hi or lo["n"] < MIN_N or hi["n"] < MIN_N:
        return "too few low-confidence calls"
    if lo["line1_hi"] < hi["line1_lo"]:
        return "copies more when confident"
    if hi["line1_hi"] < lo["line1_lo"]:
        return "copies less when confident"
    return "no confidence effect"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("requests")
    ap.add_argument("rows", nargs="+")
    a = ap.parse_args(argv)
    rows = [json.loads(ln) for p in a.rows for ln in open(p) if ln.strip()]
    print(json.dumps(score(json.load(open(a.requests)), rows), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

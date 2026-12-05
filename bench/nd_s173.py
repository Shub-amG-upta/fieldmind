"""M9-S173 (pre-registered, reports/nd/m9_cause_prereg.md; both chips): is the synchronous HMX loop (ND_NOPIPE=1), alone or with the
output wait (ND_LINE=out), race-free over 300 warm calls? Package pin-nopipe at the default threads.
    python -m bench.nd_s173 read <out dir> [threads]
Arms (palindromic): D_a (nothing, 100 calls) NP_a NPO_a (300 calls each) C_a (ND_HMX_NHVX=1, 100 calls) | C_b NPO_b NP_b (300) D_b (100).
NP = ND_NOPIPE=1; NPO = ND_NOPIPE=1 + ND_LINE=out. A call is ODD if its full token record differs from the fix's record for that prompt
(C_a and C_b, which must agree); the session's first 2 calls and failed calls are set aside.
Per NP / NPO arm: "clean" if <= LEAK_MAX odd calls of its counted calls (298), else "leaks".
Readings (NP, NPO each clean / leaks / partly = clean in one pass only):
  NP clean both passes -> "the synchronous loop alone is race-free over 300 warm calls";
  NP not clean, NPO clean both -> "the synchronous loop plus the output wait removes the residual";
  neither clean in either pass -> "a residual remains with the overlap off and the wait on: not the overlap hand-off alone";
  otherwise "partly" (NP and NPO classes given). No reading unless D varies (>= 10 / 20 in each D pass) and C fixes it (<= 1 in each).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from bench.nd_s135 import arm_stats, threads_ok, D_MIN_VARYING, FIX_MAX_VARYING

ARMS = ("D_a", "NP_a", "NPO_a", "C_a", "C_b", "NPO_b", "NP_b", "D_b")
ENV = {"D": "", "C": "ND_HMX_NHVX=1", "NP": "ND_NOPIPE=1", "NPO": "ND_NOPIPE=1 ND_LINE=out"}
REPS = {"D": 5, "C": 5, "NP": 15, "NPO": 15}
LEAK_MAX = 2     # a choice, not derived: 0.7 % of 298 calls; the fix itself had 0 odd calls in 596 (M9-S55, other design) and M9-S171's first NP pass 2 in 98
SKIP = 2
_PIPE = re.compile(r"nd pipe: ND_NOPIPE=\S+ \(pipeline (forced off|as solved)\)")
_LINE = re.compile(r"nd line: ND_LINE=\S+ bits=(\d+)")


def cls_of(arm: str) -> str:
    return arm.rsplit("_", 1)[0]


def record(r: dict) -> str | None:
    return json.dumps(r["tokens"], sort_keys=True) if r.get("status") == "ok" and r.get("tokens") else None


def reference(c_rows: list[list[dict]]) -> dict:
    ref: dict = {}
    for rows in c_rows:
        for r in rows[SKIP:]:
            k = record(r)
            if k is not None:
                ref.setdefault(r["id"], set()).add(k)
    bad = [i for i, v in ref.items() if len(v) > 1]
    if bad:
        raise ValueError(f"the fix reference varies on {len(bad)} prompts")
    return {i: next(iter(v)) for i, v in ref.items()}


def odd_calls(rows: list[dict], ref: dict) -> dict:
    """Counted calls (first SKIP and failed calls set aside), odd ones, and the index (in counted order) of each odd call."""
    n, odd = 0, []
    for i, r in enumerate(rows):
        k = record(r)
        if i < SKIP or k is None or r["id"] not in ref:
            continue
        if k != ref[r["id"]]:
            odd.append(n)
        n += 1
    return {"calls": n, "odd": len(odd), "at": odd}


def flags_ok(log: str, arm: str) -> bool:
    c = cls_of(arm)
    p, l = _PIPE.findall(log), _LINE.findall(log)
    if not p or not l:
        return False
    want_pipe = "forced off" if c in ("NP", "NPO") else "as solved"
    want_line = 256 if c == "NPO" else 0
    return all(x == want_pipe for x in p) and all(int(b) == want_line for b in l)


def _cls(a: dict, b: dict) -> str:
    ca, cb = a["odd"] <= LEAK_MAX, b["odd"] <= LEAK_MAX
    return "clean" if ca and cb else "leaks" if not ca and not cb else "partly"


def read(odd: dict, stats: dict, flags: dict | None = None, threads: dict | None = None) -> dict:
    flags, threads = flags or {}, threads or {}
    out: dict = {"odd": odd, "void_arms": [a for a in ARMS if a in flags and not flags[a]]}
    d_ok = all(stats[a]["varying"] >= D_MIN_VARYING for a in ("D_a", "D_b"))
    c_ok = all(stats[a]["varying"] <= FIX_MAX_VARYING for a in ("C_a", "C_b"))
    bad_threads = [a for a in ARMS if a in threads and not threads[a]]
    dc_void = any(a in out["void_arms"] for a in ("D_a", "D_b", "C_a", "C_b"))
    out["validity"] = {"D_varies": d_ok, "C_fixes": c_ok, "threads_ok": not bad_threads, "D_C_flags_ok": not dc_void}
    if not (d_ok and c_ok) or bad_threads or dc_void:
        out["reading"] = "no reading"
        return out
    cls = {x: ("void" if f"{x}_a" in out["void_arms"] or f"{x}_b" in out["void_arms"] else _cls(odd[f"{x}_a"], odd[f"{x}_b"]))
           for x in ("NP", "NPO")}
    out["class"] = cls
    if "void" in cls.values():
        out["reading"] = "void: " + ", ".join(x for x, v in cls.items() if v == "void")
    elif cls["NP"] == "clean":
        out["reading"] = "the synchronous loop alone is race-free over 300 warm calls"
    elif cls["NPO"] == "clean":
        out["reading"] = "the synchronous loop plus the output wait removes the residual"
    elif cls["NP"] == "leaks" and cls["NPO"] == "leaks":
        out["reading"] = "a residual remains with the overlap off and the wait on: not the overlap hand-off alone"
    else:
        out["reading"] = f"partly: NP {cls['NP']}, NPO {cls['NPO']}"
    return out


def read_dir(d: Path, want_threads: int) -> dict:
    rows = {a: [json.loads(x) for x in open(d / f"{a}.jsonl") if x.strip()] for a in ARMS}
    ref = reference([rows["C_a"], rows["C_b"]])
    odd = {a: odd_calls(rows[a], ref) for a in ARMS}
    stats = {a: arm_stats(rows[a]) for a in ARMS}
    lane = {a: (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else "" for a in ARMS}
    r = read(odd, stats, {a: flags_ok(lane[a], a) for a in ARMS}, {a: threads_ok(lane[a], want_threads) for a in ARMS})
    r["median_s"] = {a: stats[a].get("median_s") for a in ARMS}    # secondary: the cost of NP / NPO vs D and C
    return r


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 4), indent=1))
    else:
        print(__doc__)

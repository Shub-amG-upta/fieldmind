"""M9-S174 (pre-registered, reports/nd/m9_cause_prereg.md; both chips): does the DMA completion barrier the backend never issues (dmsyncht after
a DMA descriptor reports done) remove the race? Package pin-dmsync at the default threads.
    python -m bench.nd_s174 read <out dir> [threads]
Arms (palindromic): D_a S_a C_a | C_b S_b D_b. D nothing; S ND_DMSYNC=1; C ND_HMX_NHVX=1 (the fix). 20 agent prompts x 5 each.
Class of S: "fixes it" if <= 1 prompt varies in both passes; "does not fix it" if the bit-identical share < 0.95 in both; else "partly" (M9-S152's rule).
No reading unless D varies (>= 10 / 20 in each D pass) and C fixes it (<= 1 in each).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from bench.nd_s135 import arm_stats, threads_ok, D_MIN_VARYING, FIX_MAX_VARYING, SHARE_FAIL

ARMS = ("D_a", "S_a", "C_a", "C_b", "S_b", "D_b")
MIN_OK = 90   # an arm with fewer than 90 of its 98 counted calls answering is VOID (a crashed server has 0 varying prompts, which must not read as "fixes it")
ENV = {"D": "", "S": "ND_DMSYNC=1", "C": "ND_HMX_NHVX=1"}
_DM = re.compile(r"nd dmsync: ND_DMSYNC=\S+ bits=(\d+)")


def cls_of(arm: str) -> str:
    return arm.rsplit("_", 1)[0]


def flags_ok(log: str, arm: str) -> bool:
    m = _DM.findall(log)
    return bool(m) and all(int(b) == (8192 if cls_of(arm) == "S" else 0) for b in m)


def _cls(pa: dict, pb: dict) -> str:
    if pa["varying"] <= FIX_MAX_VARYING and pb["varying"] <= FIX_MAX_VARYING:
        return "fixes it"
    if pa["share"] < SHARE_FAIL and pb["share"] < SHARE_FAIL:
        return "does not fix it"
    return "partly"


def read(stats: dict, flags: dict | None = None, threads: dict | None = None) -> dict:
    flags, threads = flags or {}, threads or {}
    out: dict = {"arms": stats, "void_arms": [a for a in ARMS if (a in flags and not flags[a]) or stats[a]["calls"] < MIN_OK]}
    d_ok = all(stats[a]["varying"] >= D_MIN_VARYING for a in ("D_a", "D_b"))
    c_ok = all(stats[a]["varying"] <= FIX_MAX_VARYING for a in ("C_a", "C_b"))
    bad_threads = [a for a in ARMS if a in threads and not threads[a]]
    dc_void = any(a in out["void_arms"] for a in ("D_a", "D_b", "C_a", "C_b"))
    out["validity"] = {"D_varies": d_ok, "C_fixes": c_ok, "threads_ok": not bad_threads, "D_C_flags_ok": not dc_void}
    if not (d_ok and c_ok) or bad_threads or dc_void:
        out["reading"] = "no reading"
        return out
    if "S_a" in out["void_arms"] or "S_b" in out["void_arms"]:
        out["reading"] = "void: S"
        return out
    c = _cls(stats["S_a"], stats["S_b"])
    out["class"] = {"S": c}
    out["reading"] = {"fixes it": "the DMA completion barrier the backend omits removes it: line-level cause "
                                   "(dma-queue.h dma_ring_pop polls desc->done with no dmsyncht)",
                      "does not fix it": "the missing DMA completion barrier is not the cause",
                      "partly": "the DMA completion barrier removes part of it"}[c]
    return out


def read_dir(d: Path, want_threads: int) -> dict:
    stats, flags, thr = {}, {}, {}
    for a in ARMS:
        stats[a] = arm_stats([json.loads(x) for x in open(d / f"{a}.jsonl")])
        log = (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else ""
        flags[a], thr[a] = flags_ok(log, a), threads_ok(log, want_threads)
    r = read(stats, flags, thr)
    r["median_s"] = {a: stats[a].get("median_s") for a in ARMS}   # secondary: S's time cost vs D and C
    return r


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 4), indent=1))
    else:
        print(__doc__)

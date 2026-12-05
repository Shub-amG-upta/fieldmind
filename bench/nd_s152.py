"""M9-S152 / M9-S153 (pre-registered, reports/nd/m9_cause_prereg.md, task 11.41): is the race a work-queue worker re-running a
task it has already run? Package pin-wqonce at the default threads. Arms D (nothing set; the repeat counter is on), W
(ND_WQ_ONCE=1: a worker never visits a task twice), B (ND_WQ_CBAR=1: syncht before workers read DMA / HMX output), C (ND_HMX_NHVX=1,
the known fix), two passes each, palindromic; first 2 calls of a session set aside.
    python -m bench.nd_s152 read <out dir> [threads]
Per class X in {W, B}: "fixes it" if <= 1 prompt varies in both passes, "does not fix it" if the bit-identical share < 0.95 in
both passes, else "partly". Counter reading: the D arms' final "nd wqdup: run N" summed over both passes, > 0 or = 0.
No reading unless D varies (>= 10 / 20 prompts in each D pass) and C fixes it (<= 1 in each C pass).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from bench.nd_s135 import arm_stats, threads_ok, D_MIN_VARYING, FIX_MAX_VARYING, SHARE_FAIL

ARMS = ("D_a", "W_a", "B_a", "C_a", "C_b", "B_b", "W_b", "D_b")
BITS = {"D": 0, "W": 8, "B": 16, "C": 0}          # the "nd wq: ... bits=N" line each arm's server must print
NAME = {"W": "once", "B": "cbar"}
_DUP = re.compile(r"nd wqdup: run (\d+) any (\d+)")
_BITS = re.compile(r"nd wq: ND_WQ_ONCE=\S+ ND_WQ_CBAR=\S+ bits=(\d+)")


def counters(log_text: str) -> dict:
    """The last (cumulative) 'nd wqdup' line of a server's log; none printed = 0 / 0 (the host prints only on change)."""
    m = _DUP.findall(log_text)
    run, anyv = (int(m[-1][0]), int(m[-1][1])) if m else (0, 0)
    return {"run": run, "any": anyv, "lines": len(m)}


def bits_ok(log_text: str, arm: str) -> bool:
    m = _BITS.findall(log_text)
    return bool(m) and all(int(b) == BITS[arm[0]] for b in m)


def _cls(pa: dict, pb: dict) -> str:
    if pa["varying"] <= FIX_MAX_VARYING and pb["varying"] <= FIX_MAX_VARYING:
        return "fixes it"
    if pa["share"] < SHARE_FAIL and pb["share"] < SHARE_FAIL:
        return "does not fix it"
    return "partly"


def read(stats: dict[str, dict], cnt: dict[str, dict], bits: dict[str, bool] | None = None,
         threads: dict[str, bool] | None = None) -> dict:
    bits, threads = bits or {}, threads or {}
    out: dict = {"arms": stats, "counters": cnt, "void_arms": [a for a in ARMS if a in bits and not bits[a]]}
    d_ok = all(stats[a]["varying"] >= D_MIN_VARYING for a in ("D_a", "D_b"))
    c_ok = all(stats[a]["varying"] <= FIX_MAX_VARYING for a in ("C_a", "C_b"))
    bad_threads = [a for a in ARMS if a in threads and not threads[a]]
    d_void = any(a in out["void_arms"] for a in ("D_a", "D_b", "C_a", "C_b"))
    out["validity"] = {"D_varies": d_ok, "C_fixes": c_ok, "threads_ok": not bad_threads, "D_C_bits_ok": not d_void}
    if not (d_ok and c_ok) or bad_threads or d_void:
        out["reading"] = "no reading"
        return out
    d_run = cnt["D_a"]["run"] + cnt["D_b"]["run"]
    out["R2_counter"] = ("workers re-run tasks at the default" if d_run > 0 else "no re-run counted at the default")
    out["D_reruns"] = d_run
    cls = {}
    for x in ("W", "B"):
        cls[x] = "void" if f"{x}_a" in out["void_arms"] or f"{x}_b" in out["void_arms"] else _cls(stats[f"{x}_a"], stats[f"{x}_b"])
    out["class"] = {NAME[x]: v for x, v in cls.items()}
    w = cls["W"]
    if w == "void":
        out["reading"] = "W arm void"
    elif w == "fixes it" and d_run > 0:
        out["reading"] = "the race is a work-queue worker re-running a finished task (work-queue.c): line-level cause"
    elif w == "fixes it":
        out["reading"] = "W removes it but no re-run was counted: a timing effect; the cause is not shown"
    elif w == "does not fix it" and d_run > 0:
        out["reading"] = "re-runs happen but are not the cause (or not the only one)"
    elif w == "does not fix it":
        out["reading"] = "the work-queue re-run hypothesis is refuted"
    else:
        out["reading"] = "partly: W " + w
    out["R_cbar"] = {"fixes it": "a consumer-side barrier removes it", "does not fix it": "a consumer-side barrier does not remove it",
                     "partly": "a consumer-side barrier partly removes it", "void": "B arm void"}[cls["B"]]
    return out


def read_dir(d: Path, want_threads: int) -> dict:
    stats, cnt, bits, thr = {}, {}, {}, {}
    for a in ARMS:
        stats[a] = arm_stats([json.loads(x) for x in open(d / f"{a}.jsonl")])
        log = (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else ""
        cnt[a], bits[a], thr[a] = counters(log), bits_ok(log, a), threads_ok(log, want_threads)
    r = read(stats, cnt, bits, thr)
    try:                                   # secondary (reported, not part of the reading): records equal to C's, per arm
        from bench import nd_clean
        ref = nd_clean.reference([[json.loads(x) for x in open(d / f"{c}.jsonl")] for c in ("C_a", "C_b")])
        r["clean_vs_C"] = {a: nd_clean.signature([json.loads(x) for x in open(d / f"{a}.jsonl")], ref)["clean"] for a in ARMS}
    except Exception as e:                 # noqa: BLE001 - a C arm that varies has no single reference
        r["clean_vs_C"] = f"no reference: {e}"
    return r


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 4), indent=1))
    else:
        print(__doc__)

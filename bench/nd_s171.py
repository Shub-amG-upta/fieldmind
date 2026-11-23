"""M9-S171 (pre-registered, reports/nd/m9_cause_prereg.md; both chips): does the race need the pipelined overlap of HMX and HVX work,
or the HMX thread's HVX release? Package pin-nopipe at the default threads.
    python -m bench.nd_s171 read <out dir> [threads]
Arms (palindromic): D (nothing set), NP (ND_NOPIPE=1: synchronous HMX loop), KH (ND_HMX_KEEPHVX=1: the HMX queue thread keeps its HVX
context while idle), C (ND_HMX_NHVX=1, the known fix). Per class: M9-S152's rule ("fixes it" <= 1 prompt varying in both passes;
"does not fix it" share < 0.95 in both; else "partly"). No reading unless D varies (>= 10 / 20 in each D pass) and C fixes it.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from bench.nd_s135 import arm_stats, threads_ok, D_MIN_VARYING, FIX_MAX_VARYING, SHARE_FAIL

ARMS = ("D_a", "NP_a", "KH_a", "C_a", "C_b", "KH_b", "NP_b", "D_b")
ENV = {"D": "", "NP": "ND_NOPIPE=1", "KH": "ND_HMX_KEEPHVX=1", "C": "ND_HMX_NHVX=1"}
_PIPE = re.compile(r"nd pipe: ND_NOPIPE=\S+ \(pipeline (forced off|as solved)\)")
_S171 = re.compile(r"nd s171: ND_HMX_KEEPHVX=\S+ ND_LINE_US=\S+ wait_us=\d+ bits=(\d+)")


def cls_of(arm: str) -> str:
    return arm.rsplit("_", 1)[0]


def flags_ok(log_text: str, arm: str) -> bool:
    """The server's own lines must show exactly this arm's switches."""
    p, k = _PIPE.findall(log_text), _S171.findall(log_text)
    if not p or not k:
        return False
    c = cls_of(arm)
    want_pipe = "forced off" if c == "NP" else "as solved"
    want_bits = 4096 if c == "KH" else 0
    return all(x == want_pipe for x in p) and all(int(b) == want_bits for b in k)


def _cls(pa: dict, pb: dict) -> str:
    if pa["varying"] <= FIX_MAX_VARYING and pb["varying"] <= FIX_MAX_VARYING:
        return "fixes it"
    if pa["share"] < SHARE_FAIL and pb["share"] < SHARE_FAIL:
        return "does not fix it"
    return "partly"


def read(stats: dict, flags: dict | None = None, threads: dict | None = None) -> dict:
    flags, threads = flags or {}, threads or {}
    out: dict = {"arms": stats, "void_arms": [a for a in ARMS if a in flags and not flags[a]]}
    d_ok = all(stats[a]["varying"] >= D_MIN_VARYING for a in ("D_a", "D_b"))
    c_ok = all(stats[a]["varying"] <= FIX_MAX_VARYING for a in ("C_a", "C_b"))
    bad_threads = [a for a in ARMS if a in threads and not threads[a]]
    dc_void = any(a in out["void_arms"] for a in ("D_a", "D_b", "C_a", "C_b"))
    out["validity"] = {"D_varies": d_ok, "C_fixes": c_ok, "threads_ok": not bad_threads, "D_C_flags_ok": not dc_void}
    if not (d_ok and c_ok) or bad_threads or dc_void:
        out["reading"] = "no reading"
        return out
    cls = {x: ("void" if f"{x}_a" in out["void_arms"] or f"{x}_b" in out["void_arms"] else _cls(stats[f"{x}_a"], stats[f"{x}_b"]))
           for x in ("NP", "KH")}
    out["class"] = cls
    if "void" in cls.values():
        out["reading"] = "void: " + ", ".join(x for x, v in cls.items() if v == "void")
        return out
    np_, kh = cls["NP"], cls["KH"]
    if kh == "fixes it":
        out["reading"] = ("keeping the HMX thread's HVX context removes it: the HVX release while idle (hmx-queue.c, qurt_hvx_unlock) "
                          "is the line-level cause" + ("; the synchronous loop also removes it" if np_ == "fixes it" else ""))
    elif np_ == "fixes it":
        out["reading"] = ("the synchronous loop removes it: the race needs an HMX job overlapping multi-threaded HVX work on the "
                          "neighbouring chunks (matmul-ops.c pipelined loop)")
    elif np_ == "does not fix it" and kh == "does not fix it":
        out["reading"] = "neither the pipelined overlap nor the HVX release: both hypotheses refuted"
    else:
        out["reading"] = f"partly: NP {np_}, KH {kh}"
    return out


def read_dir(d: Path, want_threads: int) -> dict:
    stats, flags, thr = {}, {}, {}
    for a in ARMS:
        stats[a] = arm_stats([json.loads(x) for x in open(d / f"{a}.jsonl")])
        log = (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else ""
        flags[a], thr[a] = flags_ok(log, a), threads_ok(log, want_threads)
    r = read(stats, flags, thr)
    r["median_s"] = {a: stats[a].get("median_s") for a in ARMS}   # secondary: NP's and KH's time cost vs D and C
    return r


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 4), indent=1))
    else:
        print(__doc__)

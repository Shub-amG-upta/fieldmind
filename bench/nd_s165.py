"""M9-S165 (SM8650) / M9-S166 (SM8750) (pre-registered, reports/nd/m9_cause_prereg.md, task 11.46): at which hand-off of the
HMX matmul is the race? Package pin-line at the default threads. Each line arm adds ONE 100 us wait (or an HMX release + re-take)
at a single hand-off (ND_LINE); D nothing set; C ND_HMX_NHVX=1 (the known fix); two passes each, palindromic; first 2 calls of a
session set aside.
    python -m bench.nd_s165 read <out dir> [threads]
Per arm class X: "fixes it" if <= 1 prompt varies in both passes, "does not fix it" if the bit-identical share < 0.95 in both
passes, else "partly" (M9-S152's rule). Hand-offs: output = {OUT, HMW}, weights = {DEQ}, dma = {DMA}, activation = {ACT};
UNL (HMX release before `done`) is read on its own. No reading unless D varies (>= 10 / 20 in each D pass) and C fixes it.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from bench.nd_s135 import arm_stats, threads_ok, D_MIN_VARYING, FIX_MAX_VARYING, SHARE_FAIL

ARMS = ("D_a", "OUT_a", "DEQ_a", "DMA_a", "ACT_a", "HMW_a", "UNL_a", "DO_a", "C_a",
        "C_b", "DO_b", "UNL_b", "HMW_b", "ACT_b", "DMA_b", "DEQ_b", "OUT_b", "D_b")
ENV = {"D": "", "C": "ND_HMX_NHVX=1", "OUT": "ND_LINE=out", "DEQ": "ND_LINE=deq", "DMA": "ND_LINE=dma",
       "ACT": "ND_LINE=act", "HMW": "ND_LINE=hmw", "UNL": "ND_LINE=unl", "DO": "ND_LINE=deq+out"}
BITS = {"D": 0, "C": 0, "OUT": 256, "DEQ": 128, "DMA": 64, "ACT": 512, "HMW": 2048, "UNL": 1024, "DO": 384}
LINES = ("OUT", "DEQ", "DMA", "ACT", "HMW", "UNL", "DO")
GROUP = {"output": ("OUT", "HMW"), "weights": ("DEQ",), "dma": ("DMA",), "activation": ("ACT",)}
WHERE = {   # the hand-off each group names, at pin-line (99b95488c + chain), for the reading text
    "output": "HMX output stores -> HVX output copy (hmx-queue.c `done` after the job / matmul-ops.c transfer_output_chunk_threaded)",
    "weights": "HVX dequantized weight stores -> HMX weight loads (end of dequantize_tiled_weight_chunk_to_fp16_tiles -> hmx_queue_push)",
    "dma": "weight DMA -> HVX dequantization (dma_queue_pop -> dequantize_tiled_weight_chunk_to_fp16_tiles)",
    "activation": "HVX activation stores -> HMX activation loads (end of transfer_activation_chunk_threaded)",
}
_BITS = re.compile(r"nd line: ND_LINE=\S+ bits=(\d+)")


def cls_of(arm: str) -> str:
    return arm.rsplit("_", 1)[0]


def bits_ok(log_text: str, arm: str) -> bool:
    m = _BITS.findall(log_text)
    return bool(m) and all(int(b) == BITS[cls_of(arm)] for b in m)


def _cls(pa: dict, pb: dict) -> str:
    if pa["varying"] <= FIX_MAX_VARYING and pb["varying"] <= FIX_MAX_VARYING:
        return "fixes it"
    if pa["share"] < SHARE_FAIL and pb["share"] < SHARE_FAIL:
        return "does not fix it"
    return "partly"


def read(stats: dict[str, dict], bits: dict[str, bool] | None = None, threads: dict[str, bool] | None = None) -> dict:
    bits, threads = bits or {}, threads or {}
    out: dict = {"arms": stats, "void_arms": [a for a in ARMS if a in bits and not bits[a]]}
    d_ok = all(stats[a]["varying"] >= D_MIN_VARYING for a in ("D_a", "D_b"))
    c_ok = all(stats[a]["varying"] <= FIX_MAX_VARYING for a in ("C_a", "C_b"))
    bad_threads = [a for a in ARMS if a in threads and not threads[a]]
    dc_void = any(a in out["void_arms"] for a in ("D_a", "D_b", "C_a", "C_b"))
    out["validity"] = {"D_varies": d_ok, "C_fixes": c_ok, "threads_ok": not bad_threads, "D_C_bits_ok": not dc_void}
    if not (d_ok and c_ok) or bad_threads or dc_void:
        out["reading"] = "no reading"
        return out
    cls = {x: ("void" if f"{x}_a" in out["void_arms"] or f"{x}_b" in out["void_arms"] else _cls(stats[f"{x}_a"], stats[f"{x}_b"]))
           for x in LINES}
    out["class"] = cls
    if any(v == "void" for v in cls.values()):
        out["reading"] = "void: " + ", ".join(x for x, v in cls.items() if v == "void")
        return out
    fixing = [g for g, members in GROUP.items() if any(cls[m] == "fixes it" for m in members)]
    out["groups_fixing"] = fixing
    if cls["UNL"] == "fixes it":
        out["reading"] = ("releasing the HMX unit before `done` removes it: HMX work is still in flight when hmx-queue.c sets `done` "
                          "(atomic_fetch_add(&d->done, 1) after d->func): line-level cause")
    elif len(fixing) == 1:
        out["reading"] = f"one hand-off: {fixing[0]}: {WHERE[fixing[0]]}"
    elif len(fixing) > 1:
        out["reading"] = "a wait at several hand-offs removes it (" + ", ".join(fixing) + "): a timing effect; the line is not shown"
    elif cls["DO"] == "fixes it":
        out["reading"] = "only the weight and output hand-offs together (as the inline pair); no single line"
    elif all(cls[x] == "does not fix it" for x in LINES):
        out["reading"] = "no wait at these hand-offs removes it: not a late-landing write at any of these lines"
    else:
        out["reading"] = "partly: " + ", ".join(f"{x} {cls[x]}" for x in LINES if cls[x] == "partly")
    return out


def read_dir(d: Path, want_threads: int) -> dict:
    stats, bits, thr = {}, {}, {}
    for a in ARMS:
        stats[a] = arm_stats([json.loads(x) for x in open(d / f"{a}.jsonl")])
        log = (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else ""
        bits[a], thr[a] = bits_ok(log, a), threads_ok(log, want_threads)
    r = read(stats, bits, thr)
    r["median_s"] = {a: stats[a].get("median_s") for a in ARMS}   # secondary: cost of each wait (not a fix's cost)
    return r


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 4), indent=1))
    else:
        print(__doc__)

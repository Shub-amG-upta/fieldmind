"""M9-S163 (1.6, pinned cores; pre-registered in reports/nd/m9_cause_prereg.md, "Amendments M9-S160 to M9-S163").
Arms D (nothing), P2 (-C 0x1c --cpu-strict 1, cores 2-4), P1 (-C 0x03 --cpu-strict 1, cores 0-1), C (ND_HMX_NHVX=1), two passes each.
    python -m bench.nd_s163 read <out dir> [threads]
Reading per mask: "pinning fixes it" if <= 1 prompt varies in both passes, "does not fix it" if the bit-identical share < 0.95
in both, else "partly". No reading unless D varies (>= 10 / 20 prompts in each D pass), C fixes it (<= 1 in each C pass) and
the lane logs show the default thread count. A P arm whose server threads left the mask is void.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from bench.nd_s135 import arm_stats, threads_ok

D_MIN_VARYING, FIX_MAX_VARYING, SHARE_FAIL = 10, 1, 0.95
ARMS = ("D_a", "P2_a", "P1_a", "C_a", "C_b", "P1_b", "P2_b", "D_b")
MASK_CORES = {"P1": {0, 1}, "P2": {2, 3, 4}}


def parse_cpus(lst: str) -> set[int]:
    """'2-4' / '0,1' / '0-1,5' -> a set of core numbers."""
    out: set[int] = set()
    for part in lst.strip().split(","):
        if not part:
            continue
        a, _, b = part.partition("-")
        out |= set(range(int(a), int(b or a) + 1))
    return out


def mask_ok(cpus_allowed: list[str], cls: str) -> bool:
    """Every server thread's Cpus_allowed_list lies inside the mask's cores; at least one thread was read."""
    return bool(cpus_allowed) and all(parse_cpus(x) <= MASK_CORES[cls] for x in cpus_allowed)


def read(stats: dict, masks: dict | None = None, threads: dict | None = None) -> dict:
    masks, threads = masks or {}, threads or {}
    out: dict = {"arms": stats, "void_arms": [a for a in ARMS if a[:2] in MASK_CORES and a in masks and not masks[a]]}
    bad = [a for a in ARMS if a in threads and not threads[a]]
    d_ok = all(stats[a]["varying"] >= D_MIN_VARYING for a in ("D_a", "D_b"))
    c_ok = all(stats[a]["varying"] <= FIX_MAX_VARYING for a in ("C_a", "C_b"))
    out["validity"] = {"D_varies": d_ok, "C_fixes": c_ok, "threads_ok": not bad}
    if not (d_ok and c_ok) or bad:
        out["reading"] = "no reading"
        return out
    cls = {}
    for x in MASK_CORES:
        pa, pb = stats[f"{x}_a"], stats[f"{x}_b"]
        if f"{x}_a" in out["void_arms"] or f"{x}_b" in out["void_arms"]:
            cls[x] = "void"
        elif pa["varying"] <= FIX_MAX_VARYING and pb["varying"] <= FIX_MAX_VARYING:
            cls[x] = "pinning fixes it"
        elif pa["share"] < SHARE_FAIL and pb["share"] < SHARE_FAIL:
            cls[x] = "does not fix it"
        else:
            cls[x] = "partly"
    out["class"] = cls
    if len(set(cls.values())) > 1 and "void" not in cls.values():
        out["reading"] = "the core class matters: " + ", ".join(f"{k} {v}" for k, v in cls.items())
    else:
        out["reading"] = "; ".join(f"{k} {v}" for k, v in cls.items())
    return out


def read_dir(d: Path, want_threads: int) -> dict:
    stats, masks, thr = {}, {}, {}
    for a in ARMS:
        stats[a] = arm_stats([json.loads(x) for x in open(d / f"{a}.jsonl")])
        log = (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else ""
        thr[a] = threads_ok(log, want_threads)
        if a[:2] in MASK_CORES:
            f = d / f"{a}.cpus_allowed.txt"
            masks[a] = mask_ok(re.findall(r"[0-9][0-9,\-]*", f.read_text()) if f.exists() else [], a[:2])
    r = read(stats, masks, thr)
    r["masks_ok"] = masks
    return r


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 4), indent=1))
    else:
        print(__doc__)

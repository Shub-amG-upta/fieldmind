"""M9-S137 / M9-S138 (pre-registered, reports/nd/m9_cause_prereg.md): which stage of an HMX matmul carries the race. pin-hmxinl at
the default threads; arms D (nothing inline), Ia / Id / Io (only the activation conversion / weight dequantization / output copy
runs inline, i.e. with one thread), I7 (all three inline: positive control), C (HMX cap 1, the paper's fix), two passes each.
    python -m bench.nd_s137 read <out dir> [threads]
Reading per stage X: "fixes it" if <= 1 prompt varies in both passes, "does not fix it" if the bit-identical share < 0.95 in both
passes, else "partly"; no reading unless D varies (>= 10 / 20 prompts in each pass) and C and I7 fix it. Secondary (reported):
clean share against C's answer per arm (bench.nd_clean) and whether I7's records equal C's.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from bench.nd_s135 import arm_stats, threads_ok, D_MIN_VARYING, FIX_MAX_VARYING, SHARE_FAIL

ARMS = ("D_a", "Ia_a", "Id_a", "Io_a", "I7_a", "C_a", "C_b", "I7_b", "Io_b", "Id_b", "Ia_b", "D_b")
STAGES = {"Ia": "activation conversion", "Id": "weight dequantization", "Io": "output copy"}
MASK = {"D": 0, "Ia": 1, "Id": 2, "Io": 4, "I7": 7, "C": 0}
_MASK = re.compile(r"nd hmxinline: ND_HMX_INLINE=\S+ mask=(\d+)")


def mask_ok(log_text: str, arm: str) -> bool:
    """Validity: the lane log's 'nd hmxinline' line shows the arm's mask (C and D: 0)."""
    m = _MASK.search(log_text)
    return bool(m) and int(m.group(1)) == MASK[arm.split("_")[0]]


def _fixes(a: dict, b: dict) -> str:
    if a["varying"] <= FIX_MAX_VARYING and b["varying"] <= FIX_MAX_VARYING:
        return "fixes it"
    if a["share"] < SHARE_FAIL and b["share"] < SHARE_FAIL:
        return "does not fix it"
    return "partly"


def read(stats: dict, masks: dict | None = None, threads: dict | None = None, d_min: int = D_MIN_VARYING) -> dict:
    """d_min: prompts that must vary in each D pass (M9-S137: 10 of 20; M9-S143 on ST-1's 12 prompts: 6)."""
    masks, threads = masks or {}, threads or {}
    out: dict = {"arms": stats}
    bad = [a for a in ARMS if (a in masks and not masks[a]) or (a in threads and not threads[a])]
    d_ok = all(stats[a]["varying"] >= d_min for a in ("D_a", "D_b"))
    c_ok = _fixes(stats["C_a"], stats["C_b"]) == "fixes it"
    i7_ok = _fixes(stats["I7_a"], stats["I7_b"]) == "fixes it"
    out["validity"] = {"D_varies": d_ok, "C_fixes": c_ok, "I7_fixes": i7_ok, "invalid_arms": bad}
    if not (d_ok and c_ok and i7_ok) or bad:
        out["reading"] = "no reading"
        return out
    cls = {s: _fixes(stats[f"{s}_a"], stats[f"{s}_b"]) for s in STAGES}
    out["stage"] = {STAGES[s]: v for s, v in cls.items()}
    fixes = [STAGES[s] for s, v in cls.items() if v == "fixes it"]
    if len(fixes) == 1:
        out["reading"] = f"the race is in the {fixes[0]}"
    elif len(fixes) > 1:
        out["reading"] = "any one of these stages inline removes it: " + ", ".join(fixes)
    elif all(v == "does not fix it" for v in cls.values()):
        out["reading"] = "no single stage: it needs two or more stages inline"
    else:
        out["reading"] = "partly: " + ", ".join(f"{STAGES[s]} {v}" for s, v in cls.items())
    return out


def read_dir(d: Path, want_threads: int, d_min: int = D_MIN_VARYING) -> dict:
    from bench import nd_clean
    stats, masks, thr = {}, {}, {}
    rows = {}
    for a in ARMS:
        rows[a] = [json.loads(x) for x in open(d / f"{a}.jsonl")]
        stats[a] = arm_stats(rows[a])
        log = (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else ""
        masks[a] = mask_ok(log, a)
        thr[a] = threads_ok(log, want_threads)
    r = read(stats, masks, thr, d_min)
    try:
        ref = nd_clean.reference([rows["C_a"], rows["C_b"]])
        r["clean_vs_C"] = {a: nd_clean.signature(rows[a], ref) for a in ARMS if not a.startswith("C")}
    except ValueError as e:      # C varied: no reference (the reading is then "no reading" anyway)
        r["clean_vs_C"] = str(e)
    return r


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 4,
                                  int(sys.argv[4]) if len(sys.argv) > 4 else D_MIN_VARYING), indent=1))
    else:
        print(__doc__)

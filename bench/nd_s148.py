"""M9-S148 / M9-S151 (pre-registered): pairs of HMX-matmul stages run inline (pin-hmxinl), with fuel-gauge energy.
Arms D_a Pad_a Pdo_a Pao_a C_a C_b Pao_b Pdo_b Pad_b D_b (D nothing inline; Pad activation + dequantization, Pdo dequantization +
output copy, Pao activation + output copy; C HMX cap 1). Readings per pair with M9-S137's rules (bench.nd_s137._fixes).
    python -m bench.nd_s148 read <out dir> [threads]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from bench.nd_s135 import arm_stats, threads_ok, D_MIN_VARYING
from bench.nd_s137 import _fixes

ARMS = ("D_a", "Pad_a", "Pdo_a", "Pao_a", "C_a", "C_b", "Pao_b", "Pdo_b", "Pad_b", "D_b")
PAIRS = {"Pad": "activation + dequantization", "Pdo": "dequantization + output copy", "Pao": "activation + output copy"}
MASK = {"D": 0, "Pad": 3, "Pdo": 6, "Pao": 5, "C": 0}
_MASK = re.compile(r"nd hmxinline: ND_HMX_INLINE=\S+ mask=(\d+)")


def mask_ok(log_text: str, arm: str) -> bool:
    m = _MASK.search(log_text)
    return bool(m) and int(m.group(1)) == MASK[arm.split("_")[0]]


def read(stats: dict, masks: dict | None = None, threads: dict | None = None, d_min: int = D_MIN_VARYING) -> dict:
    masks, threads = masks or {}, threads or {}
    bad = [a for a in ARMS if (a in masks and not masks[a]) or (a in threads and not threads[a])]
    d_ok = all(stats[a]["varying"] >= d_min for a in ("D_a", "D_b"))
    c_ok = _fixes(stats["C_a"], stats["C_b"]) == "fixes it"
    out: dict = {"arms": stats, "validity": {"D_varies": d_ok, "C_fixes": c_ok, "invalid_arms": bad}}
    if not (d_ok and c_ok) or bad:
        out["reading"] = "no reading"
        return out
    cls = {p: _fixes(stats[f"{p}_a"], stats[f"{p}_b"]) for p in PAIRS}
    out["pair"] = {PAIRS[p]: v for p, v in cls.items()}
    fixes = [PAIRS[p] for p, v in cls.items() if v == "fixes it"]
    if fixes:
        out["reading"] = "these pairs inline remove it: " + "; ".join(fixes)
    elif all(v == "does not fix it" for v in cls.values()):
        out["reading"] = "no pair removes it: all three stages are needed"
    else:
        out["reading"] = "partly: " + ", ".join(f"{PAIRS[p]} {v}" for p, v in cls.items())
    return out


def read_dir(d: Path, want_threads: int) -> dict:
    stats, masks, thr = {}, {}, {}
    for a in ARMS:
        stats[a] = arm_stats([json.loads(x) for x in open(d / f"{a}.jsonl")])
        log = (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else ""
        masks[a] = mask_ok(log, a); thr[a] = threads_ok(log, want_threads)
    return read(stats, masks, thr)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 4), indent=1))
    else:
        print(__doc__)

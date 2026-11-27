"""M9-G5 scorer (TASKS 11.16): ST-1 on the OnePlus Open (SM8550, Hexagon v73) hot, arms back to back with no cooling.

    python -m bench.nd_g5 read results/nd/m9_g5_sm8550
    python -m bench.nd_g5 read results/nd/m9_g5b_sm8650 29     (layer count of the 3B)
    python -m bench.nd_g5 read results/nd/m9_g5d_sm8750 29 6   (8 Elite: six HVX threads, M9-G5d)

Arms in order D_a, C_a, C_b, D_b (D = pinned build at its default 4 HVX threads, C = pin-hmxcap with ND_HMX_NHVX=1), 300 calls each,
ST-1's 12 long prompts. Per arm: bench.nd_stress.analyse_session (first 2 calls aside; odd = differs from that prompt's modal record
in the arm). Reading: odd calls, D arms pooled against C arms pooled, two-sided Fisher exact test at ALPHA, plus the cap's own
rule-of-three bound. Registered in reports/nd/m9_cause_prereg.md, "Amendment M9-G5", before any call.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from bench.nd_stress import SKIP, analyse_session

ARMS = ("D_a", "C_a", "C_b", "D_b")
WANT = 300
MIN_OK = 0.95
ALPHA = 0.01
THREADS = 4
LAYERS = 17         # Llama 3.2 1B (M9-G5; its lane logs: offloaded 17/17); M9-G5b (Llama 3.2 3B) passes 29 on the command line, see its post-run note


def lane_ok(arm: str, lane: str, layers: int = LAYERS, threads: int = THREADS) -> dict:
    off = re.search(r"offloaded (\d+)/(\d+) layers", lane)
    htp = re.search(r"HTP0 model buffer size\s*=\s*([0-9.]+) MiB", lane)
    cap = "nd hmxcap: HMX matmuls use 1 HVX threads" in lane
    return {"threads": f"hwinfo: threads {threads}," in lane,
            "all_layers_on_npu": bool(off) and off.group(1) == off.group(2) == str(layers) and bool(htp) and float(htp.group(1)) > 0,
            "cap_line": cap if arm.startswith("C") else not cap}


def read(rows: dict[str, list[dict]], lanes: dict[str, str], layers: int = LAYERS, threads: int = THREADS) -> dict:
    st = {a: analyse_session(rows[a]) for a in ARMS if a in rows}
    lo = {a: lane_ok(a, lanes.get(a, ""), layers, threads) for a in ARMS}
    validity = {
        "complete": all(a in rows and len(rows[a]) >= WANT for a in ARMS),
        "answered": all(st[a]["calls"] and (st[a]["calls"] - st[a]["failed"]) / st[a]["calls"] >= MIN_OK for a in st) and len(st) == len(ARMS),
        "lanes": all(all(v.values()) for v in lo.values()),
    }
    out = {"validity": validity, "lanes": lo,
           "per_arm": {a: {k: v[k] for k in ("calls", "varying", "odd", "failed", "median_s")} for a, v in st.items()}}
    if not all(validity.values()):
        out["reading"] = "no reading: invalid (" + ", ".join(k for k, v in validity.items() if not v) + ")"
        return out
    n = {f: sum(st[a]["calls"] - SKIP - st[a]["failed"] for a in ARMS if a[0] == f) for f in "DC"}
    o = {f: sum(st[a]["odd"] for a in ARMS if a[0] == f) for f in "DC"}
    from scipy.stats import fisher_exact
    p = float(fisher_exact([[o["D"], n["D"] - o["D"]], [o["C"], n["C"] - o["C"]]], alternative="two-sided")[1])
    out |= {"default": {"counted": n["D"], "odd": o["D"]}, "cap": {"counted": n["C"], "odd": o["C"]}, "p_two_sided": p,
            "cap_upper_95_per_call": round(3 / n["C"], 6) if o["C"] == 0 else None}
    cap = "the cap repeats" if o["C"] == 0 else "the cap varies"
    dflt = ("the default varies more than the cap" if p < ALPHA and o["D"] > o["C"] else
            "the default varies, not shown to differ from the cap" if o["D"] else "the default repeats")
    out["reading"] = f"hot, back to back: {cap}; {dflt}"
    return out


def read_dir(d: Path, layers: int = LAYERS, threads: int = THREADS) -> dict:
    rows = {a: [json.loads(x) for x in open(d / f"{a}.jsonl") if x.strip()] for a in ARMS if (d / f"{a}.jsonl").exists()}
    lanes = {a: (d / f"{a}.lane.log").read_text(errors="ignore") for a in ARMS if (d / f"{a}.lane.log").exists()}
    return read(rows, lanes, layers, threads)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else LAYERS,
                                  int(sys.argv[4]) if len(sys.argv) > 4 else THREADS), indent=1))
    else:
        print(__doc__)

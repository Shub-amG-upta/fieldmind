"""M9-S197 (H2): heat with rest time held equal (amendment M9-S197, reports/nd/m9_cause_prereg.md; written before any call).

30 blocks of one ST-1 pass (12 calls) on ONE server; every block follows the same 180 s idle gap. W = a CPU heater runs through the
gap and the block; R = nothing. Order: numpy.random.default_rng(197).permutation of 15 W + 15 R.

    python -m bench.nd_s197 plan
    python -m bench.nd_s197 score <S197.jsonl> <blocks.tsv> <lane.log> <threads>
blocks.tsv: "<block index> <W|R> <start cpu_max_c> <laptop time>" per line.
"""
from __future__ import annotations

import json
import statistics
import sys

import numpy as np

SEED, N_W, N_R, BLOCK = 197, 15, 15, 12
MIN_COMPLETE = 27          # registered: >= 27 of 30 blocks complete
SEPARATION_C = 8.0         # registered: median start cpu_max_c W - R >= 8.0 C
LAYERS = 29                # Llama 3.2 3B


def plan() -> list[str]:
    return [("R", "W")[int(i)] for i in np.random.default_rng(SEED).permutation([0] * N_R + [1] * N_W)]


def read_blocks(path: str) -> list[tuple[int, str, float | None]]:
    out = []
    for line in open(path):
        p = line.split()
        if len(p) >= 3:
            t = None if p[2] == "None" else float(p[2])
            out.append((int(p[0]), p[1], t))
    return out


def score(rows: list[dict], blocks: list[tuple[int, str, float | None]], lane: str, threads: int) -> dict:
    from bench.nd_g5 import lane_ok
    from bench.nd_s125_129 import BLOCK as B125, odd_flags, score125
    assert B125 == BLOCK
    rows = [r for r in rows if "id" in r]
    as_ch = [(b, {"W": "H", "R": "C"}[k], t) for b, k, t in blocks]
    s = score125(rows, as_ch)
    flags = odd_flags(rows)
    complete = 0
    first4 = {"W": [0, 0], "R": [0, 0]}
    for b, k, _ in blocks:
        rs = rows[b * BLOCK:(b + 1) * BLOCK]
        complete += len(rs) == BLOCK and all(r.get("status") == "ok" for r in rs)
        f4 = [x for x in flags[b * BLOCK:b * BLOCK + 4] if x is not None]
        first4[k][0] += sum(f4)
        first4[k][1] += len(f4)
    temps = {k: [t for _, kk, t in blocks if kk == k and t is not None] for k in "WR"}
    sep = (statistics.median(temps["W"]) - statistics.median(temps["R"])) if temps["W"] and temps["R"] else None
    lk = lane_ok("D_x", lane, LAYERS, threads)
    val = {"blocks_complete": complete >= MIN_COMPLETE and len(blocks) == N_W + N_R,
           "heater_separates": sep is not None and sep >= SEPARATION_C,
           "threads_and_layers": bool(lk["threads"] and lk["all_layers_on_npu"])}
    out = {"validity": val, "complete_blocks": complete, "median_start_c": {k: statistics.median(v) if v else None for k, v in temps.items()},
           "separation_c": sep, "W": s["H"], "R": s["C"], "p_one_sided": s["p_one_sided"],
           "secondary_first4": {k: {"odd": v[0], "calls": v[1]} for k, v in first4.items()}}
    if not val["heater_separates"]:
        out["reading"] = "no reading: the heater did not separate the conditions"
    elif not all(val.values()):
        out["reading"] = "no reading: invalid (" + ", ".join(k for k, ok in val.items() if not ok) + ")"
    else:
        out["reading"] = "heat causes it with rest time held equal" if s["reading"] == "heat causes it" else "no heat effect at equal rest"
    return out


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "plan":
        print(" ".join(plan()))
    elif len(sys.argv) == 6 and sys.argv[1] == "score":
        rows = [json.loads(x) for x in open(sys.argv[2]) if x.strip()]
        print(json.dumps(score(rows, read_blocks(sys.argv[3]), open(sys.argv[4], errors="replace").read(), int(sys.argv[5])), indent=1))
    else:
        print(__doc__)

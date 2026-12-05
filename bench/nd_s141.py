"""M9-S141 (pre-registered): Llama 3.1 8B on the SM8750, arms D_a F_a F_b D_b (D default, F HMX cap 1), with a frozen clean-share
prediction.
    python -m bench.nd_s141 read <out dir>
Readings: M9-S112's 1-4 (varying prompts per arm), R1 (the 8B's pooled D clean share below the 3B's 69 / 171, one-sided Fisher
p < 0.05), R2 (the 95 % interval of the 8B's D clean share overlaps the frozen 0.011-0.068: "holds"; above: "too high"; below: "too low").
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

PRED = (0.011, 0.068)        # frozen in the M9-S141 amendment (3B hazard x size law, 722 tokens)
REF_3B = (69, 171)           # M9-S90 D clean / calls (reports/nd/clean_answer_2026-11-22.md)
ALPHA = 0.05


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def s112_reading(vary: dict) -> str:
    """M9-S112's agent readings from the number of varying prompts per arm."""
    if any(vary[a] > 0 for a in ("F_a", "F_b")):
        return "3: the fix fails on the 8B"
    if all(vary[a] >= 3 for a in ("D_a", "D_b")):
        return "1: the race and the fix carry to the 8B"
    if all(vary[a] <= 1 for a in ("D_a", "D_b")):
        return "2: the 8B default does not vary"
    return "4: otherwise"


def read(vary: dict, clean: int, calls: int) -> dict:
    from scipy.stats import fisher_exact
    k3, n3 = REF_3B
    p = float(fisher_exact([[clean, calls - clean], [k3, n3 - k3]], alternative="less").pvalue)
    lo, hi = wilson(clean, calls)
    r2 = "holds" if hi >= PRED[0] and lo <= PRED[1] else ("too high" if lo > PRED[1] else "too low")
    return {"s112": s112_reading(vary), "clean": clean, "calls": calls, "clean_share": round(clean / calls, 4) if calls else None,
            "wilson95": [round(lo, 4), round(hi, 4)], "R1_p_one_sided": p,
            "R1": "the 8B hits it more often than the 3B" if p < ALPHA else "no measurable difference from the 3B",
            "R2": f"the size law {r2}" if r2 == "holds" else f"the size law is {r2}"}


def read_dir(d: Path) -> dict:
    from bench import nd_clean
    from bench.nd_s135 import arm_stats
    rows = {a: [json.loads(x) for x in open(d / f"{a}.jsonl")] for a in ("D_a", "F_a", "F_b", "D_b")}
    vary = {a: arm_stats(r)["varying"] for a, r in rows.items()}
    try:
        ref = nd_clean.reference([rows["F_a"], rows["F_b"]])
    except ValueError as e:
        return {"s112": s112_reading(vary), "note": f"no clean reference: {e}"}
    sig = [nd_clean.signature(rows[a], ref) for a in ("D_a", "D_b")]
    out = read(vary, sum(s["clean"] for s in sig), sum(s["calls"] for s in sig))
    out["varying"] = vary
    out["off_recurring_calls"] = sum(s["off_recurring_calls"] for s in sig)
    return out


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2])), indent=1))
    else:
        print(__doc__)

"""M9-G2 scorer: does the Apple Neural Engine stay repeatable at four processes at once and over a 3,000-call hot session? (G's Mac)

    python -m bench.nd_g2 read results/nd/m9_g2_mac

Arms (order fixed): C_a (3B cool) | X4 (hot, four processes at once: X4_1 3B, X4_2 3B, X4_3 1B, X4_4 1B) | LL (3B hot, 3,000 calls) | C_b (3B cool).
Per file the measure is ST-1a2's: bench.nd_stress.analyse_session on the token record (first 2 calls aside; odd = record differs from that
prompt's modal record in the file). Registered in reports/nd/m9_cause_prereg.md, "Amendment M9-G2", before any call.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from bench.nd_stress import SKIP, _key, analyse_session

FILES = ("C_a", "X4_1", "X4_2", "X4_3", "X4_4", "LL", "C_b")
WANT = {"C_a": 300, "X4_1": 600, "X4_2": 600, "X4_3": 600, "X4_4": 600, "LL": 3000, "C_b": 300}
THREE_B = ("C_a", "X4_1", "X4_2", "LL", "C_b")
MIN_OK = 0.95


def load(p: Path) -> list[dict]:
    return [json.loads(x) for x in open(p) if x.strip()]


def modal(rows: list[dict]) -> dict:
    by: dict = {}
    for r in rows[SKIP:]:
        k = _key(r)
        if k is not None:
            by.setdefault(r["id"], []).append(k)
    return {i: max(set(v), key=v.count) for i, v in by.items()}


def read(files: dict[str, list[dict]]) -> dict:
    present = all(k in files and len(files[k]) >= WANT[k] for k in FILES)
    ok = all(sum(r.get("status") == "ok" for r in files.get(k, [])) / max(1, len(files.get(k, []))) >= MIN_OK for k in FILES)
    st = {k: analyse_session(v) for k, v in files.items() if k in FILES}
    out = {"validity": {"complete": present, "answered": ok},
           "per_file": {k: {x: v[x] for x in ("calls", "varying", "odd", "failed", "median_s")} for k, v in st.items()}}
    ref = modal(files.get("C_a", [])) if "C_a" in files else {}
    out["three_b_modal_equals_C_a"] = {k: (modal(files[k]) == ref) for k in THREE_B if k in files and k != "C_a"}
    n = sum(max(0, v["calls"] - SKIP - v["failed"]) for v in st.values())
    out["counted_calls"] = n
    out["upper_95_per_call"] = round(3 / n, 6) if n else None        # rule of three, if no odd call
    if not all(out["validity"].values()):
        out["reading"] = "no reading: invalid (" + ", ".join(k for k, v in out["validity"].items() if not v) + ")"
        return out
    varying = [k for k, v in st.items() if v["odd"] > 0]
    out["reading"] = ("the ANE repeats under four processes and a 3,000-call hot session" if not varying else
                      "the ANE varies under " + ", ".join(sorted(varying)))
    return out


def read_dir(d: Path) -> dict:
    return read({p.stem: load(p) for p in sorted(d.glob("*.jsonl")) if p.stem in FILES})


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2])), indent=1))
    else:
        print(__doc__)

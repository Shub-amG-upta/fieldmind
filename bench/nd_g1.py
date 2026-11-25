"""M9-G1 scorer: does a second Genie process on the NPU raise Genie's run-to-run variation when heat is held down? (SM8750)

    python -m bench.nd_g1 read results/nd/m9_g1_sm8750

Arms (palindromic): H1_a, H2_a, H2_b, H1_b. H1 = one Genie process; H2 = two at once (files <arm>_p1.jsonl, <arm>_p2.jsonl).
Every call starts only at cpu_max_c <= HOLD_C (bench.nd_genie --hold-c), so heat is held down in every arm alike.
Per process file the measure is ST-2's (bench.nd_stress.analyse_session: first 2 calls aside, odd = reply differs from that
prompt's modal reply in the file). Registered in reports/nd/m9_cause_prereg.md, "Amendment M9-G1", before any call.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from bench.nd_stress import SKIP, analyse_session

ARMS_1 = ("H1_a", "H1_b")
ARMS_2 = ("H2_a", "H2_b")
HOLD_C = 80.0
MIN_OK = 0.95        # validity: each process answers >= 95 % of its calls
MIN_HELD = 0.95      # validity: >= 95 % of calls start at cpu_max_c <= HOLD_C
MIN_OVERLAP = 0.80   # validity: >= 80 % of an H2 process's calls overlap a call of the other process
ALPHA = 0.01         # two-sided Fisher exact test on odd / counted calls, one-process arms against two-process arms


def load(p: Path) -> list[dict]:
    return [json.loads(x) for x in open(p) if x.strip()]


def counted(st: dict) -> int:
    return max(0, st["calls"] - SKIP - st["failed"])


def overlap_share(a: list[dict], b: list[dict]) -> float:
    """Share of a's calls whose [t_start_s, t_end_s] overlaps some call of b."""
    iv = sorted((r["t_start_s"], r["t_end_s"]) for r in b if r.get("t_start_s") is not None and r.get("t_end_s") is not None)
    calls = [r for r in a if r.get("t_start_s") is not None and r.get("t_end_s") is not None]
    if not calls or not iv:
        return 0.0
    hit = sum(any(s < r["t_end_s"] and r["t_start_s"] < e for s, e in iv) for r in calls)
    return hit / len(calls)


def fisher(o1: int, n1: int, o2: int, n2: int) -> float:
    from scipy.stats import fisher_exact
    return float(fisher_exact([[o1, n1 - o1], [o2, n2 - o2]], alternative="two-sided")[1])


def read(files: dict[str, list[dict]]) -> dict:
    """files: {"H1_a": rows, "H2_a_p1": rows, "H2_a_p2": rows, ...}"""
    st = {k: analyse_session(v) for k, v in files.items()}
    ok = {k: (sum(r.get("status") == "ok" for r in v) / max(1, len(v))) >= MIN_OK for k, v in files.items()}
    temps = [r.get("start_cpu_c") for v in files.values() for r in v]
    held = sum(t is not None and t <= HOLD_C for t in temps) / max(1, len(temps))
    ov = {}
    for a in ARMS_2:
        p1, p2 = files.get(f"{a}_p1", []), files.get(f"{a}_p2", [])
        ov[a] = min(overlap_share(p1, p2), overlap_share(p2, p1))
    validity = {"answered": all(ok.values()) and all(k in files for k in ARMS_1 + tuple(f"{a}_p{i}" for a in ARMS_2 for i in (1, 2))),
                "held": held >= MIN_HELD, "overlap": all(v >= MIN_OVERLAP for v in ov.values())}
    one = [k for k in st if k in ARMS_1]
    two = [k for k in st if k.rsplit("_p", 1)[0] in ARMS_2]
    o1, n1 = sum(st[k]["odd"] for k in one), sum(counted(st[k]) for k in one)
    o2, n2 = sum(st[k]["odd"] for k in two), sum(counted(st[k]) for k in two)
    out = {"validity": validity, "held_share": round(held, 3), "overlap": {k: round(v, 3) for k, v in ov.items()},
           "per_file": {k: {x: v[x] for x in ("calls", "varying", "odd", "failed", "median_s")} for k, v in st.items()},
           "one_process": {"odd": o1, "counted": n1}, "two_processes": {"odd": o2, "counted": n2}}
    if not all(validity.values()):
        out["reading"] = "no reading: invalid (" + ", ".join(k for k, v in validity.items() if not v) + ")"
        return out
    p = fisher(o1, n1, o2, n2)
    r1, r2 = o1 / max(1, n1), o2 / max(1, n2)
    out["p_two_sided"] = p
    out["reading"] = ("two processes raise Genie's variation" if p < ALPHA and r2 > r1 else
                      "two processes lower Genie's variation" if p < ALPHA and r2 < r1 else
                      "no two-process effect shown")
    return out


def read_dir(d: Path) -> dict:
    # arm files only: "H1_a.jsonl", "H2_a_p1.jsonl"; never "<arm>.temps.jsonl" or a renamed "<arm>.partial.*" file
    files = {p.stem: load(p) for p in sorted(d.glob("*.jsonl"))
             if "." not in p.stem and (p.stem in ARMS_1 or p.stem.rsplit("_p", 1)[0] in ARMS_2)}
    return read(files)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2])), indent=1))
    else:
        print(__doc__)

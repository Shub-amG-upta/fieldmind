"""M9-S185 scorer: does F16 vary when the chip is hot? (amendment M9-S185, reports/nd/m9_cause_prereg.md; written before any row).

Arms (palindromic): C4_a Ch_a | D4c_a Dhc_a D4h_a Dhh_a | Dhh_b D4h_b Dhc_b D4c_b | Ch_b C4_b. Name = <C|D><4|h>[c|h]_<a|b>: format 4 = Q4_0, h = F16 (gemma-3-1b-it-qat);
C = ND_HMX_NHVX=1 (fix record, cool); D = default; last letter c = cool start, h = hot start (heat phase to >= 74.5 C). Per arm <arm>.jsonl (100 calls),
<arm>.lane.log, <arm>.start.json {"cpu_max_c": the reading just before the first counted call}.
"Changed" = a call's full record differs from its format's fix record (the two C arms of that format, which must agree). No calls are set aside (the warm-ups are
sent outside the rows). Per format and condition, over its two passes: "varies" if both >= 3 prompts varying, "repeats" if both <= 1, else "partly".

    python -m bench.nd_s185 read results/nd/m9_s185_sm8750 6
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter
from pathlib import Path

from bench.nd_s172 import record

ARMS = ("C4_a", "Ch_a", "D4c_a", "Dhc_a", "D4h_a", "Dhh_a", "Dhh_b", "D4h_b", "Dhc_b", "D4c_b", "Ch_b", "C4_b")
HOT_C = 74.5          # registered: a hot arm starts at or above this (median H-block start of M9-S125)
COOL_C = 42.0         # registered: a cool arm starts at or below this
RETRY_BASELINES_C = (55, 60)
SAFE_C = 95.0
VARIES_MIN = 3        # registered
REPEAT_MAX = 1        # registered
FMT = {"4": "Q4_0", "h": "F16"}


def parts(arm: str) -> tuple[str, str, str, str]:
    """(kind C|D, format 4|h, condition cool|hot|fix, pass a|b)"""
    stem, ps = arm.split("_")
    kind, fmt, cond = stem[0], stem[1], (stem[2] if len(stem) > 2 else "")
    return kind, fmt, {"": "fix", "c": "cool", "h": "hot"}[cond], ps


def load(p: Path) -> list[dict]:
    return [json.loads(x) for x in open(p) if x.strip()] if p.exists() else []


def reference(rows_a: list[dict], rows_b: list[dict]) -> tuple[dict, bool]:
    ref: dict = {}
    for r in rows_a + rows_b:
        k = record(r)
        if k is not None:
            ref.setdefault(r["id"], set()).add(k)
    ok = len(ref) == 20 and all(len(v) == 1 for v in ref.values())
    return {i: next(iter(v)) for i, v in ref.items() if len(v) == 1}, ok


def varying(rows: list[dict]) -> int:
    recs: dict = {}
    for r in rows:
        recs.setdefault(r["id"], set()).add(record(r))
    return sum(len(v) > 1 for v in recs.values())


def level(a: int, b: int) -> str:
    return "varies" if min(a, b) >= VARIES_MIN else "repeats" if max(a, b) <= REPEAT_MAX else "partly"


def score(rows: dict, lanes: dict, starts: dict, threads: int, *, baseline_c: int | None = None) -> dict:
    from bench.nd_s135 import threads_ok
    from bench.nd_s179 import on_npu
    out: dict = {"arms": {}}
    refs, ok1 = {}, True
    for f in ("4", "h"):
        refs[f], ok = reference(rows[f"C{f}_a"], rows[f"C{f}_b"])
        ok1 &= ok
    val = {"V1_fix_records_agree": ok1, "V2_threads_and_npu": all(threads_ok(lanes[a], threads) and on_npu(lanes[a]) for a in ARMS)}
    v3 = True
    for a in ARMS:
        k, f, cond, _ = parts(a)
        t = starts.get(a)
        if baseline_c is not None:
            v3 &= t is not None and math.isfinite(t) and (
                HOT_C <= t < SAFE_C if cond == "hot" else t <= baseline_c
            )
        elif cond == "hot":
            v3 &= t is not None and t >= HOT_C
        elif cond == "cool":
            v3 &= t is not None and t <= COOL_C
    val["V3_start_temperatures"] = v3
    if baseline_c is not None:
        out["baseline_max_c"] = baseline_c
        counts = [Counter(r["id"] for r in rows[a] if record(r) is not None) for a in ARMS]
        val["V4_complete_records"] = all(
            len(rows[a]) == 100 and len(count) == 20 and set(count.values()) == {5}
            for a, count in zip(ARMS, counts)
        ) and all(count == counts[0] for count in counts)
    out["validity"] = val
    for a in ARMS:
        k, f, cond, ps = parts(a)
        rs = rows[a]
        lat = sorted(r["latency_ms"] for r in rs if r.get("latency_ms"))
        out["arms"][a] = {"varying": varying(rs), "calls": len(rs), "start_c": starts.get(a),
                          "changed": sum(record(r) != refs[f].get(r["id"]) for r in rs) if k == "D" else None,
                          "median_s": round(lat[len(lat) // 2] / 1000, 3) if lat else None}
    if not all(val.values()):
        out["reading"] = "no reading: invalid (" + ", ".join(x for x, ok in val.items() if not ok) + ")"
        return out
    lv = {}
    for f in ("4", "h"):
        for cond, suff in (("cool", "c"), ("hot", "h")):
            a, b = out["arms"][f"D{f}{suff}_a"]["varying"], out["arms"][f"D{f}{suff}_b"]["varying"]
            lv[(f, cond)] = level(a, b)
    out["levels"] = {f"{FMT[f]} {c}": v for (f, c), v in lv.items()}
    if lv[("4", "hot")] != "varies":
        out["R1_control"] = "no reading: the control did not vary"
        out["R2_F16_hot"] = out["R1_control"]
    else:
        out["R1_control"] = "the control varies"
        out["R2_F16_hot"] = {"varies": "F16 varies when hot", "repeats": "F16 repeats when hot", "partly": "partly"}[lv[("h", "hot")]]
    out["R3_reported"] = {"F16 cool": lv[("h", "cool")], "Q4_0 cool": lv[("4", "cool")],
                          "median_s_F16_over_Q4_0": round(out["arms"]["Dhc_a"]["median_s"] / out["arms"]["D4c_a"]["median_s"], 2)
                          if out["arms"]["Dhc_a"]["median_s"] and out["arms"]["D4c_a"]["median_s"] else None}
    out["reading"] = f"{out['R1_control']}; {out['R2_F16_hot']}"
    return out


def read_dir(d: Path, threads: int, *, baseline_c: int | None = None) -> dict:
    rows = {a: load(d / f"{a}.jsonl") for a in ARMS}
    lanes = {a: (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else "" for a in ARMS}
    starts = {}
    for a in ARMS:
        p = d / f"{a}.start.json"
        start = json.loads(p.read_text()) if p.exists() else {}
        if baseline_c is None or start.get("baseline_max_c") == baseline_c:
            starts[a] = start.get("cpu_max_c")
    return score(rows, lanes, starts, threads, baseline_c=baseline_c)


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "read":
        import argparse

        parser = argparse.ArgumentParser()
        parser.add_argument("out", type=Path)
        parser.add_argument("threads", type=int)
        parser.add_argument("--baseline-c", type=int, choices=RETRY_BASELINES_C)
        args = parser.parse_args(sys.argv[2:])
        print(json.dumps(read_dir(args.out, args.threads, baseline_c=args.baseline_c), indent=1))
    else:
        print(__doc__)

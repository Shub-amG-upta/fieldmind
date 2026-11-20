"""Post hoc (NOT registered) heat analyses for reports/nd/review_2026-11-21.md. Reads existing raw data only; no board.

    python -m bench.nd_posthoc_heat --root-v75 . --root-v79 <dir with results/nd/{m9_heatdef,st1,st2}_sm8750> \
        --root-v73 <dir with results/nd/st1_sm8550>

A. Restart arms (M9-S84 v75, M9-S103 v79): odd calls by pass position since the last server start x chip temperature at
   pass start. Odd = the call's token record differs from that prompt's most common record within the arm (record_hash),
   all calls counted (no warm-up set aside): the same rule as G's M9-S103 temperature table, NOT the drivers' odd_calls.
B. Stress runs with a temperature row every N calls (ST-1 / ST-2): odd calls by the latest cpu_max_c reading before the
   call, first 2 calls set aside, fingerprint bench.nd_stress._key (token record, or Genie's reply text).
"""
from __future__ import annotations

import argparse
import bisect
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_stress as NS  # noqa: E402
from bench.nd_tune import record_hash  # noqa: E402

RESTART_EVERY_PASSES = 3   # M9-S84 / M9-S103 design: restart every 60 calls = 3 passes of 20 prompts
STRESS_BINS = [(0, 55), (55, 65), (65, 75), (75, 85), (85, 200)]


def pass_temps(tsv: str) -> dict[int, float]:
    out = {}
    for line in list(open(tsv))[1:]:
        p = line.rstrip("\n").split("\t")
        if p and p[0].isdigit():
            try:
                out[int(p[0])] = float(p[2].split()[0])
            except (IndexError, ValueError):
                pass
    return out


def restart_arm(folder: str, arm: str) -> list[tuple[int, float | None, bool]]:
    rows = [json.loads(line) for line in open(os.path.join(folder, arm + ".jsonl"))]
    temp = pass_temps(os.path.join(folder, arm + ".passes.tsv"))
    ok = [r for r in rows if r.get("status") == "ok" and r.get("tokens")]
    by = collections.defaultdict(list)
    for r in ok:
        by[r["id"]].append(record_hash(r["tokens"]))
    mode = {k: collections.Counter(v).most_common(1)[0][0] for k, v in by.items()}
    return [(r["rep"], temp.get(r["rep"]), record_hash(r["tokens"]) != mode[r["id"]]) for r in ok]


def restart_table(folder: str, cool_edge: float, hot_edge: float) -> dict:
    """{arm_kind: count} totals, and R arms by (position since restart, temperature band)."""
    per_arm, cells = {}, collections.defaultdict(lambda: [0, 0])
    for arm in ("B_a", "P_a", "R_a", "R_b", "P_b", "B_b"):
        res = restart_arm(folder, arm)
        per_arm[arm] = (sum(o for _, _, o in res), len(res))
        if arm.startswith("R"):
            for rep, t, o in res:
                if t is None:
                    continue
                band = "cool" if t < cool_edge else ("warm" if t < hot_edge else "hot")
                c = cells[(rep % RESTART_EVERY_PASSES, band)]
                c[0] += 1
                c[1] += o
    return {"per_arm": per_arm, "R_cells": {f"pos{k[0]}_{k[1]}": v for k, v in sorted(cells.items())}}


def stress_by_temp(prefix: str) -> dict:
    rows = [json.loads(line) for line in open(prefix + ".jsonl")]
    for i, r in enumerate(rows):
        r.setdefault("call", i)
    rows.sort(key=lambda r: r["call"])
    temps = [t for t in map(json.loads, open(prefix + ".temps.jsonl")) if t.get("cpu_max_c") is not None]
    tc = [t["call"] for t in temps]
    keyed = [(r, NS._key(r)) for r in rows[NS.SKIP:]]
    by = collections.defaultdict(list)
    for r, k in keyed:
        if k:
            by[r["id"]].append(k)
    mode = {i: collections.Counter(v).most_common(1)[0][0] for i, v in by.items()}
    tot, odd = collections.Counter(), collections.Counter()
    for r, k in keyed:
        j = bisect.bisect_right(tc, r["call"]) - 1
        if not k or j < 0:
            continue
        b = next(b for b in STRESS_BINS if b[0] <= temps[j]["cpu_max_c"] < b[1])
        tot[b] += 1
        odd[b] += k != mode[r["id"]]
    return {f"{b[0]}-{b[1]}": [odd[b], tot[b]] for b in STRESS_BINS if tot[b]} | {
        "max_cpu_c": max(t["cpu_max_c"] for t in temps)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root-v75", default=".")
    ap.add_argument("--root-v79", required=True)
    ap.add_argument("--root-v73", required=True)
    a = ap.parse_args(argv)
    nd = lambda root, p: os.path.join(root, "results", "nd", p)  # noqa: E731
    out = {
        # DESIGN (post hoc): bands chosen to split each chip's restart arms into cool / warm / hot with >= 38 calls per cell
        "A_v75_M9-S84": restart_table(nd(a.root_v75, "m9_heatage_sm8650"), 55.0, 65.0),
        "A_v79_M9-S103": restart_table(nd(a.root_v79, "m9_heatdef_sm8750"), 60.0, 80.0),
        "B": {},
    }
    runs = {
        "v75 llama.cpp default ST-1 D": nd(a.root_v75, "st1_sm8650/D"),
        "v75 Genie 3B ST-2 A": nd(a.root_v75, "st2_sm8650/A"), "v75 Genie 3B ST-2 A2": nd(a.root_v75, "st2_sm8650/A2"),
        "v75 Genie 3B ST-2 T": nd(a.root_v75, "st2_sm8650/T"), "v75 Genie 3B ST-2 L": nd(a.root_v75, "st2_sm8650/L"),
        "v79 llama.cpp default ST-1 D": nd(a.root_v79, "st1_sm8750/D"),
        "v79 Genie 1B ST-1 G": nd(a.root_v79, "st1_sm8750/G"), "v79 Genie 1B ST-2 A2": nd(a.root_v79, "st2_sm8750/A2"),
        "v79 Genie 1B ST-2 T": nd(a.root_v79, "st2_sm8750/T"), "v79 Genie 1B ST-2 L": nd(a.root_v79, "st2_sm8750/L"),
        "v79 Genie 1B ST-2 N1": nd(a.root_v79, "st2_sm8750/N1"),
        "v73 llama.cpp default 1B ST-1 D": nd(a.root_v73, "st1_sm8550/D"),
    }
    for name, p in runs.items():
        if os.path.exists(p + ".jsonl") and os.path.exists(p + ".temps.jsonl"):
            out["B"][name] = stress_by_temp(p)
        else:
            out["B"][name] = "missing"
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

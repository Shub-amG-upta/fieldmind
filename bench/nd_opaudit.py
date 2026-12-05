"""Task #6c (paper_nd/TASKS.md): read the #6a `test-backend-ops repeat` output into an operation map.

    python -m bench.nd_opaudit summarise results/nd/m9_opaudit_sm8650/D_a.txt [T1_a.txt ...]

Each input file is the stdout of one arm (`test-backend-ops repeat -b <NPU backend> -r N`, patch 55dac3750). Lines read:
    REPEAT <OP> <vars> runs=N differing_runs=K first_diff_run=F max_bytes_differing=B of S : identical|NONDETERMINISTIC
    REPEAT <OP> <vars> : not supported | alloc failed | alloc weights failed | compute failed at run R
Every other line is ignored. The arm name is the file name without its extension.
Pre-registration: reports/nd/m9_cause_prereg.md, amendment M9-S6c. Plant data: none (operator test shapes only).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys

DONE = re.compile(r"^REPEAT (\S+) (.*?) ?runs=(\d+) differing_runs=(\d+) first_diff_run=(-?\d+) "
                  r"max_bytes_differing=(\d+) of (\d+) : (identical|NONDETERMINISTIC)\s*$")
SKIP = re.compile(r"^REPEAT (\S+) (.*?) ?: (not supported|alloc failed|alloc weights failed|compute failed at run \d+)\s*$")


def parse(text: str) -> list[dict]:
    rows = []
    for ln in text.splitlines():
        m = DONE.match(ln)
        if m:
            op, var, runs, diff, first, nb, size, verdict = m.groups()
            rows.append({"op": op, "vars": var.strip(), "runs": int(runs), "differing_runs": int(diff),
                         "first_diff_run": int(first), "max_bytes": int(nb), "bytes": int(size),
                         "status": "nondeterministic" if verdict == "NONDETERMINISTIC" else "identical"})
            continue
        m = SKIP.match(ln)
        if m:
            op, var, why = m.groups()
            rows.append({"op": op, "vars": var.strip(),
                         "status": "not supported" if why == "not supported" else "failed", "why": why})
    return rows


def op_map(rows: list[dict]) -> dict:
    """Per operation: cases run (identical + nondeterministic), nondeterministic cases, skipped, failed, the worst case."""
    out: dict = {}
    by = collections.defaultdict(list)
    for r in rows:
        by[r["op"]].append(r)
    for op, rs in sorted(by.items()):
        nd = [r for r in rs if r["status"] == "nondeterministic"]
        ran = [r for r in rs if r["status"] in ("identical", "nondeterministic")]
        worst = max(nd, key=lambda r: (r["differing_runs"], r["max_bytes"]), default=None)
        out[op] = {"cases_run": len(ran), "nondeterministic": len(nd),
                   "not_supported": sum(r["status"] == "not supported" for r in rs),
                   "failed": sum(r["status"] == "failed" for r in rs),
                   "worst": None if worst is None else {k: worst[k] for k in ("vars", "differing_runs", "runs", "max_bytes", "bytes")}}
    return out


def summarise(arms: dict[str, list[dict]]) -> dict:
    """Per arm the operation map; across arms, the operations nondeterministic in every arm of a prefix (D_*, T1_*)."""
    maps = {a: op_map(rows) for a, rows in arms.items()}
    groups = collections.defaultdict(list)
    for a in arms:
        groups[a.split("_")[0]].append(a)
    nd_in_all = {g: sorted(set.intersection(*[{op for op, v in maps[a].items() if v["nondeterministic"]} for a in names]))
                 for g, names in groups.items()}
    nd_in_any = {g: sorted(set.union(*[{op for op, v in maps[a].items() if v["nondeterministic"]} for a in names]))
                 for g, names in groups.items()}
    return {"arms": maps, "nondeterministic_in_every_arm": nd_in_all, "nondeterministic_in_any_arm": nd_in_any,
            "cases_run": {a: sum(v["cases_run"] for v in m.values()) for a, m in maps.items()}}


def restrict(arms: dict[str, list[dict]], exclude: set | frozenset = frozenset()) -> dict[str, list[dict]]:
    """Keep only the cases (operation, variables) present in every arm (the M9-S6c rule), minus those in `exclude`
    (M9-S6c2: the new cases are the ones absent from every M9-S6c arm)."""
    key = lambda r: (r["op"], r["vars"])                                                  # noqa: E731
    common = set.intersection(*[{key(r) for r in rows} for rows in arms.values()]) if arms else set()
    keep = common - set(exclude)
    return {a: [r for r in rows if key(r) in keep] for a, rows in arms.items()}


def odd_runs(row: dict) -> int:
    """M9-S6c3: runs that differ from the majority. The harness counts runs that differ from run 1, so if run 1 itself
    is the odd one every other run is counted; min(k, runs - k) is right in both cases (two output states)."""
    k = row["differing_runs"]
    return min(k, row["runs"] - k)


def case_rates(arms: dict[str, list[dict]], prefix_d: str = "D", prefix_t: str = "T1") -> dict:
    """Per case (op and variables): odd runs and runs at default threads (arms D_*) and at 1 thread (arms T1_*), the
    one-sided Fisher exact p for "more odd runs at D", and the M9-S6c3 reading."""
    from math import comb
    acc = collections.defaultdict(lambda: {"D": [0, 0], "T1": [0, 0]})
    for arm, rows in arms.items():
        side = "D" if arm.split("_")[0] == prefix_d else "T1" if arm.split("_")[0] == prefix_t else None
        if side is None:
            continue
        for r in rows:
            if r["status"] in ("identical", "nondeterministic"):
                a = acc[f"{r['op']} {r['vars']}"][side]
                a[0] += odd_runs(r)
                a[1] += r["runs"]
    out = {}
    for case, v in sorted(acc.items()):
        (d, nd), (t, nt) = v["D"], v["T1"]
        n, k = nd + nt, d + t
        p = (sum(comb(nd, i) * comb(nt, k - i) for i in range(d, min(nd, k) + 1)) / comb(n, k)) if n and k else 1.0
        if t >= 3:
            reading = "varies at 1 thread too"
        elif t == 0 and p < 0.01:                 # at 500 runs a side: 7 or more odd runs at D
            reading = "reproducible at default threads"
        elif d <= 2:
            reading = "very rare"
        else:
            reading = "undetermined"
        out[case] = {"odd_D": d, "runs_D": nd, "odd_T1": t, "runs_T1": nt, "p_one_sided": round(p, 6), "reading": reading}
    return out


def chain_reading(rates: dict, complete: bool = True) -> dict:
    """M9-S49 (#24), per board, from case_rates over the MUL_MAT_CHAIN cases. Flags first (any case "varies at 1 thread
    too"; any odd run in an n = 4 case, the HVX-only control), then the reading: 1 "a short chain reproduces it" (a case
    with n >= 5 reads "reproducible at default threads"), 2 "not in a short chain" (0 odd runs at D over every case),
    3 "rare in a short chain" otherwise; "incomplete" if an arm did not finish."""
    from math import comb
    def rows_n(case):
        m = re.search(r"(?:^|[ ,])n=(\d+)(?:,|$)", case)
        return int(m.group(1)) if m else None
    flags = [f"varies at 1 thread too: {c}" for c, v in rates.items() if v["reading"] == "varies at 1 thread too"]
    flags += [f"odd run in the n = 4 control: {c} (D {v['odd_D']}, T1 {v['odd_T1']})"
              for c, v in rates.items() if rows_n(c) == 4 and v["odd_D"] + v["odd_T1"] > 0]
    hmx = {c: v for c, v in rates.items() if (rows_n(c) or 0) >= 5}
    d, nd = sum(v["odd_D"] for v in hmx.values()), sum(v["runs_D"] for v in hmx.values())
    t, nt = sum(v["odd_T1"] for v in hmx.values()), sum(v["runs_T1"] for v in hmx.values())
    n, k = nd + nt, d + t
    p = (sum(comb(nd, i) * comb(nt, k - i) for i in range(d, min(nd, k) + 1)) / comb(n, k)) if n and k else 1.0
    if not complete:
        reading = "incomplete"
    elif any(v["reading"] == "reproducible at default threads" for v in hmx.values()):
        reading = "1 a short chain reproduces it"
    elif sum(v["odd_D"] for v in rates.values()) == 0:
        reading = "2 not in a short chain"
    else:
        reading = "3 rare in a short chain"
    return {"flags": flags, "reading": reading, "cases": len(rates), "hmx_cases": len(hmx),
            "hmx_pooled": {"odd_D": d, "runs_D": nd, "odd_T1": t, "runs_T1": nt, "p_one_sided": round(p, 6)}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    s2 = sub.add_parser("rates", help="M9-S6c3: odd runs per case at default threads against 1 thread")
    s2.add_argument("files", nargs="+")
    s3 = sub.add_parser("chain", help="M9-S49: the per-board MUL_MAT_CHAIN reading over arms D_a T1_a T1_b D_b")
    s3.add_argument("files", nargs="+")
    s = sub.add_parser("summarise")
    s.add_argument("files", nargs="+")
    s.add_argument("--common", action="store_true", help="only the cases present in every arm")
    s.add_argument("--exclude-cases-in", nargs="+", default=None, metavar="OLD",
                   help="also drop every case seen in these earlier arm files (implies --common)")
    a = ap.parse_args(argv)
    arms = {os.path.splitext(os.path.basename(f))[0]: parse(open(f, errors="replace").read()) for f in a.files}
    if a.what == "chain":
        texts = [open(f, errors="replace").read() for f in a.files]
        complete = all(re.search(r"^GROUP_END rc=0\s*$", t, re.M) for t in texts)
        print(json.dumps(chain_reading(case_rates(arms), complete), indent=1))
        return 0
    if a.what == "rates":
        print(json.dumps(case_rates(arms), indent=1))
        return 0
    if a.common or a.exclude_cases_in:
        old = {(r["op"], r["vars"]) for f in (a.exclude_cases_in or []) for r in parse(open(f, errors="replace").read())}
        arms = restrict(arms, old)
    print(json.dumps(summarise(arms), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    s = sub.add_parser("summarise")
    s.add_argument("files", nargs="+")
    a = ap.parse_args(argv)
    arms = {os.path.splitext(os.path.basename(f))[0]: parse(open(f, errors="replace").read()) for f in a.files}
    print(json.dumps(summarise(arms), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

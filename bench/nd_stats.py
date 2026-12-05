"""#53 statistics redo: for every per-call results file (token records), the odd-call rate with a Wilson 95 % interval,
an exact one-sided 95 % upper bound when the count is zero, and a prompt-clustered bootstrap interval (calls of the same
prompt are not independent), plus prompts varying.

    python -m bench.nd_stats scan results/nd --out reports/nd/stats_redo.csv
    python -m bench.nd_stats one results/nd/m9_w100rate_sm8750/W100_a.jsonl

Odd call (as bench.nd_tune.odd_calls, M9-S39 / M9-39): after the first WARMUP calls of the file, a call whose full token
record differs from the most common record of the same prompt. Failed calls are left out and counted. Text only.
"""
from __future__ import annotations

import argparse
import collections
import csv
import glob
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench.nd_tune import record_hash  # noqa: E402

WARMUP = 2
Z = 1.959964                      # two-sided 95 %
BOOT = 2000                       # DESIGN: bootstrap resamples (range 1,000-10,000; affects interval noise only)
SEED = 20261117
SKIP = ("warmup", ".load.", "smoke")


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    c = (p + Z * Z / (2 * n)) / (1 + Z * Z / n)
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / (1 + Z * Z / n)
    return (0.0 if k == 0 else max(0.0, c - h), 1.0 if k == n else min(1.0, c + h))


def zero_upper(n: int) -> float:
    """Exact one-sided 95 % upper bound on the rate when 0 of n calls are odd (Clopper-Pearson): 1 - 0.05^(1/n)."""
    return 1 - 0.05 ** (1 / n) if n else math.nan


def per_prompt(rows: list[dict]) -> dict:
    """Prompt key -> list of 0/1 (odd) for the ok calls after the warm-up."""
    by = collections.defaultdict(list)
    for r in rows[WARMUP:]:
        if r.get("status") == "ok" and r.get("tokens"):
            key = (r.get("id"), r.get("length"))
            by[key].append(record_hash(r["tokens"]))
    out = {}
    for key, hs in by.items():
        top = collections.Counter(hs).most_common(1)[0][0]
        out[key] = [int(h != top) for h in hs]
    return out


def cluster_boot(groups: list[list[int]], boot: int = BOOT, seed: int = SEED) -> tuple[float, float]:
    """Percentile interval of the pooled odd rate, resampling prompts (clusters) with replacement."""
    if not groups:
        return (math.nan, math.nan)
    rng = random.Random(seed)
    rates = []
    for _ in range(boot):
        pick = [groups[rng.randrange(len(groups))] for _ in groups]
        n = sum(len(g) for g in pick)
        rates.append(sum(sum(g) for g in pick) / n if n else 0.0)
    rates.sort()
    return (rates[int(0.025 * boot)], rates[min(boot - 1, int(0.975 * boot))])


def summarise(rows: list[dict]) -> dict:
    groups = per_prompt(rows)
    g = list(groups.values())
    n = sum(len(x) for x in g)
    k = sum(sum(x) for x in g)
    lo, hi = wilson(k, n)
    clo, chi = cluster_boot(g)
    return {"calls": n, "odd": k, "rate": (k / n) if n else math.nan, "wilson_lo": lo, "wilson_hi": hi,
            "zero_upper95": zero_upper(n) if k == 0 else math.nan, "cluster_lo": clo, "cluster_hi": chi,
            "prompts": len(g), "prompts_varying": sum(1 for x in g if sum(x) > 0),
            "failed": sum(1 for r in rows if r.get("status") != "ok")}


def scan(root: str) -> list[dict]:
    out = []
    for path in sorted(glob.glob(os.path.join(root, "**", "*.jsonl"), recursive=True)):
        if any(s in os.path.basename(path) for s in SKIP):
            continue
        try:
            rows = [json.loads(ln) for ln in open(path) if ln.strip()]
        except (OSError, ValueError):
            continue
        if not rows or "tokens" not in rows[0] or "id" not in rows[0]:
            continue
        s = summarise(rows)
        if s["calls"] == 0:
            continue
        out.append({"file": os.path.relpath(path, root), **s})
    return out


def wider(row: dict) -> tuple[float, float]:
    """The interval to quote (#53): the wider of Wilson and the prompt-clustered bootstrap, which can be too narrow
    with ~20 prompts."""
    lo = min(float(row["wilson_lo"]), float(row["cluster_lo"]))
    hi = max(float(row["wilson_hi"]), float(row["cluster_hi"]))
    return lo, hi


def appendix(csv_path: str, index_path: str) -> str:
    """One markdown table per registered run whose results folder carries a report of the same name in INDEX.md."""
    rows = list(csv.DictReader(open(csv_path)))
    index = {ln.split("|")[1].strip(): ln.split("|")[2].strip() for ln in open(index_path)
             if ln.startswith("| ") and ln.count("|") >= 4}
    by = collections.defaultdict(list)
    for r in rows:
        folder = r["file"].split("/")[0]
        if folder in index:
            by[folder].append(r)
    pct = lambda x: f"{100 * x:.2f} %" if x < 0.1 else f"{100 * x:.1f} %"  # noqa: E731
    out = []
    for folder in sorted(by):
        out.append(f"### {folder}\n\n{index[folder][:220]}\n")
        out.append("| arm | calls | odd | 95 % interval (wider of Wilson / prompt-clustered) | zero-count upper bound | prompts varying |")
        out.append("|---|---|---|---|---|---|")
        for r in sorted(by[folder], key=lambda r: r["file"]):
            lo, hi = wider(r)
            zu = pct(float(r["zero_upper95"])) if r["odd"] == "0" else "–"
            out.append(f"| {r['file'].split('/', 1)[1].removesuffix('.jsonl')} | {r['calls']} | {r['odd']} | "
                       f"{pct(lo)} – {pct(hi)} | {zu} | {r['prompts_varying']} / {r['prompts']} |")
        out.append("")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    s = sub.add_parser("scan")
    s.add_argument("root")
    s.add_argument("--out", required=True)
    o = sub.add_parser("one")
    o.add_argument("path")
    x = sub.add_parser("appendix", help="#53: one table per registered run (folder named like its report in INDEX.md)")
    x.add_argument("csv")
    x.add_argument("--index", default="reports/nd/INDEX.md")
    a = ap.parse_args(argv)
    if a.what == "appendix":
        print(appendix(a.csv, a.index))
        return 0
    if a.what == "one":
        print(json.dumps(summarise([json.loads(ln) for ln in open(a.path) if ln.strip()]), indent=1))
        return 0
    res = scan(a.root)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(res[0]))
        w.writeheader()
        for r in res:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})
    print(f"{len(res)} files -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

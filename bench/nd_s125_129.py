"""M9-S125 (randomised heat) and M9-S129 (restart on garbage), SM8750: assignment, the restart caller, scoring, readings.

    python -m bench.nd_s125_129 plan                                  # M9-S125's block order (seed 125): 15 C + 15 H
    python -m bench.nd_s125_129 score125 <S125.jsonl> <blocks.tsv>
    python -m bench.nd_s125_129 run129 <prompts.json> --url URL --session R --reps 25 --out R.jsonl --model <gguf>
    python -m bench.nd_s125_129 score129 N=<N.jsonl> R=<R.jsonl> [--restarts R.restarts.txt]
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import subprocess
import sys
import time
import urllib.request

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_shape_run as R  # noqa: E402
from bench import nd_stress  # noqa: E402

SEED, N_BLOCKS, BLOCK = 125, 30, 12   # DESIGN (M9-S125): 30 blocks of one pass over ST-1's 12 prompts, 15 C + 15 H
ALPHA = 0.05


def plan() -> list[str]:
    return [("C", "H")[int(i)] for i in np.random.default_rng(SEED).permutation([0] * 15 + [1] * 15)]


def odd_flags(rows: list[dict]) -> list[int | None]:
    """Per row in file order: 1 odd / 0 modal / None (set aside: the session's first 2 calls, or a failed call)."""
    keys = [nd_stress._key(r) for r in rows]
    modal = {}
    for r, k in list(zip(rows, keys))[nd_stress.SKIP:]:
        if k is not None:
            modal.setdefault(r["id"], collections.Counter())[k] += 1
    out = []
    for i, (r, k) in enumerate(zip(rows, keys)):
        out.append(None if i < nd_stress.SKIP or k is None else int(k != modal[r["id"]].most_common(1)[0][0]))
    return out


def score125(rows: list[dict], blocks: list[tuple[int, str, float | None]]) -> dict:
    from scipy.stats import fisher_exact
    rows = [r for r in rows if "id" in r]
    f = odd_flags(rows)
    per = []
    for b, kind, t0 in blocks:
        fl = [x for x in f[b * BLOCK:(b + 1) * BLOCK] if x is not None]
        per.append({"block": b, "kind": kind, "start_c": t0, "calls": len(fl), "odd": sum(fl)})
    tot = {k: (sum(p["odd"] for p in per if p["kind"] == k), sum(p["calls"] for p in per if p["kind"] == k)) for k in "CH"}
    (oh, nh), (oc, nc) = tot["H"], tot["C"]
    p = float(fisher_exact([[oh, nh - oh], [oc, nc - oc]], alternative="greater").pvalue) if nh and nc else None
    return {"blocks": per, "H": {"odd": oh, "calls": nh}, "C": {"odd": oc, "calls": nc}, "p_one_sided": p,
            "reading": None if p is None else ("heat causes it" if p < ALPHA else "no heat effect")}


def bursts(flags: list[bool]) -> list[int]:
    out, run = [], 0
    for g in flags:
        if g:
            run += 1
        elif run:
            out.append(run); run = 0
    if run:
        out.append(run)
    return out


def score129(arms: dict[str, list[dict]]) -> dict:
    from scipy.stats import fisher_exact
    res = {}
    for a, rows in arms.items():
        rows = [r for r in rows if "id" in r][nd_stress.SKIP:]
        g = [nd_stress.garbage(r) or r.get("status") != "ok" for r in rows]
        b = bursts(g)
        res[a] = {"calls": len(rows), "garbage": sum(g), "share": sum(g) / len(rows) if rows else None,
                  "bursts": len(b), "mean_burst": float(np.mean(b)) if b else 0.0}
    if "N" in res and "R" in res and res["N"]["calls"] and res["R"]["calls"]:
        n, r = res["N"], res["R"]
        p = float(fisher_exact([[r["garbage"], r["calls"] - r["garbage"]], [n["garbage"], n["calls"] - n["garbage"]]],
                               alternative="less").pvalue)
        res["p_one_sided"] = p
        res["reading"] = "a restart breaks the bursts" if p < ALPHA else "no effect of the restart"
    return res


def restart_caller(model: str, url: str, log_path: str, call=R.call, restart=None):
    """M9-S129 arm R: the normal call; after a garbage (or failed) call, restart the server before returning."""
    def _restart():
        subprocess.run([sys.executable, "-m", "bench.board", "stop"], capture_output=True)
        subprocess.run([sys.executable, "-m", "bench.board", "start", "npu", model], capture_output=True)
        for _ in range(150):
            try:
                if b"ok" in urllib.request.urlopen(f"{url}/health", timeout=2).read():
                    return True
            except Exception:  # noqa: BLE001
                pass
            time.sleep(2)
        return False
    restart = restart or _restart

    def caller(u, ids):
        res = call(u, ids)
        if nd_stress.garbage(res) or res.get("status") != "ok":
            ok = restart()
            with open(log_path, "a") as f:
                f.write(json.dumps({"t": time.strftime("%F %T"), "healthy": ok}) + "\n")
        return res
    return caller


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    sub.add_parser("plan")
    s5 = sub.add_parser("score125"); s5.add_argument("rows"); s5.add_argument("blocks")
    r9 = sub.add_parser("run129"); r9.add_argument("prompts"); r9.add_argument("--url", required=True)
    r9.add_argument("--session", required=True); r9.add_argument("--reps", type=int, required=True)
    r9.add_argument("--out", required=True); r9.add_argument("--model", required=True)
    s9 = sub.add_parser("score129"); s9.add_argument("specs", nargs="+")
    a = ap.parse_args(argv)
    if a.what == "plan":
        print(" ".join(plan()))
    elif a.what == "score125":
        blocks = []
        for line in open(a.blocks):
            b, kind, t0 = line.split()[:3]
            blocks.append((int(b), kind, None if t0 == "None" else float(t0)))
        print(json.dumps(score125([json.loads(x) for x in open(a.rows) if x.strip()], blocks), indent=1))
    elif a.what == "run129":
        caller = restart_caller(a.model, a.url, a.out.replace(".jsonl", ".restarts.txt"))
        print(nd_stress.run(json.load(open(a.prompts)), a.url, a.session, a.reps, a.out, "npu", caller=caller))
    else:
        arms = {s.split("=", 1)[0]: [json.loads(x) for x in open(s.split("=", 1)[1]) if x.strip()] for s in a.specs}
        print(json.dumps(score129(arms), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

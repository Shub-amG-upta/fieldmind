"""Task #11 (paper_nd/TASKS.md): prompt-reading speed, NPU against CPU, under our settings and under those of
Li, Qi and Chen, "When NPUs Are Not Always Faster" (arXiv 2605.27435), which report the CPU reading 1.27-1.62x faster.

    python -m bench.nd_speed run reports/data/nd_m9_first20.json --url http://127.0.0.1:8080 --lane npu --arm D_a --reps 2 --out f.jsonl
    python -m bench.nd_speed analyse results/nd/speed_sm8650/*.jsonl

One chat-completion call per prompt with max_tokens 1, temperature 0, cache_prompt false: the server's own `timings`
(prompt_n, prompt_ms) give the reading rate. Pre-registration: reports/nd/speed_2605_prereg.md. Plant data synthetic.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.request


def body(req: dict) -> dict:
    return {"messages": [{"role": "user", "content": req["prompt"]}], "max_tokens": 1, "temperature": 0.0,
            "seed": 0, "cache_prompt": False, "stream": False}


def call(url: str, req: dict, timeout_s: float = 300.0) -> dict:
    r = urllib.request.Request(f"{url}/v1/chat/completions", data=json.dumps(body(req)).encode(),
                               headers={"Content-Type": "application/json"}, method="POST")
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(r, timeout=timeout_s) as f:
            resp = json.loads(f.read())
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return {"status": "error", "error": str(e)[:300], "wall_ms": (time.perf_counter() - t0) * 1000}
    t = resp.get("timings") or {}
    if not t.get("prompt_n") or not t.get("prompt_ms"):
        return {"status": "error", "error": "no timings in the response", "wall_ms": (time.perf_counter() - t0) * 1000}
    return {"status": "ok", "prompt_n": t["prompt_n"], "prompt_ms": t["prompt_ms"],
            "prompt_tps": t["prompt_n"] / t["prompt_ms"] * 1000, "wall_ms": (time.perf_counter() - t0) * 1000}


def run(doc: dict, url: str, lane: str, arm: str, reps: int, out_path: str, caller=call) -> dict:
    counts = collections.Counter()
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "a") as f:
        for rep in range(reps):
            for req in doc["requests"]:
                res = caller(url, req)
                counts[res["status"]] += 1
                f.write(json.dumps({"id": req["id"], "lane": lane, "arm": arm, "rep": rep} | res) + "\n")
                f.flush()
    return dict(counts)


def setting(arm: str) -> str:
    """D_a -> D: the arm's setting without its pass letter."""
    return arm.split("_")[0]


def analyse(rows: list[dict]) -> dict:
    """Median reading rate per (lane, setting) over both passes; NPU / CPU ratio per setting; and the pre-registered
    reading on D against BF (reports/nd/speed_2605_prereg.md)."""
    by = collections.defaultdict(list)
    fails = collections.Counter()
    for r in rows:
        key = (r["lane"], setting(r["arm"]))
        if r.get("status") == "ok":
            by[key].append(r["prompt_tps"])
        else:
            fails[key] += 1
    med = {f"{lane}:{s}": {"median_tps": statistics.median(v), "calls": len(v), "failed": fails[(lane, s)]}
           for (lane, s), v in sorted(by.items())}
    ratio = {}
    for s in sorted({s for _, s in by}):
        n, c = by.get(("npu", s)), by.get(("cpu", s))
        ratio[s] = (statistics.median(n) / statistics.median(c)) if n and c else None
    d, bf = ratio.get("D"), ratio.get("BF")
    if d is None or bf is None:
        reading = "incomplete"
    elif bf <= 1.0 and d >= 2.0:
        reading = "setup explains the contradiction"
    elif bf <= 0.5 * d:
        reading = "setup explains part of it"
    else:
        reading = "setup does not explain it"
    return {"by_lane_setting": med, "npu_over_cpu": ratio, "reading": reading}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    r = sub.add_parser("run")
    r.add_argument("requests")
    r.add_argument("--url", required=True)
    r.add_argument("--lane", required=True, choices=["npu", "cpu"])
    r.add_argument("--arm", required=True)
    r.add_argument("--reps", type=int, default=2)
    r.add_argument("--out", required=True)
    a_ = sub.add_parser("analyse")
    a_.add_argument("rows", nargs="+")
    a = ap.parse_args(argv)
    if a.what == "run":
        print(run(json.load(open(a.requests)), a.url, a.lane, a.arm, a.reps, a.out))
        return 0
    rows = [json.loads(ln) for p in a.rows for ln in open(p) if ln.strip()]
    print(json.dumps(analyse(rows), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

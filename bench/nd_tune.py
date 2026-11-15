#!/usr/bin/env python3
"""
Load-time tuner for the HVX thread count (nondeterminism paper, plan 8.1).

    .venv/bin/python -m bench.nd_tune run --model Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf \
        --requests reports/data/nd_m9_first20.json --candidates 6,5,4,3,2,1 --out results/nd/tune_x/

For each candidate thread count, from the largest down, the tuner starts the NPU lane with
GGML_HEXAGON_NHVX=<n>, discards the first WARMUP calls (the cold-start rule, M2), then sends the
probe prompts round-robin and compares each reply's full token record (ids, log-probabilities,
top alternatives) with the first reply to the same prompt. The first difference rejects that count
at once. The first count that answers `need` calls with no difference is chosen.

Why `need` = 100 by default: zero differences in n calls bounds the per-call difference rate below
3/n at 95% confidence (the rule of three). Borderline counts in our curves differ on 1-5% of calls
(reports/nd/m9_threads_*), so 100 calls catch a 3% rate with probability 0.95.

Assumption, stated and not tested by the tuner: variation does not fall as the thread count rises
(true of every curve we measured once the first calls of a session are set aside). The tuner returns
the LARGEST count that passed, never a count above one that failed.

Board actions go through injected functions, so the logic is tested without a board
(tests/test_nd_tune.py). Host-side, stdlib only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import sys
import time

WARMUP = 2
NEED = 100


def record_hash(tokens: list[dict]) -> str:
    """A bit-level fingerprint of one reply: token ids, log-probabilities and top alternatives."""
    return hashlib.sha256(json.dumps(tokens, sort_keys=True).encode()).hexdigest()


def probe(url: str, requests: list[dict], caller, need: int = NEED, warmup: int = WARMUP,
          log=None) -> dict:
    """Send warm-up calls, then probe calls round-robin until `need` identical calls or the first
    difference. A failed call (no tokens) counts as a difference: the tuner must not accept a count
    on which the server breaks."""
    for i in range(warmup):
        res = caller(url, requests[i % len(requests)])
        if log:
            log({"phase": "warmup", "id": requests[i % len(requests)]["id"]} | res)
    first: dict = {}
    lat: list[float] = []
    calls = 0
    while calls < need:
        req = requests[calls % len(requests)]
        res = caller(url, req)
        calls += 1
        if log:
            log({"phase": "probe", "id": req["id"]} | res)
        lat.append(res.get("latency_ms") or 0.0)
        if res.get("status") != "ok" or not res.get("tokens"):
            return {"passed": False, "calls": calls, "reason": "failed call", "at_id": req["id"],
                    "median_ms": statistics.median(lat)}
        h = record_hash(res["tokens"])
        if req["id"] in first and first[req["id"]] != h:
            return {"passed": False, "calls": calls, "reason": "differs", "at_id": req["id"],
                    "median_ms": statistics.median(lat)}
        first.setdefault(req["id"], h)
    return {"passed": True, "calls": calls, "reason": None, "at_id": None,
            "median_ms": statistics.median(lat)}


def odd_calls(rows: list[dict], skip: int = WARMUP) -> dict:
    """M9-S39 / M9-39 secondary measure (reported, not gating): after the first `skip` calls, the calls whose full token
    record differs from the most common record of the same prompt. Failed calls are counted apart."""
    by: dict = {}
    failed = 0
    for i, r in enumerate(rows[skip:], start=skip):
        if r.get("status") != "ok" or not r.get("tokens"):
            failed += 1
            continue
        by.setdefault(r["id"], []).append((i, record_hash(r["tokens"])))
    odd = []
    for pid, calls in by.items():
        hashes = [h for _, h in calls]
        common = max(set(hashes), key=hashes.count)
        odd += [{"call": i, "id": pid} for i, h in calls if h != common]
    return {"calls": len(rows) - skip, "failed": failed, "odd": len(odd), "odd_calls": sorted(odd, key=lambda o: o["call"])}


def tune(candidates: list[int], start, stop, probe_fn) -> dict:
    """candidates: thread counts to try, any order (tried from the largest down).
    start(n) -> url; stop() -> None; probe_fn(url) -> probe() result."""
    tried = []
    for n in sorted(set(candidates), reverse=True):
        url = start(n)
        try:
            r = probe_fn(url)
        finally:
            stop()
        tried.append({"n": n} | r)
        if r["passed"]:
            return {"chosen": n, "tried": tried}
    return {"chosen": None, "tried": tried}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--model", required=True)
    r.add_argument("--requests", required=True)
    r.add_argument("--candidates", default="6,5,4,3,2,1")
    r.add_argument("--need", type=int, default=NEED)
    r.add_argument("--pkg", default=None, help="board package folder (default: the pinned one)")
    r.add_argument("--out", required=True)
    o = sub.add_parser("odd", help="odd calls in a validation .jsonl (M9-S39 / M9-39 secondary measure)")
    o.add_argument("rows")
    a = ap.parse_args(argv)
    if a.cmd == "odd":
        print(json.dumps(odd_calls([json.loads(ln) for ln in open(a.rows) if ln.strip()])))
        return 0

    from bench import board, nd_probs
    board.drop_pythonpath()
    reqs = json.load(open(a.requests))["requests"]
    os.makedirs(a.out, exist_ok=True)
    calls_f = open(os.path.join(a.out, "calls.jsonl"), "a")
    cur = {"n": None}

    def log(row):
        calls_f.write(json.dumps({"n": cur["n"]} | row) + "\n")
        calls_f.flush()

    def start(n):
        cur["n"] = n
        kw = {"nd_env": [f"GGML_HEXAGON_NHVX={n}"]}
        if a.pkg:
            kw["pkg"] = a.pkg
        info = board.start_lane("npu", a.model, **kw)
        up = board.wait_health(info["url"])
        if up is None:
            raise SystemExit(f"lane did not start at n={n}")
        log({"phase": "start", "started": info["started_laptop_time"], "ready_after_s": up})
        return info["url"]

    t0 = time.time()
    res = tune([int(x) for x in a.candidates.split(",")], start, board.stop_lanes,
               lambda url: probe(url, reqs, nd_probs.call, need=a.need, log=log))
    res |= {"model": a.model, "need": a.need, "wall_s": round(time.time() - t0, 1)}
    json.dump(res, open(os.path.join(a.out, "tune.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

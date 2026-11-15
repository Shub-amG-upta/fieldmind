"""Prompt-length sweep (reports/nd/m9_cause_prereg.md, amendment M9-S38): does the share of bit-identical answers change
with prompt length, from 50 to 2,500 tokens?

    python -m bench.nd_length_sweep prepare reports/data/nd_length_sources.json --url http://127.0.0.1:8080 --out ids.json
    python -m bench.nd_length_sweep run ids.json --url ... --session LA --order A --reps 5 --out LA.jsonl
    python -m bench.nd_length_sweep analyse LA.jsonl LB.jsonl

Reuses bench.nd_shape_run's call, request body and tau-b, and bench.nd_probs's measure. Sources: 6 long agent-style
prompts (FaultExplainer's TEP prompts, about 2,600 tokens), each wrapped by the server's chat template and tokenized by
the server, then cut to each length. Text only; no plant data is read.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_probs  # noqa: E402
from bench import nd_shape_run as R  # noqa: E402

# DESIGN (M9-S38): 12 lengths, roughly log-spaced from 50 to 2,500 tokens. Pass A order is this list; pass B reverses it.
LENGTHS = [700, 50, 1400, 160, 2500, 330, 75, 1000, 230, 1900, 110, 480]
TREND, FLAT = 0.40, 0.20   # DESIGN, M9-S38: |tau-b| >= 0.40 in both passes is a trend; < 0.20 in both is no trend


def prepare(doc: dict, url: str, post=R._post) -> dict:
    out = []
    for req in doc["requests"]:
        text = post(url, "/apply-template", {"messages": [{"role": "user", "content": req["prompt"]}]})["prompt"]
        ids = post(url, "/tokenize", {"content": text, "add_special": True})["tokens"]
        out.append({"source": req["id"], "n_tokens": len(ids), "ids": ids})
    short = [(s["source"], s["n_tokens"]) for s in out if s["n_tokens"] < max(LENGTHS)]
    if short:
        raise ValueError(f"sources shorter than the longest length: {short}")
    return {"sources": out}


def order(name: str) -> list[int]:
    return list(LENGTHS) if name == "A" else list(LENGTHS)[::-1]


def run(prep: dict, url: str, session: str, order_name: str, reps: int, out_path: str, model: str, build: str,
        caller=R.call) -> dict:
    counts = collections.Counter()
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "a") as f:
        for rep in range(reps):
            for T in order(order_name):
                for s in prep["sources"]:
                    res = caller(url, s["ids"][:T])
                    counts[res["status"]] += 1
                    f.write(json.dumps({"id": f"T{T}_s{s['source']}", "length": T, "lane": "npu", "model": model,
                                        "build": build, "session": session, "rep": rep} | res) + "\n")
                    f.flush()
    return dict(counts)


def analyse(rows: list[dict]) -> dict:
    rows = [nd_probs._norm_tokens(r) for r in rows]
    out = {"passes": {}}
    for sess in sorted({r["session"] for r in rows}):
        mine = sorted([r for r in rows if r["session"] == sess], key=lambda r: r.get("_order", 0))
        kept = mine[2:]                                   # the session's first 2 calls set aside (M9-17)
        shares = {}
        for T in LENGTHS:
            by = collections.defaultdict(list)
            for r in kept:
                if r["length"] == T and r["status"] == "ok" and r["tokens"]:
                    by[r["id"]].append(r)
            shares[T] = nd_probs.jitter(by)["share_bit_identical"]
        Ts = sorted(T for T in LENGTHS if shares[T] is not None)
        out["passes"][sess] = {"share_by_length": {str(T): shares[T] for T in sorted(LENGTHS)},
                               "failed_calls": sum(r["status"] != "ok" for r in mine),
                               "tau_length_share": R.tau_b([float(T) for T in Ts], [shares[T] for T in Ts])}
    taus = [p["tau_length_share"] for p in out["passes"].values()]
    if len(taus) < 2 or any(t is None for t in taus):
        out["reading"] = "incomplete"
    elif all(t >= TREND for t in taus):
        out["reading"] = "longer prompts are more repeatable"
    elif all(t <= -TREND for t in taus):
        out["reading"] = "longer prompts are less repeatable"
    elif all(abs(t) < FLAT for t in taus):
        out["reading"] = "no length trend"
    else:
        out["reading"] = "undetermined"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("requests")
    p.add_argument("--url", required=True)
    p.add_argument("--out", required=True)
    r = sub.add_parser("run")
    r.add_argument("prepared")
    r.add_argument("--url", required=True)
    r.add_argument("--session", required=True)
    r.add_argument("--order", choices=["A", "B"], required=True)
    r.add_argument("--reps", type=int, default=5)
    r.add_argument("--out", required=True)
    r.add_argument("--model", default="Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf")
    r.add_argument("--build", default="99b95488c")
    a_ = sub.add_parser("analyse")
    a_.add_argument("rows", nargs="+")
    a = ap.parse_args(argv)
    if a.what == "prepare":
        prep = prepare(json.load(open(a.requests)), a.url)
        json.dump(prep, open(a.out, "w"))
        print({s["source"]: s["n_tokens"] for s in prep["sources"]})
    elif a.what == "run":
        print(run(json.load(open(a.prepared)), a.url, a.session, a.order, a.reps, a.out, a.model, a.build))
    else:
        rows = []
        for path in a.rows:
            for i, ln in enumerate(open(path)):
                if ln.strip():
                    rows.append(json.loads(ln) | {"_order": i})
        print(json.dumps(analyse(rows), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

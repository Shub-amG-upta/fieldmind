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


def _ids(url: str, content: str, post) -> list[int]:
    text = post(url, "/apply-template", {"messages": [{"role": "user", "content": content}]})["prompt"]
    return post(url, "/tokenize", {"content": text, "add_special": True})["tokens"]


def _common(a: list, b: list) -> int:
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    return n


def content_start(url: str, post=R._post) -> int:
    """Token index where the user content starts: the common prefix of the template around two different contents."""
    return _common(_ids(url, "alpha", post), _ids(url, "omega", post))


def prepare(doc: dict, url: str, post=R._post, distinct_within: int | None = None) -> dict:
    out = []
    for req in doc["requests"]:
        ids = _ids(url, req["prompt"], post)
        out.append({"source": req["id"], "n_tokens": len(ids), "ids": ids})
    short = [(s["source"], s["n_tokens"]) for s in out if s["n_tokens"] < max(LENGTHS)]
    if short:
        raise ValueError(f"sources shorter than the longest length: {short}")
    res = {"sources": out}
    if distinct_within is not None:
        # M9-46: every pair of sources must first differ within `distinct_within` tokens of the user content's start
        c0 = content_start(url, post)
        worst = max(_common(a["ids"], b["ids"]) - c0 for k, a in enumerate(out) for b in out[k + 1:])
        if worst >= distinct_within:
            raise ValueError(f"a pair of sources shares {worst} tokens after the content start (limit {distinct_within})")
        res["content_start"], res["max_shared_after_content_start"] = c0, worst
    return res


def order(name: str, lengths: list[int] | None = None) -> list[int]:
    ls = list(lengths or LENGTHS)        # M9-S116: an explicit length list; default the M9-S38 list
    return ls if name == "A" else ls[::-1]


def run(prep: dict, url: str, session: str, order_name: str, reps: int, out_path: str, model: str, build: str,
        caller=R.call, lengths: list[int] | None = None) -> dict:
    counts = collections.Counter()
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "a") as f:
        for rep in range(reps):
            for T in order(order_name, lengths):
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


# M9-S50 (#32): does the wait hold on long prompts on v75? Long = the lengths of 700 tokens or more (700, 1000, 1400,
# 1900, 2500: 5 lengths x 6 sources = 30 cells per pass). A cell varies when its kept calls (the session's first 2 set
# aside, as in analyse) have more than one full token record. MIN_VARY = 5 cells, one sixth of a pass.
LONG = 700
MIN_VARY = 5


def varying_cells(rows: list[dict], min_len: int = LONG) -> dict:
    """Per session: cells (length >= min_len, source) whose kept ok calls have more than one token record."""
    from bench.nd_tune import record_hash
    out = {}
    for sess in sorted({r["session"] for r in rows}):
        mine = sorted([r for r in rows if r["session"] == sess], key=lambda r: r.get("_order", 0))[2:]
        seq = collections.defaultdict(list)                    # each cell's records in call order
        for r in mine:
            if r["length"] >= min_len and r["status"] == "ok" and r.get("tokens"):
                seq[r["id"]].append(record_hash(r["tokens"]))
        var = [v for v in seq.values() if len(set(v)) > 1]
        # M9-S57 secondary: only the cell's first kept call differs, all later calls agree
        first_only = sum(1 for v in var if len(set(v[1:])) == 1)          # varies, and every later call agrees
        out[sess] = {"cells": len(seq), "varying": len(var), "first_only": first_only,
                     "failed_calls": sum(r["status"] != "ok" for r in mine)}
    return out


def wait_long_reading(d_varying: list[int], w_varying: list[int]) -> str:
    """M9-S50 reading for one wait setting, from the varying long cells of each pass (D: the default arm)."""
    if len(d_varying) < 2 or len(w_varying) < 2:
        return "incomplete"
    if max(d_varying) < MIN_VARY:
        return "uninformative (the default does not vary on long prompts)"
    if all(v == 0 for v in w_varying):
        return "the wait holds on long prompts"
    if all(v >= MIN_VARY for v in w_varying):
        return "the wait does not hold on long prompts"
    return "partial"


def fix_long_reading(all_varying: list[int], long_varying: list[int]) -> str:
    """M9-S53 reading for one model at the safe thread count, from its two passes: varying cells over all 72 cells and
    over the 30 long cells (>= 700 tokens) of each pass."""
    if len(all_varying) < 2 or len(long_varying) < 2:
        return "incomplete"
    if all(v == 0 for v in all_varying):
        return "the safe thread count holds on long prompts"
    if all(v >= MIN_VARY for v in long_varying):
        return "the safe thread count does not hold on long prompts"
    return "partial"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("requests")
    p.add_argument("--url", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--distinct-within", type=int, default=None,
                   help="M9-46: refuse sources whose pairs share this many tokens or more after the content start")
    r = sub.add_parser("run")
    r.add_argument("prepared")
    r.add_argument("--url", required=True)
    r.add_argument("--session", required=True)
    r.add_argument("--order", choices=["A", "B"], required=True)
    r.add_argument("--reps", type=int, default=5)
    r.add_argument("--out", required=True)
    r.add_argument("--model", default="Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf")
    r.add_argument("--build", default="99b95488c")
    r.add_argument("--lengths", default=None, help="M9-S116: comma-separated lengths in pass-A order (default: LENGTHS)")
    a_ = sub.add_parser("analyse")
    a_.add_argument("rows", nargs="+")
    f_ = sub.add_parser("fixlong", help="M9-S53: per model (one file per pass), varying cells and the reading")
    f_.add_argument("rows", nargs="+", help="pass files named <pass>_<model>.jsonl, e.g. LA_Qwen3-0.6B.jsonl")
    w_ = sub.add_parser("waitlong", help="M9-S50: varying long cells per arm and the reading per wait setting")
    w_.add_argument("rows", nargs="+", help="arm files named <setting>_<pass>.jsonl, setting D, W80 or W100")
    a = ap.parse_args(argv)
    if a.what == "prepare":
        prep = prepare(json.load(open(a.requests)), a.url, distinct_within=a.distinct_within)
        json.dump(prep, open(a.out, "w"))
        print({s["source"]: s["n_tokens"] for s in prep["sources"]},
              {k: prep[k] for k in ("content_start", "max_shared_after_content_start") if k in prep})
    elif a.what == "run":
        ls = [int(x) for x in a.lengths.split(",")] if a.lengths else None
        print(run(json.load(open(a.prepared)), a.url, a.session, a.order, a.reps, a.out, a.model, a.build, lengths=ls))
    elif a.what == "fixlong":
        per = {}
        for path in a.rows:
            rows = [json.loads(ln) | {"_order": i} for i, ln in enumerate(open(path)) if ln.strip()]
            model = os.path.basename(path)[:-len(".jsonl")].split("_", 1)[1]
            for sess, v in varying_cells(rows, min_len=0).items():
                lv = varying_cells(rows)[sess]
                per.setdefault(model, []).append({"session": sess, "cells": v["cells"], "varying": v["varying"],
                                                  "first_only": v["first_only"], "long_first_only": lv["first_only"],
                                                  "long_cells": lv["cells"], "long_varying": lv["varying"],
                                                  "failed_calls": v["failed_calls"]})
        res = {"models": per, "readings": {m: fix_long_reading([p["varying"] for p in v], [p["long_varying"] for p in v])
                                           for m, v in per.items()}}
        res["holds"] = sum(r == "the safe thread count holds on long prompts" for r in res["readings"].values())
        print(json.dumps(res, indent=1))
    elif a.what == "waitlong":
        per = {}
        for path in a.rows:
            rows = [json.loads(ln) | {"_order": i} for i, ln in enumerate(open(path)) if ln.strip()]
            setting = os.path.basename(path).split("_")[0]
            for sess, v in varying_cells(rows).items():
                per.setdefault(setting, []).append(v | {"session": sess})
        d = [v["varying"] for v in per.get("D", [])]
        res = {"arms": per, "readings": {w: wait_long_reading(d, [v["varying"] for v in per[w]])
                                         for w in sorted(per) if w != "D"}}
        print(json.dumps(res, indent=1))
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

"""Task #3 part 2: prompts of chosen token lengths, to test the shape predictor prospectively.

    python -m bench.nd_shape_run prepare reports/data/nd_m9_first20.json --url http://127.0.0.1:8080 --out ids.json
    python -m bench.nd_shape_run run ids.json --url ... --session SA --order A --reps 5 --out SA.jsonl [--model --build]
    python -m bench.nd_shape_run analyse SA.jsonl SB.jsonl

prepare: the first N_SOURCES prompts, each wrapped by the server's own chat template (/apply-template) and tokenized
by the server (/tokenize, add_special) - the token ids the chat endpoint would read.
run: for each length T (in pass order A or its reverse B) and each source, one /completion call with the first T
token ids, temperature 0, seed 0, no prompt cache, N_PREDICT tokens, the top-20 log-probabilities; rows in
bench.nd_probs's format (request id "T<len>_s<source>").
analyse: per pass and length, nd_probs's bit-identical share (the session's first 2 calls set aside, as M9-17), and
Kendall tau-b between the predicted lead (shape3_prereg.md) and that share. Plant data: none (agent prompts only).
"""
from __future__ import annotations

import argparse
import collections
import itertools
import json
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_probs  # noqa: E402

# CITED: the chat endpoint's own token counts for these sources (lane logs of results/nd/m9_threads_sm8750,
# "task.n_tokens"); prepare refuses a tokenization that differs, so the cut prompts are the chat endpoint's tokens.
EXPECTED_TOKENS = {0: 722, 1: 733, 2: 726, 3: 737}
N_SOURCES = 4      # DESIGN (range 2-8): sources per length; 4 x 5 reps = 20 calls per length per pass
N_PREDICT = 16     # DESIGN (range 8-32): answer tokens per call; affects positions per request only
# PREDICTED lead per length (Llama 3.2 3B Q4_0, 5 HVX threads), from bench.nd_shape at 4521d53; fixed in
# reports/nd/shape3_prereg.md before any call. Pass A order is this list's order; pass B is its reverse.
LENGTHS = {155: 3, 196: 50, 85: 23, 175: 26, 115: 3, 135: 35, 205: 38, 75: 3, 145: 19, 185: 14, 124: 39,
           215: 26, 105: 19, 165: 38}


def _post(url: str, path: str, payload: dict, timeout: float = 120.0) -> dict:
    r = urllib.request.Request(f"{url}{path}", data=json.dumps(payload).encode(),
                               headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(r, timeout=timeout) as f:
        return json.loads(f.read())


def prepare(doc: dict, url: str, post=_post, expected: dict | None = None) -> dict:
    out = []
    for req in doc["requests"][:N_SOURCES]:
        text = post(url, "/apply-template", {"messages": [{"role": "user", "content": req["prompt"]}]})["prompt"]
        ids = post(url, "/tokenize", {"content": text, "add_special": True})["tokens"]
        out.append({"source": req["id"], "n_tokens": len(ids), "ids": ids})
    expected = EXPECTED_TOKENS if expected is None else expected
    bad = [(s["source"], s["n_tokens"], expected.get(s["source"])) for s in out
           if expected and s["n_tokens"] != expected.get(s["source"])]
    if bad:
        raise ValueError(f"token counts differ from the chat endpoint's (source, got, expected): {bad}")
    short = [s["source"] for s in out if s["n_tokens"] < max(LENGTHS)]
    if short:
        raise ValueError(f"sources shorter than the longest length: {short}")
    return {"sources": out}


def body(ids: list[int]) -> dict:
    return {"prompt": ids, "n_predict": N_PREDICT, "temperature": 0.0, "seed": 0, "cache_prompt": False,
            "stream": False, "n_probs": nd_probs.TOP_K}


def tokens_of(resp: dict) -> list[dict]:
    return [{"id": t["id"], "logprob": t["logprob"], "top": {a["id"]: a["logprob"] for a in t.get("top_logprobs", [])}}
            for t in resp.get("completion_probabilities") or []]


def call(url: str, ids: list[int], post=_post) -> dict:
    t0 = time.perf_counter()
    try:
        resp = post(url, "/completion", body(ids))
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return {"status": "error", "error": str(e)[:300], "tokens": [], "latency_ms": (time.perf_counter() - t0) * 1000}
    return {"status": "ok", "reply": resp.get("content"), "tokens": tokens_of(resp),
            "prompt_n": (resp.get("timings") or {}).get("prompt_n"), "latency_ms": (time.perf_counter() - t0) * 1000}


def order(name: str) -> list[int]:
    a = list(LENGTHS)
    return a if name == "A" else a[::-1]


def run(prep: dict, url: str, session: str, order_name: str, reps: int, out_path: str, model: str, build: str,
        caller=call) -> dict:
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


def tau_b(x: list[float], y: list[float]) -> float | None:
    c = d = tx = ty = 0
    for i, j in itertools.combinations(range(len(x)), 2):
        a, b = x[i] - x[j], y[i] - y[j]
        c += a * b > 0
        d += a * b < 0
        tx += a != 0
        ty += b != 0
    return (c - d) / (tx * ty) ** 0.5 if tx and ty else None


SUPPORT_TAU = 0.40   # DESIGN, shape3_prereg.md: tau-b >= this in both passes reads "supported"
MIN_VARYING = 3      # DESIGN, shape3_prereg.md: at least this many lengths below 0.99 in each pass, else uninformative


def analyse(rows: list[dict]) -> dict:
    rows = [nd_probs._norm_tokens(r) for r in rows]
    out = {"passes": {}}
    for sess in sorted({r["session"] for r in rows}):
        mine = sorted([r for r in rows if r["session"] == sess], key=lambda r: r.get("_order", 0))
        kept = mine[2:]                                   # the session's first 2 calls set aside (M9-17)
        shares, failed = {}, sum(r["status"] != "ok" for r in mine)
        for T in LENGTHS:
            by = collections.defaultdict(list)
            for r in kept:
                if r["length"] == T and r["status"] == "ok" and r["tokens"]:
                    by[r["id"]].append(r)
            shares[T] = nd_probs.jitter(by)["share_bit_identical"]
        Ts = [T for T in LENGTHS if shares[T] is not None]
        out["passes"][sess] = {
            "share_by_length": {str(T): shares[T] for T in LENGTHS}, "failed_calls": failed,
            "lengths_below_0.99": sum(shares[T] < 0.99 for T in Ts),
            "tau_lead_share": tau_b([LENGTHS[T] for T in Ts], [shares[T] for T in Ts]),
            "tau_length_share": tau_b([float(T) for T in Ts], [shares[T] for T in Ts])}
    p = list(out["passes"].values())
    if len(p) < 2:
        out["reading"] = "incomplete"
    elif any(x["lengths_below_0.99"] < MIN_VARYING for x in p):
        out["reading"] = "uninformative"
    elif all(x["tau_lead_share"] is not None and x["tau_lead_share"] >= SUPPORT_TAU for x in p):
        out["reading"] = "supported"
    elif all(x["tau_lead_share"] is not None and x["tau_lead_share"] <= 0 for x in p):
        out["reading"] = "contradicted"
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

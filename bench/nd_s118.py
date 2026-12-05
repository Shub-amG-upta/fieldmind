"""M9-S118 (pre-registered): llama.cpp's Hexagon NPU lane with Gemma 3 1B on M9-S117's exact LiteRT prompts and tiers.

M9-S117 ran LiteRT-LM (Gemma 3 1B, the only chat model Google publishes as a Qualcomm NPU build) under three tiers. On the
SM8650 llama.cpp never changed Gemma's replies either (m1b), so a LiteRT zero alone does not separate the backends. This runs
the same model on llama.cpp under the same tiers, so each tier gives a matched pair: same chip, prompts, answer length.

    python -m bench.nd_s118 run <requests.json> --url URL --session S --reps R --n-predict N --out rows.jsonl
    python -m bench.nd_s118 contrast <llama result.json> <litert result.json>      # per-tier matched readings
    python -m bench.nd_s118 probs <rows.jsonl> ...                                 # secondary: probability level

The prompt goes to /completion as raw text (no chat template), greedy, a fresh slot state per call (cache_prompt false),
as the LiteRT runner sends it (no template, greedy, a fresh session). Rows carry tokens = [{"text": reply, "score": null}],
the LiteRT runner's record, so bench.nd_litert / bench.nd_litert_s117 score both backends with the same code. The token
log-probabilities llama.cpp also returns are kept in "logprobs" for the secondary probability-level count only.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_stats  # noqa: E402

# DESIGN (M9-S118): the four matched readings per tier, llama.cpp first, LiteRT second.
READINGS = {("varies", "holds"): "contrast: llama.cpp varies, LiteRT holds",
            ("holds", "holds"): "no contrast: both hold",
            ("varies", "varies"): "both vary",
            ("holds", "varies"): "reverse: LiteRT varies, llama.cpp holds"}


def body(prompt: str, n_predict: int) -> dict:
    return {"prompt": prompt, "n_predict": n_predict, "temperature": 0.0, "top_k": 1, "seed": 0,
            "cache_prompt": False, "n_probs": 1, "stream": False}


def call(url: str, prompt: str, n_predict: int, timeout_s: float = 300.0) -> dict:
    """One /completion call -> {status, reply, logprobs, decode, prefill, latency_ms, error}."""
    t0 = time.perf_counter()
    req = urllib.request.Request(f"{url.rstrip('/')}/completion", data=json.dumps(body(prompt, n_predict)).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as r:
            d = json.loads(r.read().decode())
    except Exception as e:  # noqa: BLE001 - every failure is a failed call, logged with its text
        return {"status": "error", "reply": "", "logprobs": None, "decode": None, "prefill": None,
                "latency_ms": (time.perf_counter() - t0) * 1000, "error": repr(e)[:300]}
    probs = d.get("completion_probabilities") or []
    tm = d.get("timings") or {}
    return {"status": "ok", "reply": d.get("content") or "",
            "logprobs": [[p.get("id"), p.get("logprob")] for p in probs] or None,
            "decode": tm.get("predicted_n"), "prefill": tm.get("prompt_n"),
            "latency_ms": (time.perf_counter() - t0) * 1000, "error": None}


HUNG = 3   # CLI exit code when the hang guard stopped the run (M9-S118 note 1)


def run(doc: dict, url: str, session: str, reps: int, n_predict: int, out: str, temps=None,
        skip: int = 0, stop_after_fails: int | None = None) -> dict:
    """Rep-major round robin over the requests (bench.nd_litert.calls' order); one row per call, appended.
    M9-S118 note 1: `skip` resumes after the first `skip` planned calls (each planned call is attempted once);
    `stop_after_fails` stops after that many failed calls in a row (a hung lane) and reports hung = True."""
    counts = collections.Counter()
    k, streak = 0, 0
    with open(out, "a") as f:
        for rep in range(reps):
            for i, r in enumerate(doc["requests"]):
                k += 1
                if k <= skip:
                    continue
                c = call(url, r["prompt"], n_predict)
                counts[c["status"]] += 1
                streak = streak + 1 if c["status"] != "ok" else 0
                row = {"id": str(r["id"]), "rep": rep, "session": session, "status": c["status"], "reply": c["reply"],
                       "tokens": [{"text": c["reply"], "score": None}] if c["status"] == "ok" else [],
                       "logprobs": c["logprobs"], "decode": c["decode"], "prefill": c["prefill"],
                       "latency_ms": round(c["latency_ms"], 1), "error": c["error"], "backend": "llama.cpp-npu"}
                if temps and i == 0:
                    row["chip"] = temps()
                f.write(json.dumps(row) + "\n")
                f.flush()
                if stop_after_fails and streak >= stop_after_fails:
                    return dict(counts) | {"hung": True, "attempted_through": k}
    return dict(counts) | {"hung": False, "attempted_through": k}


def probs(rows: list[dict]) -> dict:
    """Secondary (llama.cpp only): prompts whose generated ids + log-probabilities differ, first WARMUP calls aside."""
    seqs = collections.defaultdict(set)
    for r in rows[nd_stats.WARMUP:]:
        if r.get("status") == "ok" and r.get("logprobs") is not None:
            seqs[r["id"]].add(json.dumps(r["logprobs"]))
    return {"prompts": len(seqs), "prompts_probs_varying": sum(len(v) > 1 for v in seqs.values())}


def contrast(llama: dict, litert: dict) -> dict:
    """Per tier: the matched reading from the two bench.nd_litert_s117 results (a failing-only tier counts as holds for
    text, with its failures named)."""
    out = {}
    for t in ("LITE", "MEDIUM", "VERY_HARD"):
        a, b = llama["tiers"].get(t), litert["tiers"].get(t)
        if not a or not b:
            out[t] = "not both run"
            continue
        ra, rb = a["reading"], b["reading"]
        key = ("varies" if ra == "varies" else "holds", "varies" if rb == "varies" else "holds")
        s = READINGS[key]
        fails = [n for n, r in (("llama.cpp", ra), ("LiteRT", rb)) if r == "fails"]
        out[t] = s + (f" (failed calls: {', '.join(fails)})" if fails else "")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    r = sub.add_parser("run")
    r.add_argument("requests"); r.add_argument("--url", required=True); r.add_argument("--session", required=True)
    r.add_argument("--reps", type=int, required=True); r.add_argument("--n-predict", type=int, required=True)
    r.add_argument("--out", required=True); r.add_argument("--no-temps", action="store_true")
    r.add_argument("--skip", type=int, default=0); r.add_argument("--stop-after-fails", type=int, default=None)
    c = sub.add_parser("contrast"); c.add_argument("llama"); c.add_argument("litert")
    p = sub.add_parser("probs"); p.add_argument("rows", nargs="+")
    a = ap.parse_args(argv)
    if a.what == "run":
        temps = None
        if not a.no_temps:
            from bench import board
            temps = board.chip_temperature
        res = run(json.load(open(a.requests)), a.url, a.session, a.reps, a.n_predict, a.out, temps,
                  skip=a.skip, stop_after_fails=a.stop_after_fails)
        print(json.dumps(res))
        return HUNG if res["hung"] else 0
    elif a.what == "contrast":
        print(json.dumps(contrast(json.load(open(a.llama)), json.load(open(a.litert))), indent=1))
    else:
        print(json.dumps({f: probs([json.loads(x) for x in open(f)]) for f in a.rows}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

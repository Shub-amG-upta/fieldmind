#!/usr/bin/env python3
"""
Near-ties at the first differing token (nondeterminism paper, module 4).

    # 1. the bench.nd_repeat request file, sent with per-token probabilities
    .venv/bin/python -m bench.nd_probs run reports/data/nd_requests.json --url http://localhost:8080 \
        --lane npu --model <gguf> --build 99b95488c --session s1 --reps 5 --out results/nd/m4_probs/npu_s1.jsonl
    # 2. margins where replies part, against margins everywhere else
    .venv/bin/python -m bench.nd_probs analyse results/nd/m4_probs/npu_s*.jsonl

Request: exactly the bench.nd_repeat body (chat endpoint, prompt, cap, temperature 0, seed 0,
cache_prompt false, stream false, grammar) plus "logprobs": true, "top_logprobs": TOP_K.

At the pinned build (99b95488c) the server reads "logprobs"/"top_logprobs" into n_probs
(tools/server/server-common.cpp) and, unless post_sampling_probs is set, reports the RAW
model probabilities from the logits, before grammar and sampler
(server-context.cpp populate_token_probs, the post_sampling=false branch), under
choices[0].logprobs.content[i] = {id, token, logprob, top_logprobs: [{id, token, logprob}]}
(server-task.cpp probs_vector_to_json). Asking for probabilities takes a different server
path (need_pre_sample_logits), so a run with them on is checked against m1's reply rate
before its margins are read (see analyse: `pairs_differ`).

Margins, in nats:
  * split margin: at the first token where two replies to the same request differ, both chosen
    tokens are allowed by the grammar; in each call, |logprob(token A) - logprob(token B)| when
    both are in that call's top-k. This is the gap the two runs fell on either side of.
  * baseline margin: at every position of every reply, logprob(chosen) - logprob(best other raw
    token). The best other raw token may be one the grammar forbids, so this is a LOWER bound on
    the allowed margin there.
Host-side tooling, stdlib only.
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

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# DESIGN (range 5-20): enough alternatives that both tokens at a split are usually listed;
# 20 is the server's default when top_logprobs is absent. Affects how many splits can be read.
TOP_K = 20
THRESHOLDS = (0.01, 0.1, 1.0)   # DESIGN: report bands, nothing is tuned on them

# 3.3 (Shubham, 2026-11-19): the Llama 3 chat template writes "Today Date: <server date>" into every
# prompt, and the boards' clocks roll over and reset on reboot (reports/nd/review_recheck_2026-11-19.md,
# section 2). Set ND_DATE_STRING (e.g. "26 Jul 2024", the template's own fallback) to pin the date through
# the request's chat_template_kwargs. Off when unset, so older runs and running drivers are unchanged.
# Whether the pinned build honours it must be checked on the board before a registration relies on it.
DATE_ENV = "ND_DATE_STRING"


def date_string() -> str | None:
    v = os.environ.get(DATE_ENV, "").strip()
    return v or None


def body(req: dict, top_k: int = TOP_K) -> dict:
    # 7.5 (M9-S94): a request may carry its own "messages" (a multi-turn chat); otherwise one user message, as before
    msgs = req.get("messages") or [{"role": "user", "content": req["prompt"]}]
    b = {"messages": msgs, "max_tokens": req["max_tokens"],
         "temperature": 0.0, "seed": 0, "cache_prompt": False, "stream": False,
         "logprobs": True, "top_logprobs": top_k}
    if req.get("grammar") is not None:
        b["grammar"] = req["grammar"]
    ds = date_string()
    if ds:
        b["chat_template_kwargs"] = {"date_string": ds}
    smp = sampling()
    if smp:
        b["temperature"], b["seed"] = smp
    # M9-S229: a request may carry its own decoding settings ({"temperature", "seed", "top_k", "top_p", "min_p"}); they
    # override the defaults and ND_SAMPLING for that request only. Requests without the key are unchanged.
    for k, v in (req.get("sampling") or {}).items():
        if k not in ("temperature", "seed", "top_k", "top_p", "min_p"):
            raise SystemExit(f"request {req.get('id')}: unknown sampling key {k!r}")
        b[k] = v
    if cache_prompt():
        b["cache_prompt"] = True
    return b


# 7.4 (G, 20 Nov, M9-S104): ND_CACHE_PROMPT=1 sets "cache_prompt": true on every request, so the server reuses the slot's KV
# for the prompt prefix it shares with the previous call (the slot cache; --cache-ram 0 stays). Off by default; only "1" turns it on.
CACHE_ENV = "ND_CACHE_PROMPT"


# 2.7 (G, 21 Nov, M9-S111): ND_ERASE_SLOT=1 erases slot 0's KV after every call (POST /slots/0?action=erase; the server must run
# with --slot-save-path). Off by default; only "1" turns it on. The row records whether the erase succeeded.
ERASE_ENV = "ND_ERASE_SLOT"


def erase_slot() -> bool:
    v = os.environ.get(ERASE_ENV, "").strip()
    if v not in ("", "0", "1"):
        raise SystemExit(f"{ERASE_ENV}={v!r}: only 0 or 1")
    return v == "1"


def erase(url: str, timeout_s: float = 30.0) -> bool:
    r = urllib.request.Request(url.rstrip("/") + "/slots/0?action=erase", data=b"{}",
                               headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(r, timeout=timeout_s) as f:
            return f.status == 200
    except Exception:
        return False


def cache_prompt() -> bool:
    v = os.environ.get(CACHE_ENV, "").strip()
    if v not in ("", "0", "1"):
        raise SystemExit(f"{CACHE_ENV}={v!r}: only 0 or 1")
    return v == "1"


# 7.2 (G, 20 Nov): ND_SAMPLING="<temperature>,<seed>" (e.g. "0.8,42") turns on seeded sampling for every request: the same
# temperature and the same fixed seed on every call, so identical logits give identical replies. Off by default (greedy).
SAMPLING_ENV = "ND_SAMPLING"


def sampling() -> tuple[float, int] | None:
    v = os.environ.get(SAMPLING_ENV, "").strip()
    if not v:
        return None
    t, s = v.split(",")
    t, s = float(t), int(s)
    if not (0.0 < t <= 2.0 and 0 <= s < 2**31):
        raise SystemExit(f"{SAMPLING_ENV}={v!r}: temperature must be in (0, 2], seed in [0, 2^31)")
    return t, s


def tokens_of(resp: dict) -> list[dict]:
    """[{id, logprob, top: {id: logprob}}] from a chat completion with logprobs."""
    content = ((resp.get("choices") or [{}])[0].get("logprobs") or {}).get("content") or []
    return [{"id": t["id"], "logprob": t["logprob"],
             "top": {a["id"]: a["logprob"] for a in t.get("top_logprobs", [])}} for t in content]


def call(url: str, req: dict, timeout_s: float = 120.0) -> dict:
    data = json.dumps(body(req)).encode()
    r = urllib.request.Request(f"{url}/v1/chat/completions", data=data,
                               headers={"Content-Type": "application/json"}, method="POST")
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(r, timeout=timeout_s) as f:
            resp = json.loads(f.read())
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return {"status": "error", "error": str(e)[:300], "reply": None, "tokens": [],
                "latency_ms": (time.perf_counter() - t0) * 1000}
    msg = (resp.get("choices") or [{}])[0].get("message") or {}
    return {"status": "ok", "reply": msg.get("content"), "tokens": tokens_of(resp),
            "latency_ms": (time.perf_counter() - t0) * 1000}


def run(doc: dict, url: str, lane: str, model: str, build: str, session: str, reps: int,
        out_path: str, caller=call) -> dict:
    counts = collections.Counter()
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "a") as f:
        for rep in range(reps):
            for req in doc["requests"]:
                res = caller(url, req)
                counts[res["status"]] += 1
                if erase_slot():
                    res = res | {"slot_erased": erase(url)}
                row = {"id": req["id"], "lane": lane, "model": model, "build": build,
                       "session": session, "rep": rep}
                if date_string():
                    row["date_string"] = date_string()
                f.write(json.dumps(row | res) + "\n")
                f.flush()
    return dict(counts)


def first_split(a: list[dict], b: list[dict]) -> int | None:
    """Index of the first token where two token sequences differ (None if identical)."""
    for i, (x, y) in enumerate(zip(a, b)):
        if x["id"] != y["id"]:
            return i
    return None if len(a) == len(b) else min(len(a), len(b))


def baseline_margin(tok: dict) -> float | None:
    others = [lp for i, lp in tok["top"].items() if i != tok["id"]]
    return tok["logprob"] - max(others) if others else None


def _norm_tokens(row: dict) -> dict:
    """Saved rows went through JSON, which turns the int keys of `top` into strings; the
    chosen `id` stays an int. Compare like with like."""
    return row | {"tokens": [t | {"id": int(t["id"]), "top": {int(k): v for k, v in t["top"].items()}}
                             for t in row.get("tokens") or []]}


# DESIGN: a call is "far off" when its first token's logprob is more than this many nats from the
# median over that request's calls. m4 Llama NPU s1: jitter spreads have median 0.010 and p90 0.052
# nats, and the far-off calls sat 5-14 nats out, so 1 nat separates them (range 1-3: the count is unchanged
# over it in all three m4 probes, reports/nd/m4_probs.md; affects the count only).
FAR_OFF_NATS = 1.0


def jitter(by: dict) -> dict:
    """Per request, the positions where every call has produced the same tokens so far: spread
    (max - min) of the chosen token's logprob across the calls. Bit-identical numerics give 0."""
    spreads = []
    null_positions = 0
    for runs in by.values():
        seqs = [r["tokens"] for r in runs]
        if len(seqs) < 2:
            continue
        for k in range(min(len(s) for s in seqs)):
            if len({s[k]["id"] for s in seqs}) > 1:
                break
            lps = [s[k]["logprob"] for s in seqs]
            if any(lp is None for lp in lps):
                # M9-46: the server writes a NaN logprob as null ("@" garbage, token 31); such a position has no
                # measurable spread, so it is skipped and counted (no earlier run reached this line: it raised)
                null_positions += 1
                continue
            spreads.append(max(lps) - min(lps))
    nz = sorted(x for x in spreads if x > 0)
    return {"identical_prefix_positions": len(spreads), "null_logprob_positions_skipped": null_positions,
            "share_bit_identical": round(sum(x == 0 for x in spreads) / len(spreads), 4) if spreads else None,
            "spread_median_when_nonzero": statistics.median(nz) if nz else None,
            "spread_p90_when_nonzero": nz[int(0.9 * len(nz))] if nz else None}


def far_off(by: dict) -> list:
    """Calls whose first-token logprob is FAR_OFF_NATS or more from the request's median."""
    out = []
    for i, runs in by.items():
        firsts = [r["tokens"][0]["logprob"] for r in runs]
        med = statistics.median(firsts)
        out += [(i, r["session"], r["rep"], round(r["tokens"][0]["logprob"], 3))
                for r in runs if abs(r["tokens"][0]["logprob"] - med) >= FAR_OFF_NATS]
    return out


def analyse(rows: list[dict]) -> dict:
    rows = [_norm_tokens(r) for r in rows]
    out: dict = {}
    keys = sorted({(os.path.basename(str(r["model"])), r["lane"], r["build"]) for r in rows})
    for key in keys:
        mine = [r for r in rows if (os.path.basename(str(r["model"])), r["lane"], r["build"]) == key]
        ok = [r for r in mine if r["status"] == "ok" and r["tokens"]]
        by: dict = collections.defaultdict(list)
        for r in sorted(ok, key=lambda r: (r["session"], r["rep"])):
            by[r["id"]].append(r)
        pairs = differ = readable = 0
        split_m: list[float] = []
        split_pos: list[int] = []
        for runs in by.values():
            for x in range(len(runs)):
                for y in range(x + 1, len(runs)):
                    pairs += 1
                    a, b = runs[x]["tokens"], runs[y]["tokens"]
                    k = first_split(a, b)
                    if k is None:
                        continue
                    differ += 1
                    if k >= len(a) or k >= len(b):
                        continue          # one reply is a prefix of the other: no token pair
                    split_pos.append(k)
                    ta, tb = a[k]["id"], b[k]["id"]
                    for t in (a[k], b[k]):
                        if ta in t["top"] and tb in t["top"]:
                            split_m.append(abs(t["top"][ta] - t["top"][tb]))
                            readable += 1
        base = [m for r in ok for t in r["tokens"] if (m := baseline_margin(t)) is not None]

        def bands(v):
            return {f"<{th}": round(sum(m < th for m in v) / len(v), 4) if v else None for th in THRESHOLDS}
        out["@".join(key)] = {
            "calls": len(mine), "ok_with_tokens": len(ok), "pairs": pairs, "pairs_differ": differ,
            "split_margins_read": readable, "split_margin_median": statistics.median(split_m) if split_m else None,
            "split_margin_bands": bands(split_m),
            "split_token_index_median": statistics.median(split_pos) if split_pos else None,
            "baseline_positions": len(base),
            "baseline_margin_median": statistics.median(base) if base else None,
            "baseline_margin_bands": bands(base),
            "jitter": jitter(by),
            "far_off_calls": far_off(by)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("requests")
    for a in ("--url", "--lane", "--model", "--build", "--session", "--out"):
        r.add_argument(a, required=True)
    r.add_argument("--reps", type=int, default=5)
    a = sub.add_parser("analyse")
    a.add_argument("files", nargs="+")
    args = ap.parse_args(argv)
    if args.cmd == "run":
        with open(args.requests) as f:
            doc = json.load(f)
        print(json.dumps(run(doc, args.url, args.lane, args.model, args.build, args.session,
                             args.reps, args.out)))
    else:
        rows = []
        for path in args.files:
            with open(path) as f:
                rows += [json.loads(line) for line in f if line.strip()]
        print(json.dumps(analyse(rows), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

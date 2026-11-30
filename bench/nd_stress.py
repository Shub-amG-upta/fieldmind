"""Stress across engines (paper_nd/TASKS.md 8.1-8.3; reports/nd/m9_cause_prereg.md, amendment ST-1): long prompts in a
long session. Does an engine give the same answer to the same long prompt over a long session?

    python -m bench.nd_stress prepare results/nd/length_sm8650/ids.json --out reports/data/nd_stress_ids.json
    python -m bench.nd_stress run reports/data/nd_stress_ids.json --url http://127.0.0.1:8080 --session D \
        --reps 25 --out D.jsonl --lane npu [--temp-every 12]
    python -m bench.nd_stress genie-requests reports/data/nd_genie_length_requests.json --out reports/data/nd_stress_genie.json
    python -m bench.nd_stress analyse D.jsonl [C.jsonl ...]

Prompts: M9-S38's 6 FaultExplainer TEP sources (text only; TEP is simulated), already wrapped by the chat template and
tokenized (results/nd/length_sm8650/ids.json), cut at 1,400 and 2,500 tokens: 12 prompts. Using the saved token ids
fixes the template's date by construction (the same ids on every chip and every day). Genie arms use M9-S52's raw
prompt text at 1,400 and 1,900 tokens (the v75 bundle's context is 2,048, so 2,500 cannot be sent to it).

Calls: bench.nd_shape_run.call (temperature 0, seed 0, no prompt cache, 16 answer tokens, top-20 log-probabilities),
rep-major over the 12 prompts, one server start per arm. Chip temperature is logged every `--temp-every` calls.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_shape_run as R  # noqa: E402

# DESIGN (ST-1): the two long lengths of the length sweep that every llama.cpp arm can take at -c 4096.
LENGTHS = [1400, 2500]
GENIE_LENGTHS = [1400, 1900]   # DESIGN: the v75 Genie bundle's context is 2,048 tokens (bench.nd_genie.GENIE_CONTEXT)
SKIP = 2                       # the session's first 2 calls set aside (M9-17, as every earlier run)
LATE = 100                     # DESIGN (ST-1): an odd call at index >= LATE is "late"


def prepare(ids_doc: dict, lengths=LENGTHS) -> dict:
    out = []
    for s in ids_doc["sources"]:
        if s["n_tokens"] < max(lengths):
            raise ValueError(f"source {s['source']} has {s['n_tokens']} tokens < {max(lengths)}")
        for T in lengths:
            out.append({"id": f"T{T}_s{s['source']}", "length": T, "ids": s["ids"][:T]})
    return {"note": "ST-1 prompts: M9-S38 token ids cut at " + ", ".join(map(str, lengths)), "requests": out}


def genie_requests(doc: dict, lengths=GENIE_LENGTHS) -> dict:
    reqs = [r for r in doc["requests"] if int(r["length"]) in lengths]
    if len(reqs) != 6 * len(lengths):
        raise ValueError(f"expected {6 * len(lengths)} Genie requests, found {len(reqs)}")
    return {"note": "ST-1 Genie prompts: M9-S52 raw text at " + ", ".join(map(str, lengths)), "requests": reqs}


def run(doc: dict, url: str, session: str, reps: int, out_path: str, lane: str, temp_every: int = 12,
        caller=R.call, temp=None, skip: int = 0, stop_after_fails: int | None = None) -> dict:
    """reps passes over the prompts (rep-major); one row per call; a temperature row every temp_every calls.
    M9-S118 note 1 (optional, off by default): `skip` resumes after the first `skip` planned calls; `stop_after_fails`
    stops after that many non-ok calls in a row (a hung lane) and returns hung = True."""
    if temp is None:
        from bench.board import chip_temperature

        def temp():
            t = chip_temperature()
            return {"cpu_max_c": t.get("cpu_max_c"), "npu_max_c": t.get("npu_max_c")}
    counts = collections.Counter()
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    n, streak = 0, 0
    with open(out_path, "a") as f, open(out_path.replace(".jsonl", ".temps.jsonl"), "a") as ft:
        for rep in range(reps):
            for req in doc["requests"]:
                if n < skip:
                    n += 1
                    continue
                if n % temp_every == 0:
                    try:
                        ft.write(json.dumps({"session": session, "call": n} | temp()) + "\n")
                        ft.flush()
                    except Exception as e:  # a missed reading is logged, never fatal
                        ft.write(json.dumps({"session": session, "call": n, "error": str(e)[:200]}) + "\n")
                res = caller(url, req["ids"])
                counts[res["status"]] += 1
                f.write(json.dumps({"id": req["id"], "length": req["length"], "lane": lane, "session": session,
                                    "rep": rep, "call": n} | res) + "\n")
                f.flush()
                n += 1
                streak = streak + 1 if res["status"] != "ok" else 0
                if stop_after_fails and streak >= stop_after_fails:
                    return dict(counts) | {"hung": True, "attempted_through": n}
    if stop_after_fails or skip:
        return dict(counts) | {"hung": False, "attempted_through": n}
    return dict(counts)


def _key(r: dict) -> str | None:
    """Bit-level fingerprint: the full token record (llama.cpp) or the reply text (Genie, no log-probabilities)."""
    if r.get("status") != "ok":
        return None
    if r.get("tokens"):
        return hashlib.sha256(json.dumps(r["tokens"], sort_keys=True).encode()).hexdigest()
    if r.get("runtime") == "openvino" and r.get("gen_ids") is not None:   # ST-1i: generated token ids
        return hashlib.sha256(json.dumps(r["gen_ids"]).encode()).hexdigest()
    if r.get("runtime") in ("genie", "fastflowlm") and r.get("reply") is not None:   # ST-1a: FastFlowLM text level
        return hashlib.sha256(r["reply"].encode()).hexdigest()
    return None


def garbage(r: dict) -> bool:
    """The known failure: '@' bursts (NaN logits) or a missing / non-finite log-probability."""
    if "@@@" in (r.get("reply") or ""):
        return True
    for t in r.get("tokens") or []:
        lp = t.get("logprob")
        if lp is None or (isinstance(lp, float) and not math.isfinite(lp)):
            return True
    return False


def analyse_session(rows: list[dict]) -> dict:
    rows = sorted(rows, key=lambda r: r.get("call", r.get("_i", 0)))
    kept = list(enumerate(rows))[SKIP:]
    seq = collections.defaultdict(list)
    failed = 0
    for i, r in kept:
        k = _key(r)
        if k is None:
            failed += 1
            continue
        seq[r["id"]].append((i, k))
    odd = []
    for pid, calls in seq.items():
        mode = collections.Counter(k for _, k in calls).most_common(1)[0][0]
        odd += [i for i, k in calls if k != mode]
    varying = sorted(pid for pid, calls in seq.items() if len({k for _, k in calls}) > 1)
    lat = [r["latency_ms"] for r in rows if r.get("latency_ms")]
    if not varying and not failed:
        reading = "holds"
    elif odd and min(odd) >= LATE and not failed:
        reading = "late failures"
    else:
        reading = "varies"
    return {"calls": len(rows), "prompts": len(seq), "varying": len(varying), "varying_ids": varying,
            "odd": len(odd), "first_odd_call": min(odd) if odd else None, "odd_after_100": sum(i >= LATE for i in odd),
            "failed": failed, "garbage": sum(garbage(r) for r in rows),
            "median_s": round(statistics.median(lat) / 1000, 3) if lat else None, "reading": reading}


def analyse(rows: list[dict]) -> dict:
    for i, r in enumerate(rows):
        r.setdefault("_i", i)
    return {s: analyse_session([r for r in rows if r["session"] == s]) for s in sorted({r["session"] for r in rows})}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    p = sub.add_parser("prepare"); p.add_argument("ids"); p.add_argument("--out", required=True)
    g = sub.add_parser("genie-requests"); g.add_argument("requests"); g.add_argument("--out", required=True)
    r = sub.add_parser("run")
    r.add_argument("prompts"); r.add_argument("--url", required=True); r.add_argument("--session", required=True)
    r.add_argument("--reps", type=int, default=25); r.add_argument("--out", required=True)
    r.add_argument("--lane", default="npu"); r.add_argument("--temp-every", type=int, default=12)
    r.add_argument("--skip", type=int, default=0); r.add_argument("--stop-after-fails", type=int, default=None)
    a_ = sub.add_parser("analyse"); a_.add_argument("rows", nargs="+")
    a = ap.parse_args(argv)
    if a.what == "prepare":
        doc = prepare(json.load(open(a.ids)))
        json.dump(doc, open(a.out, "w"))
        print(len(doc["requests"]), "prompts:", collections.Counter(q["length"] for q in doc["requests"]))
        return 0
    if a.what == "genie-requests":
        doc = genie_requests(json.load(open(a.requests)))
        json.dump(doc, open(a.out, "w"), indent=0)
        print(len(doc["requests"]), "Genie prompts")
        return 0
    if a.what == "run":
        res = run(json.load(open(a.prompts)), a.url, a.session, a.reps, a.out, a.lane, a.temp_every,
                  skip=a.skip, stop_after_fails=a.stop_after_fails)
        print(res)
        return 3 if res.get("hung") else 0
    rows = [json.loads(ln) for p in a.rows for ln in open(p) if ln.strip()]
    print(json.dumps(analyse(rows), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

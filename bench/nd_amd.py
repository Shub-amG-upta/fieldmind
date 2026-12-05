"""ST-1amd: AMD Ryzen AI (XDNA 2) NPU under ST-1's stress, through FastFlowLM (Amendment ST-1amd, reports/nd/m9_cause_prereg.md).

Mainline llama.cpp has no AMD NPU backend, so the engine is FastFlowLM (`flm serve`, NPU-only, OpenAI-compatible API,
default port 52625). Runs on the AMD laptop itself (Windows or Linux), stdlib only; no adb, no board.

    python -m bench.nd_amd split  <prompts.json>                                   # show the system / user split
    python -m bench.nd_amd run    --url http://127.0.0.1:52625 --model llama3.2:3b --session N_a --reps 25 --out N_a.jsonl
    python -m bench.nd_amd read   <arm>=<a.jsonl>[,<b.jsonl>] ...                     # per-arm and study reading

Prompts: reports/data/nd_st1a_requests.json, 22 distinct: the 20 agent prompts (plain user text, 60-token answers, no
grammar) and the 2 distinct long ST-1 text prompts (1,400 / 1,900 tokens, Llama 3 template with the date fixed, 16-token
answers; nd_stress_genie.json holds only these 2 distinct texts under 12 ids). The chat API applies the server's own
template, so a templated prompt is split back into system and user parts. Calls: temperature 0, top_p 1, seed 0, no
streaming, log-probabilities requested (top 5). Fingerprint per call: the full token record (token,
log-probability, top-5) when the server returns log-probabilities, else the reply text (bench.nd_stress._key).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import platform
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_stress as S  # noqa: E402

N_NEW = 16            # as ST-1
TOP_LOGPROBS = 5      # DESIGN: enough to see a near-tie; FastFlowLM accepts 0-100
TIMEOUT_S = 600

_SYS = re.compile(r"<\|start_header_id\|>system<\|end_header_id\|>\n\n(.*?)<\|eot_id\|>", re.S)
_USR = re.compile(r"<\|start_header_id\|>user<\|end_header_id\|>\n\n(.*?)(?:<\|eot_id\|>|$)", re.S)


def split_prompt(raw: str) -> tuple[str | None, str]:
    """Llama-3-templated raw text -> (system, user); plain text (the agent prompts) -> (None, text)."""
    s, u = _SYS.search(raw), _USR.search(raw)
    if not s and not u and "<|start_header_id|>" not in raw:
        return None, raw
    if not s or not u:
        raise ValueError("prompt is a partial Llama 3 template")
    return s.group(1).strip("\n"), u.group(1)


def body(model: str, system: str | None, user: str, n_new: int = N_NEW, logprobs: bool = True) -> dict:
    msgs = ([{"role": "system", "content": system}] if system is not None else []) + [{"role": "user", "content": user}]
    b = {"model": model, "messages": msgs,
         "temperature": 0, "top_p": 1, "seed": 0, "max_tokens": n_new, "stream": False}
    if logprobs:
        b.update({"logprobs": True, "top_logprobs": TOP_LOGPROBS})
    return b


def parse(resp: dict) -> tuple[str, list[dict]]:
    """OpenAI chat response -> (reply text, token records). Token records are [] when no log-probabilities came back."""
    ch = resp["choices"][0]
    reply = (ch.get("message") or {}).get("content") or ""
    toks = []
    for t in ((ch.get("logprobs") or {}).get("content") or []):
        toks.append({"token": t.get("token"), "logprob": t.get("logprob"),
                     "top": [[x.get("token"), x.get("logprob")] for x in (t.get("top_logprobs") or [])]})
    return reply, toks


def post(url: str, b: dict) -> dict:
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(b).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
        return json.loads(r.read())


def cpu_temp_c() -> float | None:
    """Linux: hottest thermal zone. Windows / unreadable: None (never guessed)."""
    vals = []
    for f in glob.glob("/sys/class/thermal/thermal_zone*/temp"):
        try:
            vals.append(int(open(f).read().strip()) / 1000)
        except (OSError, ValueError):
            pass
    return max(vals) if vals else None


def npu_probe() -> str:
    """Best-effort snapshot of NPU activity, logged raw (not scored): xrt-smi on Linux; nothing reliable on Windows."""
    for cmd in (["xrt-smi", "examine", "-r", "aie-partitions"], ["flm", "validate"]):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            return f"$ {' '.join(cmd)}\n{r.stdout}{r.stderr}"[-4000:]
        except (OSError, subprocess.SubprocessError):
            continue
    return "no probe available"


def run(doc: dict, url: str, model: str, session: str, reps: int, out_path: str, n_new: int = N_NEW,
        logprobs: bool = True, temp_every: int = 12, poster=post) -> int:
    reqs = doc["requests"]
    parts = [split_prompt(r["prompt"]) for r in reqs]
    i = 0
    with open(out_path, "a") as out:
        for rep in range(reps):
            for r, (sy, us) in zip(reqs, parts):
                row = {"id": r["id"], "session": session, "rep": rep, "call": i, "runtime": "fastflowlm", "model": model}
                t0 = time.time()
                try:
                    reply, toks = parse(poster(url, body(model, sy, us, int(r.get("max_tokens", n_new)), logprobs)))
                    row.update({"status": "ok", "reply": reply, "tokens": toks})
                except (urllib.error.URLError, OSError, KeyError, IndexError, ValueError) as e:
                    row.update({"status": "error", "error": repr(e)[:300]})
                    if isinstance(e, urllib.error.HTTPError):   # ST-1amd2: the server's own error text
                        try:
                            row["error_body"] = e.read().decode("utf-8", "replace")[:500]
                        except OSError:
                            pass
                row["latency_ms"] = round((time.time() - t0) * 1000, 1)
                if i % temp_every == 0:
                    row["cpu_c"] = cpu_temp_c()
                out.write(json.dumps(row) + "\n")
                out.flush()
                i += 1
    return i


def text_only(rows: list[dict]) -> list[dict]:
    """The same calls keyed on reply text only (log-probabilities dropped)."""
    return [{**r, "tokens": []} for r in rows]


def arm_reading(files: list[list[dict]]) -> dict:
    """Per file: nd_stress's analysis at the record level (log-probabilities when present) and at the text level.
    Arm: 'varies' if any file varies at the text level; 'varies (log-probabilities only)' if only the record level does;
    'fails' if a file has failed calls and nothing varies; else 'holds'."""
    out = []
    for rows in files:
        rec = list(S.analyse(rows).values())[0] if rows else {"calls": 0, "varying": 0, "failed": 0, "reading": "empty"}
        txt = list(S.analyse(text_only(rows)).values())[0] if rows else rec
        out.append({"record": rec, "text": txt, "logprobs_returned": any(r.get("tokens") for r in rows)})
    if any(f["text"]["varying"] for f in out):
        reading = "varies"
    elif any(f["record"]["varying"] for f in out):
        reading = "varies (log-probabilities only)"
    elif any(f["record"]["failed"] for f in out) or not out or any(f["record"]["calls"] == 0 for f in out):
        reading = "fails"
    else:
        reading = "holds"
    return {"files": out, "reading": reading}


def study_reading(arms: dict) -> str:
    v = [a for a, x in arms.items() if x["reading"] == "varies"]
    lp = [a for a, x in arms.items() if x["reading"] == "varies (log-probabilities only)"]
    f = [a for a, x in arms.items() if x["reading"] == "fails"]
    if v:
        return "the AMD NPU varies (" + ", ".join(v) + ")"
    if lp:
        return "text repeats; log-probabilities vary (" + ", ".join(lp) + ")"
    if f:
        return "holds where valid; failed arms: " + ", ".join(f)
    return "the AMD NPU repeats in every arm"


def load(path: str) -> list[dict]:
    return [json.loads(x) for x in open(path) if x.strip()] if os.path.exists(path) else []


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    s = sub.add_parser("split"); s.add_argument("prompts")
    r = sub.add_parser("run")
    r.add_argument("--prompts", default="reports/data/nd_st1a_requests.json"); r.add_argument("--url", required=True)
    r.add_argument("--model", required=True); r.add_argument("--session", required=True)
    r.add_argument("--reps", type=int, default=25); r.add_argument("--out", required=True)
    r.add_argument("--n-new", type=int, default=N_NEW); r.add_argument("--no-logprobs", action="store_true")
    rd = sub.add_parser("read"); rd.add_argument("arms", nargs="+")
    sub.add_parser("probe")
    a = ap.parse_args(argv)
    if a.what == "split":
        for q in json.load(open(a.prompts))["requests"]:
            sy, us = split_prompt(q["prompt"])
            print(q["id"], "system", len(sy) if sy else None, "chars | user", len(us), "chars | max_tokens", q.get("max_tokens"))
        return 0
    if a.what == "run":
        n = run(json.load(open(a.prompts)), a.url, a.model, a.session, a.reps, a.out, a.n_new, not a.no_logprobs)
        print(json.dumps({"calls": n, "out": a.out}))
        return 0
    if a.what == "probe":
        print(platform.platform()); print(npu_probe()); return 0
    arms = {}
    for spec in a.arms:
        name, files = spec.split("=", 1)
        arms[name] = arm_reading([load(p) for p in files.split(",")])
    print(json.dumps({"arms": arms, "reading": study_reading(arms)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

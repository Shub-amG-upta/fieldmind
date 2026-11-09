#!/usr/bin/env python3
"""
Repeat-run test: does an identical model request give an identical reply?

    # 1. choose requests from saved board runs (dev episodes only)
    .venv/bin/python -m bench.nd_repeat select results/benchmarks/bevideas_A1 ... \
        --n 100 --seed 0 --out reports/data/nd_requests.json

    # 2. send every request `--reps` times to one running lane
    .venv/bin/python -m bench.nd_repeat run reports/data/nd_requests.json \
        --url http://localhost:8080 --lane npu --model <gguf> --build 99b95488c \
        --session s1 --reps 5 --out results/nd/npu_s1.jsonl

    # 3. count differences. No board needed.
    .venv/bin/python -m bench.nd_repeat compare results/nd/npu_s1.jsonl ...
    .venv/bin/python -m bench.nd_repeat saved reports/data/nd_requests.json
    # 4. replay check first: are the board replies in each request's saved set?
    .venv/bin/python -m bench.nd_repeat fidelity reports/data/nd_requests.json results/nd/...jsonl

A request is rebuilt exactly as the system sent it: the saved prompt, the answer
cap, temperature 0, seed 0, cache_prompt false, and the grammar for the lines that
prompt showed. `select` refuses a request whose saved replies its rebuilt grammar
would not accept, so a wrong rebuild cannot pass silently.

Only `run` touches the board. It starts nothing: lanes are started with bench.board
under the project's fixed flags. A failed call is recorded and counted, and never
counts as a differing reply. All plant data behind these prompts is synthetic.
Host-side tooling; imports fieldmind/ read-only.
"""
from __future__ import annotations

import argparse
import collections
import glob
import gzip
import json
import os
import random
import re
import sys

from fieldmind.multi import grammar
from fieldmind.runtime.llm_backend import LlamaServerBackend

# CITED: fieldmind/multi/agents/diagnostician.py (answer_caps default) and
# configs/base.yaml multi.answer_caps.diagnostician.
DIAGNOSTICIAN_CAP = 60
ANSWER_FIELDS = ("r", "sep", "n", "x")


def line_counts(prompt: str) -> tuple[int, int, int]:
    """(fact, case, note-and-record lines) numbered in a saved diagnosis prompt."""
    def numbered(block: str) -> int:
        return len(re.findall(r"^\d+\. ", block, flags=re.M))

    m = re.search(r"^FACTS:\n(.*?)^RETRIEVED CASES:\n(.*?)^NOTES AND RECORDS[^\n]*\n<<<\n(.*?)^>>>$",
                  prompt, flags=re.M | re.S)
    if m is None:
        raise ValueError("not a compact diagnosis prompt")
    return numbered(m.group(1)), numbered(m.group(2)), numbered(m.group(3))


def rules_for(prompt: str) -> dict:
    """The grammar the system sent with this prompt (v3 settings: no group letters)."""
    n_facts, n_cases, n_context = line_counts(prompt)
    return grammar.diagnosis(n_facts, n_cases, n_context, [], with_group=False)


def _read_runs(folders: list[str]) -> dict[str, dict]:
    """{prompt: {"replies": {arm: reply}, "episode", "tick"}} for NPU diagnosis calls.

    A repair call (raw_reply holding the separator) is skipped: its second request
    is a different prompt, so the pair would not be an identical request."""
    out: dict[str, dict] = {}
    for folder in folders:
        arm = os.path.basename(os.path.normpath(folder))
        paths = sorted(glob.glob(os.path.join(folder, "*.run.json.gz")))
        if not paths:
            raise SystemExit(f"no saved runs in {folder}")
        for path in paths:
            with gzip.open(path) as f:
                run = json.load(f)
            if not run["episode_id"].startswith("dev_"):
                raise SystemExit(f"{path}: not a dev episode; reporting episodes are not "
                                 "used to design a test")
            for tick in run["assessments"]:
                for env in tick.get("envelopes") or []:
                    prompt = env.get("prompt")
                    if (env.get("backend") != "npu" or env.get("agent") != "diagnostician"
                            or not prompt or "---REPAIR REPLY---" in (env.get("raw_reply") or "")):
                        continue
                    rec = out.setdefault(prompt, {"replies": {}, "episode": run["episode_id"],
                                                  "tick": tick["tick"]})
                    rec["replies"][arm] = env.get("raw_reply")
    return out


def select(folders: list[str], n: int, seed: int) -> dict:
    """Requests seen in every folder and rebuilt faithfully, then a seeded random n.
    Chosen without looking at whether the replies differed, so the sample's rate
    estimates the rate over all prompts."""
    runs = _read_runs(folders)
    usable, refused = [], 0
    for prompt in sorted(runs):
        rec = runs[prompt]
        if len(rec["replies"]) != len(folders):
            continue
        try:
            rules = rules_for(prompt)
        except ValueError:
            refused += 1
            continue
        if not all(grammar.accepts(rules, reply) for reply in rec["replies"].values()):
            refused += 1
            continue
        usable.append({"prompt": prompt, "max_tokens": DIAGNOSTICIAN_CAP,
                       "grammar": grammar.to_gbnf(rules), "episode": rec["episode"],
                       "tick": rec["tick"], "saved_replies": rec["replies"]})
    chosen = random.Random(seed).sample(usable, min(n, len(usable)))
    for i, req in enumerate(chosen):
        req["id"] = i
    return {"seed": seed, "folders": [os.path.basename(os.path.normpath(f)) for f in folders],
            "available": len(usable), "refused": refused, "requests": chosen}


def run_requests(doc: dict, backend, lane: str, build: str, session: str, reps: int,
                 out_path: str, temps=None) -> dict:
    """Every request `reps` times, in the same order each pass; one JSON line per call."""
    counts = collections.Counter()
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "a") as f:
        for rep in range(reps):
            before = temps() if temps else None
            for req in doc["requests"]:
                reply = backend.generate(req["prompt"], role="diagnostician",
                                         max_tokens=req["max_tokens"], grammar=req["grammar"])
                counts[reply.status] += 1
                f.write(json.dumps({"id": req["id"], "lane": lane, "build": build,
                                    "session": session, "rep": rep, "status": reply.status,
                                    "reply": reply.text, "model": reply.model,
                                    "prefill": reply.prefill_tokens, "decode": reply.decode_tokens,
                                    "latency_ms": reply.latency_ms, "chip_before": before}) + "\n")
                f.flush()
    return dict(counts)


def _equal_pairs(replies: list[str]) -> int:
    """Pairs holding the same reply, from the group sizes."""
    return sum(k * (k - 1) // 2 for k in collections.Counter(replies).values())


def _fields(reply: str) -> dict | None:
    try:
        parsed = json.loads(reply)
    except ValueError:
        return None
    return parsed if isinstance(parsed, dict) else None


def summarise(groups: dict) -> dict:
    """`groups`: {request id: [replies from identical requests]}."""
    pairs = differ = any_differ = rank1 = 0
    field_counts = collections.Counter()
    for replies in groups.values():
        k = len(replies)
        if k < 2:
            continue
        total = k * (k - 1) // 2
        equal = _equal_pairs(replies)
        pairs += total
        differ += total - equal
        any_differ += equal < total
        for i in range(k):
            for j in range(i + 1, k):
                if replies[i] == replies[j]:
                    continue
                a, b = _fields(replies[i]), _fields(replies[j])
                if a is None or b is None:
                    field_counts["not_json"] += 1
                    continue
                for name in ANSWER_FIELDS:
                    field_counts[name] += a.get(name) != b.get(name)
                top = [(d.get("r") or [[None]])[0][0] for d in (a, b)]
                rank1 += top[0] != top[1]
    usable = sum(len(r) >= 2 for r in groups.values())
    return {"requests": usable, "requests_any_differ": any_differ,
            "share_requests_any_differ": round(any_differ / usable, 4) if usable else None,
            "pairs": pairs, "pairs_differ": differ,
            "share_pairs_differ": round(differ / pairs, 4) if pairs else None,
            "pairs_rank1_differ": rank1, "fields_differing": dict(field_counts)}


def compare(rows: list[dict]) -> dict:
    """One summary per lane and build: overall, within one server session, and failures."""
    out: dict = {}
    keys = sorted({(r["lane"], r["build"]) for r in rows})
    for lane, build in keys:
        mine = [r for r in rows if (r["lane"], r["build"]) == (lane, build)]
        models = {os.path.basename(str(r["model"])) for r in mine}
        if len(models) > 1:
            raise SystemExit(f"{lane}@{build}: files from {len(models)} models; compare one "
                             "model at a time")
        ok = [r for r in mine if r["status"] == "ok"]
        overall: dict = collections.defaultdict(list)
        sessions: dict = collections.defaultdict(lambda: collections.defaultdict(list))
        for r in ok:
            overall[r["id"]].append(r["reply"])
            sessions[r["session"]][r["id"]].append(r["reply"])
        out[f"{lane}@{build}"] = {
            "calls": len(mine), "failed": len(mine) - len(ok),
            "models": sorted({os.path.basename(str(r["model"])) for r in mine}),
            "overall": summarise(overall),
            "within_session": {s: summarise(g) for s, g in sorted(sessions.items())}}
    return out


def fidelity(doc: dict, rows: list[dict]) -> dict:
    """Replay check, per lane, build and session: how many board replies are one of
    the replies the system itself got for that request (its saved set). If most are
    not, the rebuilt request differs from the system's and nothing else can be read."""
    saved = {q["id"]: set(q["saved_replies"].values()) for q in doc["requests"]}
    out: dict = {}
    for key in sorted({(r["lane"], r["build"], r["session"]) for r in rows}):
        ok = [r for r in rows if (r["lane"], r["build"], r["session"]) == key
              and r["status"] == "ok"]
        per_req: dict = collections.defaultdict(list)
        for r in ok:
            per_req[r["id"]].append(r["reply"] in saved[r["id"]])
        out["@".join(key)] = {
            "replies": len(ok), "replies_in_saved_set": sum(r["reply"] in saved[r["id"]] for r in ok),
            "requests": len(per_req),
            "requests_all_in_saved_set": sum(all(v) for v in per_req.values()),
            "requests_none_in_saved_set": sum(not any(v) for v in per_req.values())}
    return out


def _read_jsonl(paths: list[str]) -> list[dict]:
    rows = []
    for path in paths:
        with open(path) as f:
            rows += [json.loads(line) for line in f if line.strip()]
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("select")
    s.add_argument("folders", nargs="+")
    s.add_argument("--n", type=int, default=100)
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--out", required=True)
    r = sub.add_parser("run")
    r.add_argument("requests")
    r.add_argument("--url", required=True)
    r.add_argument("--lane", required=True, choices=["npu", "cpu"])
    r.add_argument("--model", required=True)
    r.add_argument("--build", required=True, help="llama.cpp commit the lane was built from")
    r.add_argument("--session", required=True, help="a new name after every server restart")
    r.add_argument("--reps", type=int, default=5)
    r.add_argument("--out", required=True)
    r.add_argument("--no-temps", action="store_true", help="do not read the chip temperature")
    c = sub.add_parser("compare")
    c.add_argument("files", nargs="+")
    v = sub.add_parser("saved", help="the same counts on the replies saved in a request file")
    v.add_argument("requests")
    fi = sub.add_parser("fidelity", help="share of board replies found in each request's saved set")
    fi.add_argument("requests")
    fi.add_argument("files", nargs="+")
    args = ap.parse_args(argv)

    if args.cmd == "select":
        doc = select(args.folders, args.n, args.seed)
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(doc, f, indent=1)
        print(json.dumps({k: doc[k] for k in ("folders", "seed", "available", "refused")}
                         | {"chosen": len(doc["requests"])}))
    elif args.cmd == "run":
        with open(args.requests) as f:
            doc = json.load(f)
        backend = LlamaServerBackend(url=args.url, lane=args.lane, model_file=args.model,
                                     temperature=0.0, seed=0, timeout_s=300.0, cache_prompt=False)
        temps = None
        if not args.no_temps:
            from bench import board
            temps = board.chip_temperature
        print(json.dumps(run_requests(doc, backend, args.lane, args.build, args.session,
                                      args.reps, args.out, temps)))
    elif args.cmd == "fidelity":
        with open(args.requests) as f:
            doc = json.load(f)
        print(json.dumps(fidelity(doc, _read_jsonl(args.files)), indent=1))
    elif args.cmd == "compare":
        print(json.dumps(compare(_read_jsonl(args.files)), indent=1))
    else:
        with open(args.requests) as f:
            doc = json.load(f)
        groups = {q["id"]: list(q["saved_replies"].values()) for q in doc["requests"]}
        print(json.dumps(summarise(groups), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

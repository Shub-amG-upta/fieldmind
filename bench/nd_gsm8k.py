#!/usr/bin/env python3
"""
Repeat-run test on GSM8K (nondeterminism paper, module 8b): long free-form replies with a
checkable final number, the counterpart to the one-letter MMLU test (bench/nd_public.py).

    # 1. choose questions (openai/grade-school-math, MIT). The download folder is untrusted
    #    data: run with -I so nothing in it can be imported.
    .venv/bin/python -I bench/nd_gsm8k.py select data/public/gsm8k_download/test.jsonl \
        --sha256 <sha256 of test.jsonl> --n 300 --seed 0 --out reports/data/nd_gsm8k_requests.json

    # 2. send them to a lane with bench.nd_repeat run (same request format; grammar null)
    # 3. score: text changes, final-number changes, right <-> wrong flips, where replies part
    .venv/bin/python -m bench.nd_gsm8k score reports/data/nd_gsm8k_requests.json results/nd/m8b_gsm8k/*.jsonl

No grammar: public GSM8K evaluations sample free text, and a grammar here would have to
encode the working. Temperature 0, seed 0, cache_prompt false (bench.nd_repeat). The
sample is drawn with a fixed seed from all test questions before any run. Host-side
tooling, stdlib only.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import random
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_repeat  # noqa: E402

# DESIGN, set before any run (range 128-512): room for brief working. The select output
# records each reference solution's length in characters so the cap can be checked against
# it; a reply that hits the cap is counted as truncated, never dropped or rerun. Affects
# truncation rate, reply length and so the chance of a first differing token.
ANSWER_CAP = 256
# CITED: GSM8K reference solutions end with a line "#### <answer>" (openai/grade-school-math,
# data format). The prompt asks for the same final line so the answer can be read without a
# model-specific parser. Zero-shot; no examples.
TEMPLATE = ("Solve the following math problem. Show your working briefly, then give the final "
            "answer on the last line in the form \"#### <number>\".\n\nProblem: {question}")
_FINAL = re.compile(r"####\s*([-+]?[$\d.,]*\d)")
_NUMBER = re.compile(r"[-+]?\$?\d[\d,]*(?:\.\d+)?")


def _norm(s: str) -> str | None:
    """'1,250.00' / '$18' / '18.' -> canonical number text; None if not a number."""
    t = s.replace(",", "").replace("$", "").rstrip(".")
    try:
        v = float(t)
    except ValueError:
        return None
    return str(int(v)) if v == int(v) else repr(v)


def gold(solution: str) -> str:
    m = _FINAL.search(solution)
    if not m or _norm(m.group(1)) is None:
        raise SystemExit(f"reference solution without a '#### <number>' line: {solution[-80:]!r}")
    return _norm(m.group(1))


def final_number(reply: str | None) -> str | None:
    """The number on the last '####' line (the format the prompt asks for), else None."""
    found = _FINAL.findall(reply or "")
    return _norm(found[-1]) if found else None


def last_number(reply: str | None) -> str | None:
    """Fallback reading: the last number anywhere in the reply."""
    found = _NUMBER.findall(reply or "")
    return _norm(found[-1]) if found else None


def read_questions(path: str) -> list[dict]:
    out = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f):
            if not line.strip():
                continue
            rec = json.loads(line)
            if not isinstance(rec.get("question"), str) or not isinstance(rec.get("answer"), str):
                raise SystemExit(f"{path} line {i}: not a question/answer record")
            out.append({"row": i, "question": rec["question"], "answer": gold(rec["answer"]),
                        "solution_chars": len(rec["answer"])})
    return out


def select(path: str, n: int, seed: int, sha256: str) -> dict:
    qs = read_questions(path)
    chosen = random.Random(seed).sample(qs, n)
    reqs = [{"id": i, "prompt": TEMPLATE.format(question=q["question"]), "max_tokens": ANSWER_CAP,
             "grammar": None, "row": q["row"], "answer": q["answer"],
             "solution_chars": q["solution_chars"]} for i, q in enumerate(chosen)]
    return {"source": "GSM8K test split, openai/grade-school-math (MIT), test.jsonl",
            "sha256": sha256, "seed": seed, "available": len(qs), "template": TEMPLATE,
            "cap": ANSWER_CAP, "requests": reqs}


def _first_split(a: str, b: str) -> int:
    """Character index where two replies first differ."""
    return len(os.path.commonprefix([a, b]))


def score(doc: dict, rows: list[dict]) -> dict:
    """Per (model, lane, build): reply-text changes, final-number changes, right <-> wrong
    flips between consecutive calls in run order (session, repeat), truncation, and where
    differing replies first part. Failed calls are left out and counted."""
    answer = {q["id"]: q["answer"] for q in doc["requests"]}
    cap = {q["id"]: q["max_tokens"] for q in doc["requests"]}
    out: dict = {}
    keys = sorted({(os.path.basename(str(r["model"])), r["lane"], r["build"]) for r in rows})
    for model, lane, build in keys:
        mine = [r for r in rows
                if (os.path.basename(str(r["model"])), r["lane"], r["build"]) == (model, lane, build)]
        ok = sorted((r for r in mine if r["status"] == "ok"), key=lambda r: (r["session"], r["rep"]))
        text: dict = collections.defaultdict(list)
        for r in ok:
            text[r["id"]].append(r["reply"] or "")
        nums = {i: [final_number(x) or "?" for x in v] for i, v in text.items()}
        t, a = nd_repeat.summarise(text), nd_repeat.summarise(nums)
        r2w = w2r = mixed = 0
        splits, split_frac, lens = [], [], []
        both = 0
        for i, seq in text.items():
            right = [final_number(x) == answer[i] for x in seq]
            mixed += len(set(right)) > 1
            for p, q in zip(right, right[1:]):
                r2w += p and not q
                w2r += q and not p
            lens += [len(x) for x in seq]
            for x in range(len(seq)):
                for y in range(x + 1, len(seq)):
                    if seq[x] != seq[y]:
                        k = _first_split(seq[x], seq[y])
                        splits.append(k)
                        split_frac.append(k / max(len(seq[x]), len(seq[y]), 1))
                        both += nums[i][x] != nums[i][y]
        per_rep: dict = collections.defaultdict(lambda: [0, 0])
        for r in ok:
            acc = per_rep[(r["session"], r["rep"])]
            acc[0] += final_number(r["reply"]) == answer[r["id"]]
            acc[1] += 1
        out[f"{model}@{lane}@{build}"] = {
            "calls": len(mine), "failed": len(mine) - len(ok),
            "no_final_line": sum(final_number(r["reply"]) is None for r in ok),
            "truncated_at_cap": sum((r.get("decode") or 0) >= cap[r["id"]] for r in ok),
            "questions": t["requests"],
            "questions_text_changes": t["requests_any_differ"],
            "pairs": t["pairs"], "pairs_text_differ": t["pairs_differ"],
            "questions_answer_changes": a["requests_any_differ"],
            "pairs_answer_differ": a["pairs_differ"],
            "text_differing_pairs_whose_answer_differs": both,
            "first_split_chars_median": statistics.median(splits) if splits else None,
            "first_split_share_of_reply_median": round(statistics.median(split_frac), 4) if split_frac else None,
            "reply_chars_median": statistics.median(lens) if lens else None,
            "questions_right_and_wrong": mixed,
            "consecutive_right_to_wrong": r2w, "consecutive_wrong_to_right": w2r,
            "accuracy_per_session_rep": {f"{s}/{p}": round(x / n, 4)
                                         for (s, p), (x, n) in sorted(per_rep.items())},
            "accuracy_last_number_fallback": round(
                sum(last_number(r["reply"]) == answer[r["id"]] for r in ok) / len(ok), 4) if ok else None}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("select")
    s.add_argument("path")
    s.add_argument("--sha256", required=True)
    s.add_argument("--n", type=int, default=300)
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--out", required=True)
    c = sub.add_parser("score")
    c.add_argument("requests")
    c.add_argument("files", nargs="+")
    args = ap.parse_args(argv)
    if args.cmd == "select":
        doc = select(args.path, args.n, args.seed, args.sha256)
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(doc, f, indent=1)
        print(json.dumps({k: doc[k] for k in ("source", "seed", "available")}
                         | {"chosen": len(doc["requests"])}))
    else:
        with open(args.requests) as f:
            doc = json.load(f)
        rows = []
        for path in args.files:
            with open(path) as f:
                rows += [json.loads(line) for line in f if line.strip()]
        print(json.dumps(score(doc, rows), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

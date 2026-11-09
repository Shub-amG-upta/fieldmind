#!/usr/bin/env python3
"""
Repeat-run test on public questions (nondeterminism paper, module 8 / A2, A3).

    # 1. choose questions (MMLU test split, MIT licence, hendrycks/test). The download
    #    folder is untrusted data: run with -I so nothing in it can be imported.
    .venv/bin/python -I bench/nd_public.py select data/public/mmlu_download/data/test \
        --tar-sha256 <sha256 of data.tar> --n 300 --seed 0 --out reports/data/nd_public_requests.json

    # 2. send them to a lane: the request file has the bench.nd_repeat format, so
    .venv/bin/python -m bench.nd_repeat run reports/data/nd_public_requests.json --url ... \
        --lane npu --model <gguf> --build 99b95488c --session s1 --reps 5 --out results/nd/m8_public/<model>_npu_s1.jsonl
    .venv/bin/python -m bench.nd_repeat compare <files of ONE model>

    # 3. A3: letter changes and right <-> wrong flips, per model, lane and build
    .venv/bin/python -m bench.nd_public score reports/data/nd_public_requests.json results/nd/m8_public/*.jsonl

Each request is one question with its four options, rendered by a fixed zero-shot
template; the answer is limited by a grammar to one letter A-D (temperature 0, seed 0,
cache_prompt false, answer cap ANSWER_CAP). The sample is drawn with a fixed seed from
all test questions before any run and without looking at any reply.

There is no safety layer here: a changed letter is a changed decision. That is the
"no protection" baseline next to the multi-agent system's published decisions
(bench/nd_decisions.py). Host-side tooling, stdlib only.
"""
from __future__ import annotations

import argparse
import collections
import csv
import glob
import json
import os
import random
import sys

# -I drops the script's folder and the working directory from sys.path; the repo root
# (our own code, not the download folder) is added back explicitly.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_repeat  # noqa: E402

LETTERS = ("A", "B", "C", "D")
# DESIGN: one letter needs one token; 4 leaves room for the end-of-turn token. The
# grammar ends after one letter, so the cap never cuts an answer.
ANSWER_CAP = 4
GRAMMAR = 'root ::= "A" | "B" | "C" | "D"'
# CITED, adapted: hendrycks/test evaluate.py (gen_prompt / format_example) writes "The
# following are multiple choice questions (with answers) about <subject>.", the question,
# "A. ..." to "D. ..." and "Answer:". Changed here: singular, zero-shot (no dev examples),
# and an instruction to answer with the letter only, since no example shows the format;
# the grammar enforces it anyway.
TEMPLATE = ("The following is a multiple choice question about {subject}.\n\n"
            "{question}\nA. {A}\nB. {B}\nC. {C}\nD. {D}\n\n"
            "Answer with the letter of the correct option only.")


def read_questions(test_dir: str) -> list[dict]:
    """Every row of every <subject>_test.csv: question, 4 options, answer letter."""
    paths = sorted(glob.glob(os.path.join(test_dir, "*_test.csv")))
    if not paths:
        raise SystemExit(f"no *_test.csv files in {test_dir}")
    out = []
    for path in paths:
        subject = os.path.basename(path)[: -len("_test.csv")]
        with open(path, newline="", encoding="utf-8") as f:
            for i, row in enumerate(csv.reader(f)):
                if len(row) != 6 or row[5] not in LETTERS:
                    raise SystemExit(f"{path} row {i}: not question, A-D, answer letter")
                out.append({"subject": subject, "row": i, "question": row[0],
                            "options": dict(zip(LETTERS, row[1:5])), "answer": row[5]})
    return out


def render(q: dict) -> str:
    return TEMPLATE.format(subject=q["subject"].replace("_", " "), question=q["question"],
                           **q["options"])


def select(test_dir: str, n: int, seed: int, tar_sha256: str) -> dict:
    """A seeded random n of all test questions, in a bench.nd_repeat request file."""
    qs = read_questions(test_dir)
    chosen = random.Random(seed).sample(qs, n)
    reqs = [{"id": i, "prompt": render(q), "max_tokens": ANSWER_CAP, "grammar": GRAMMAR,
             "subject": q["subject"], "row": q["row"], "answer": q["answer"]}
            for i, q in enumerate(chosen)]
    return {"source": "MMLU test split, hendrycks/test (MIT), data.tar", "tar_sha256": tar_sha256,
            "seed": seed, "available": len(qs), "template": TEMPLATE, "grammar": GRAMMAR,
            "requests": reqs}


def letter(reply: str | None) -> str | None:
    r = (reply or "").strip()
    return r if r in LETTERS else None


def score(doc: dict, rows: list[dict]) -> dict:
    """Per (model, lane, build): letter changes between identical requests, and
    right <-> wrong flips between consecutive calls of each question in run order
    (session, then repeat). Failed calls are left out and counted."""
    answer = {q["id"]: q["answer"] for q in doc["requests"]}
    out: dict = {}
    keys = sorted({(os.path.basename(str(r["model"])), r["lane"], r["build"]) for r in rows})
    for model, lane, build in keys:
        mine = [r for r in rows
                if (os.path.basename(str(r["model"])), r["lane"], r["build"]) == (model, lane, build)]
        ok = [r for r in mine if r["status"] == "ok"]
        by_q: dict = collections.defaultdict(list)
        for r in sorted(ok, key=lambda r: (r["session"], r["rep"])):
            by_q[r["id"]].append(letter(r["reply"]))
        changes = nd_repeat.summarise({i: [x or "?" for x in v] for i, v in by_q.items()})
        r2w = w2r = mixed = 0
        per_rep: dict = collections.defaultdict(lambda: [0, 0])
        for r in ok:
            acc = per_rep[(r["session"], r["rep"])]
            acc[0] += letter(r["reply"]) == answer[r["id"]]
            acc[1] += 1
        for i, seq in by_q.items():
            right = [x == answer[i] for x in seq]
            mixed += len(set(right)) > 1
            for a, b in zip(right, right[1:]):
                r2w += a and not b
                w2r += b and not a
        out[f"{model}@{lane}@{build}"] = {
            "calls": len(mine), "failed": len(mine) - len(ok),
            "not_a_letter": sum(letter(r["reply"]) is None for r in ok),
            "questions": changes["requests"],
            "questions_letter_changes": changes["requests_any_differ"],
            "pairs": changes["pairs"], "pairs_letter_differ": changes["pairs_differ"],
            "questions_right_and_wrong": mixed,
            "consecutive_right_to_wrong": r2w, "consecutive_wrong_to_right": w2r,
            "accuracy_per_session_rep": {f"{s}/{p}": round(a / n, 4)
                                         for (s, p), (a, n) in sorted(per_rep.items())}}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("select")
    s.add_argument("test_dir")
    s.add_argument("--tar-sha256", required=True)
    s.add_argument("--n", type=int, default=300)
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--out", required=True)
    c = sub.add_parser("score")
    c.add_argument("requests")
    c.add_argument("files", nargs="+")
    args = ap.parse_args(argv)
    if args.cmd == "select":
        doc = select(args.test_dir, args.n, args.seed, args.tar_sha256)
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

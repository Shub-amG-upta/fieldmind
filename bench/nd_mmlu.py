"""#62 / M9-S65: MMLU at the default against the safe thread count (300 questions, letter answers).

    <python with pyarrow> -m bench.nd_mmlu select <mmlu test parquet> --revision <hf sha> --out reports/data/nd_mmlu300_requests.json
    python -m bench.nd_mmlu score D_s1.jsonl T_s1.jsonl ...

Requests: 300 questions drawn from the MMLU test split (cais/mmlu, `all`, pinned revision) with a fixed seed; zero-shot
prompt naming the subject, the four options as A-D, and a GBNF grammar that allows exactly one letter, so each reply
is one token and a changed answer is visible directly. Runs with bench.nd_repeat (same request fields as GSM8K).
Scoring (stdlib): per session, questions whose letter differs across that session's calls; accuracy per pass.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import random
import sys

N_QUESTIONS = 300          # DESIGN (Shubham's #62 spec: "MMLU subset, 300 questions")
SEED = 20261117
LETTERS = "ABCD"
GRAMMAR = 'root ::= [ABCD]'
CAP = 4                    # the grammar ends the reply after one letter; the cap only bounds it
TEMPLATE = ("The following is a multiple choice question about {subject}. Answer with the letter of the correct "
            "option only.\n\n{question}\n{options}\nAnswer:")


def prompt_for(row: dict) -> str:
    opts = "\n".join(f"{LETTERS[i]}. {c}" for i, c in enumerate(row["choices"]))
    return TEMPLATE.format(subject=row["subject"].replace("_", " "), question=row["question"].strip(), options=opts)


def select(rows: list[dict], n: int = N_QUESTIONS, seed: int = SEED) -> list[dict]:
    picks = sorted(random.Random(seed).sample(range(len(rows)), n))
    out = []
    for k, i in enumerate(picks):
        r = rows[i]
        assert len(r["choices"]) == 4 and 0 <= int(r["answer"]) < 4
        out.append({"id": str(k), "row": i, "subject": r["subject"], "prompt": prompt_for(r), "max_tokens": CAP,
                    "grammar": GRAMMAR, "answer": LETTERS[int(r["answer"])]})
    return out


def letter(reply: str | None) -> str | None:
    r = (reply or "").strip()
    return r[:1] if r and r[0] in LETTERS else None     # "" in "ABCD" is True in Python, so test r first


def score(doc: dict, rows: list[dict]) -> dict:
    answer = {q["id"]: q["answer"] for q in doc["requests"]}
    out = {}
    for sess in sorted({r["session"] for r in rows}):
        mine = [r for r in rows if r["session"] == sess]
        by = collections.defaultdict(list)
        for r in mine:
            if r.get("status") == "ok":
                by[str(r["id"])].append(letter(r.get("reply")))
        passes = collections.defaultdict(list)
        for r in mine:
            if r.get("status") == "ok":
                passes[r["rep"]].append(letter(r.get("reply")) == answer[str(r["id"])])
        out[sess] = {"questions": len(by), "calls_ok": sum(len(v) for v in by.values()),
                     "calls_failed": sum(1 for r in mine if r.get("status") != "ok"),
                     "questions_with_differing_answers": sum(1 for v in by.values() if len(set(v)) > 1),
                     "non_letter_replies": sum(1 for v in by.values() for x in v if x is None),
                     "accuracy_per_pass": [round(sum(v) / len(v), 4) for _, v in sorted(passes.items())]}
    return out


def reading(res: dict, default: tuple[str, ...], safe: tuple[str, ...]) -> str:
    """M9-S65: the safe setting makes MMLU repeatable if no question's answer differs within either safe session while
    some does at the default."""
    d = [res[s]["questions_with_differing_answers"] for s in default if s in res]
    t = [res[s]["questions_with_differing_answers"] for s in safe if s in res]
    if len(d) < len(default) or len(t) < len(safe):
        return "incomplete"
    if all(x == 0 for x in t) and any(x > 0 for x in d):
        return "the fix makes MMLU repeatable"
    if all(x == 0 for x in t + d):
        return "no difference at this depth"
    return "other"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    s = sub.add_parser("select")
    s.add_argument("parquet")
    s.add_argument("--revision", required=True)
    s.add_argument("--out", required=True)
    c = sub.add_parser("score")
    c.add_argument("rows", nargs="+")
    c.add_argument("--requests", default="reports/data/nd_mmlu300_requests.json")
    c.add_argument("--default", default="D_s1,D_s2")
    c.add_argument("--safe", default="T_s1,T_s2")
    a = ap.parse_args(argv)
    if a.what == "select":
        import pyarrow.parquet as pq
        rows = pq.read_table(a.parquet).to_pylist()
        reqs = select(rows)
        doc = {"source": "cais/mmlu all/test-00000-of-00001.parquet", "revision": a.revision,
               "sha256": hashlib.sha256(open(a.parquet, "rb").read()).hexdigest(), "available": len(rows),
               "seed": SEED, "template": TEMPLATE, "grammar": GRAMMAR, "cap": CAP, "requests": reqs}
        json.dump(doc, open(a.out, "w"), indent=1)
        print(f"{len(reqs)} requests -> {a.out}; subjects {len({r['subject'] for r in reqs})}")
        return 0
    rows = [json.loads(ln) for p in a.rows for ln in open(p) if ln.strip()]
    res = score(json.load(open(a.requests)), rows)
    res = {"sessions": res, "reading": reading(res, tuple(a.default.split(",")), tuple(a.safe.split(",")))}
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

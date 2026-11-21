"""M9-S119 / M9-S120 (pre-registered): which VERY HARD lever makes LiteRT on the NPU vary, and do the changes flip answers.

M9-S119 arms (LiteRT NPU, Gemma 3 1B, M9-S117's VERY HARD prompts, 300-piece answers, 30 blocks of 20 calls per process):
  A1  one process, blocks back to back            A3  one process, every block starts at cpu <= 50 C (heat held down)
  A2  two processes at once, blocks back to back
M9-S120 arm Q: two processes, the same 20 questions behind the same filler but wrapped in Gemma's chat turn markers, so the
model answers; final numbers ("#### n") scored against GSM8K's answers.

    python -m bench.nd_litert_s119 lever A1=<a.jsonl> A3=<b.jsonl> A2=<c1.jsonl>,<c2.jsonl>
    python -m bench.nd_litert_s119 answers <requests.json> <q1.jsonl> [<q2.jsonl>]
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_gsm8k, nd_litert, nd_litert_s117, nd_stats  # noqa: E402

MIN_FINAL_SHARE = 0.5   # DESIGN (M9-S120): below this share of ok calls with a final number, no answer reading


def arm_reading(files: list[list[dict]]) -> str:
    return nd_litert_s117.tier_reading([nd_litert_s117.file_reading(nd_litert.score(rs)) for rs in files])


def lever(readings: dict) -> str:
    """The registered M9-S119 reading from the three arms' holds / varies / fails."""
    v = {a for a, r in readings.items() if r == "varies"}
    if not v:
        return "no single lever: each arm alone holds"
    if "A3" in v:
        return "long prompts and answers alone (varies even with the heat held down)"
    if v == {"A2"}:
        return "two processes at once"
    if v == {"A1"}:
        return "heat / back-to-back running (one process)"
    return "heat and two processes (A1 and A2 vary, A3 holds)"


def answers(doc: dict, files: list[list[dict]]) -> dict:
    """Per question over all ok calls (first WARMUP of each file aside): final numbers seen, right / wrong mix."""
    gold = {str(r["id"]): nd_gsm8k._norm(str(r["answer"])) for r in doc["requests"]}
    finals = collections.defaultdict(list)
    ok = 0
    for rs in files:
        for r in rs[nd_stats.WARMUP:]:
            if r.get("status") == "ok":
                ok += 1
                finals[str(r["id"])].append(nd_gsm8k.final_number(r.get("reply")))
    with_final = sum(f is not None for v in finals.values() for f in v)
    flips = [q for q, v in finals.items() if {f == gold[q] for f in v} == {True, False}]
    changed = [q for q, v in finals.items() if len(set(v)) > 1]
    right = sum(f == gold[q] for q, v in finals.items() for f in v)
    share = with_final / ok if ok else 0.0
    if share < MIN_FINAL_SHARE:
        reading = "no reading (too few final answers)"
    elif flips:
        reading = "changes flip right and wrong answers"
    elif changed:
        reading = "final answers change, never across right / wrong"
    else:
        reading = "final answers stable"
    return {"calls_ok": ok, "final_share": round(share, 4), "accuracy": round(right / ok, 4) if ok else None,
            "questions_answer_changes": len(changed), "questions_right_wrong_flips": len(flips),
            "flip_ids": sorted(flips, key=int), "reading": reading}


def _load(path: str) -> list[dict]:
    return [json.loads(x) for x in open(path)] if os.path.exists(path) else []


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    l_ = sub.add_parser("lever"); l_.add_argument("specs", nargs="+")
    a_ = sub.add_parser("answers"); a_.add_argument("requests"); a_.add_argument("files", nargs="+")
    a = ap.parse_args(argv)
    if a.what == "lever":
        arms = {}
        for spec in a.specs:
            arm, files = spec.split("=", 1)
            arms[arm] = [_load(f) for f in files.split(",")]
        readings = {k: arm_reading(v) for k, v in arms.items()}
        files = {k: [nd_litert.score(rs) for rs in v] for k, v in arms.items()}
        print(json.dumps({"arms": readings, "files": files, "lever": lever(readings)}, indent=1))
    else:
        files = [_load(f) for f in a.files]
        out = answers(json.load(open(a.requests)), files)
        out["text"] = arm_reading(files)
        print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

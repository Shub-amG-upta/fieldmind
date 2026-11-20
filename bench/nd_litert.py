"""#60 / M9-S66: LiteRT-LM (CPU and GPU backends) repeatability on the 20 agent prompts, scored like the llama.cpp lanes.

    python -m bench.nd_litert calls <requests.json> <dir> <board_dir> [--reps 5]   # writes <dir>/calls.tsv + prompts/
    python -m bench.nd_litert score <arm.jsonl>

The runner (`bench/nd_litert_runner.c`, LiteRT-LM C API v0.19.1) writes one row per call with
`tokens = [{"text": reply, "score": text score as an exact hex float}]`: the C API gives no per-token log-probabilities,
so the finest record is the reply plus the log-likelihood of that reply re-read by a fresh session. `bench.nd_stats`
hashes it as it hashes a llama.cpp token record (odd calls, prompts varying, first 2 calls set aside). Also reported:
prompts whose reply TEXT varies (coarser; comparable with any runtime).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_stats  # noqa: E402


def calls(doc: dict, reps: int, board_dir: str) -> tuple[list[str], dict[str, str]]:
    """Call lines (rep-major round robin, as bench.nd_repeat) and prompt files {name: text}."""
    req = doc["requests"]
    files = {f"p{r['id']}.txt": r["prompt"] for r in req}
    lines = [f"{r['id']}\t{rep}\t{board_dir}/prompts/p{r['id']}.txt" for rep in range(reps) for r in req]
    return lines, files


def score(rows: list[dict]) -> dict:
    s = nd_stats.summarise(rows)
    text = collections.defaultdict(set)
    scores = collections.defaultdict(set)
    for r in rows[nd_stats.WARMUP:]:
        if r.get("status") == "ok" and r.get("tokens"):
            text[r["id"]].add(r["tokens"][0]["text"])
            scores[r["id"]].add(r["tokens"][0].get("score"))
    s["prompts_text_varying"] = sum(len(v) > 1 for v in text.values())
    s["calls_without_score"] = sum(1 for r in rows[nd_stats.WARMUP:]
                                   if r.get("status") == "ok" and r.get("tokens") and r["tokens"][0].get("score") is None)
    ok = [r["latency_ms"] for r in rows[nd_stats.WARMUP:] if r.get("status") == "ok"]
    ok.sort()
    s["median_gen_s"] = round(ok[len(ok) // 2] / 1000, 3) if ok else None
    return s


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    c = sub.add_parser("calls")
    c.add_argument("requests")
    c.add_argument("dir")
    c.add_argument("board_dir")
    c.add_argument("--reps", type=int, default=5)
    s = sub.add_parser("score")
    s.add_argument("jsonl")
    a = ap.parse_args(argv)
    if a.what == "calls":
        lines, files = calls(json.load(open(a.requests)), a.reps, a.board_dir)
        os.makedirs(os.path.join(a.dir, "prompts"), exist_ok=True)
        for name, text in files.items():
            with open(os.path.join(a.dir, "prompts", name), "w") as f:
                f.write(text)
        with open(os.path.join(a.dir, "calls.tsv"), "w") as f:
            f.write("\n".join(lines) + "\n")
        print(f"{len(lines)} calls, {len(files)} prompts")
    else:
        print(json.dumps(score([json.loads(ln) for ln in open(a.jsonl)]), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

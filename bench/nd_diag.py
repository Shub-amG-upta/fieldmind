"""#54 (M9-S63): does the NPU's run-to-run variation change the agent's diagnoses?

    python -m bench.nd_diag prepare <conclusion_requests_boiler.json> --n 200 --seed 20261117 --out <requests.json>
    python -m bench.nd_diag score <requests.json> <arm.jsonl> ... [--reading]

`prepare` draws held-out boiler diagnostician prompts (the agent's own prompts, with a known true cause) and gives each
the exact grammar and answer cap the agent's diagnostician uses: `fieldmind.multi.grammar.diagnosis` over the prompt's own
FACTS / RETRIEVED CASES / NOTES line counts, no group letters, 60 tokens (checked against the 20 saved agent requests in
`reports/data/nd_m9_first20.json`: 20 / 20 grammars rebuilt byte for byte).

`score` reads each call's reply: the **decision** is the first ranked case (its line mapped to the case id shown on that
line), "none" for an empty ranking, None for a reply that does not parse. A decision is **right** when its case's group
equals the true cause's group (`bench.case_groups.load_group_map`; held-out true causes through their held-out group). Per
arm (one session), after setting aside the arm's first 2 calls: requests whose decision is not the same in every call
("changed"), requests right in some calls and wrong in others ("flipped"), accuracy over calls. Text only; plant data
synthetic.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WARMUP = 2
CAP = 60          # the diagnostician's answer cap (CLAUDE.md: diagnosticians 60 tokens)
MIN_CHANGED = 4   # M9-S63 reading 1: at least this many changed requests in each default pass


def _lines(block: str) -> list[str]:
    return re.findall(r"^\d+\. .*$", block, re.M)


def sections(prompt: str) -> dict:
    """The numbered lines of the prompt's FACTS, RETRIEVED CASES and NOTES sections."""
    facts = prompt.split("FACTS:\n", 1)[1].split("\n\n", 1)[0] if "FACTS:\n" in prompt else ""
    cases = prompt.split("RETRIEVED CASES:\n", 1)[1].split("\n\n", 1)[0] if "RETRIEVED CASES:\n" in prompt else ""
    notes = prompt.split("<<<\n", 1)[1].split(">>>", 1)[0] if "<<<\n" in prompt else ""
    return {"facts": _lines(facts), "cases": _lines(cases), "notes": _lines(notes)}


def case_ids(prompt: str) -> list[str]:
    """Case id on each RETRIEVED CASES line, in line order."""
    return [re.match(r"^\d+\. (\S+)", c).group(1) for c in sections(prompt)["cases"]]


def grammar_for(prompt: str) -> str:
    from fieldmind.multi import grammar
    s = sections(prompt)
    return grammar.to_gbnf(grammar.diagnosis(len(s["facts"]), len(s["cases"]), len(s["notes"]), [], with_group=False))


def prepare(src: dict, n: int, seed: int) -> dict:
    reqs = sorted(src["requests"], key=lambda r: r["id"])
    pick = sorted(random.Random(seed).sample(range(len(reqs)), n))
    out = []
    for k, i in enumerate(pick):
        r = reqs[i]
        out.append({"id": k, "source_id": r["id"], "prompt": r["prompt"], "max_tokens": CAP,
                    "grammar": grammar_for(r["prompt"]), "target": r["target"], "episode": r["episode"],
                    "evidence_tick": r["evidence_tick"], "case_ids": case_ids(r["prompt"])})
    return {"seed": seed, "n": n, "source_requests": len(reqs), "requests": out}


def decision(reply, cases: list[str]):
    """First ranked case id, "none" for an empty ranking, None when the reply does not parse."""
    try:
        r = json.loads(reply)["r"]
    except (TypeError, ValueError, KeyError):
        return None
    if not r:
        return "none"
    line = r[0][0]
    return cases[line - 1] if isinstance(line, int) and 1 <= line <= len(cases) else None


def target_group(target: str, gmap: dict, held: dict):
    return held.get(target) if target in held else gmap.get(target, target)


def score_arm(doc: dict, rows: list[dict], gmap: dict, held: dict) -> dict:
    req = {r["id"]: r for r in doc["requests"]}
    dec = collections.defaultdict(list)
    right = collections.defaultdict(list)
    failed = unparsed = 0
    for r in rows[WARMUP:]:
        if r.get("status") != "ok":
            failed += 1
            continue
        q = req[r["id"]]
        d = decision(r.get("reply"), q["case_ids"])
        unparsed += d is None
        dec[r["id"]].append(d)
        tg = target_group(q["target"], gmap, held)
        right[r["id"]].append(d not in (None, "none") and tg is not None and gmap.get(d, d) == tg)
    calls = sum(len(v) for v in right.values())
    return {"requests": len(dec), "calls": calls, "failed": failed, "unparsed": unparsed,
            "changed": sum(len(set(v)) > 1 for v in dec.values()),
            "flipped": sum(len(set(v)) > 1 for v in right.values()),
            "accuracy": round(sum(sum(v) for v in right.values()) / calls, 4) if calls else None}


def reading(arms: dict, d=("D_a", "D_b"), s=("S_a", "S_b"), min_changed: int = MIN_CHANGED) -> str:
    """M9-S63, fixed before any run. Control first: the safe setting must change no decision in either pass."""
    if any(a not in arms for a in d + s):
        return "incomplete"
    if any(arms[a]["changed"] > 0 for a in s):
        return "the safe setting also changes diagnoses"
    c = [arms[a]["changed"] for a in d]
    if all(x >= min_changed for x in c):
        return "the bug changes diagnoses"
    if all(x == 0 for x in c):
        return "no diagnosis changes"
    return "rare"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("src")
    p.add_argument("--n", type=int, default=200)
    p.add_argument("--seed", type=int, default=20261117)
    p.add_argument("--out", required=True)
    c = sub.add_parser("score")
    c.add_argument("requests")
    c.add_argument("files", nargs="+")
    c.add_argument("--reading", action="store_true")
    a = ap.parse_args(argv)
    if a.what == "prepare":
        raw = open(a.src, "rb").read()
        doc = prepare(json.loads(raw), a.n, a.seed)
        doc["source_sha256"] = hashlib.sha256(raw).hexdigest()
        json.dump(doc, open(a.out, "w"), indent=1)
        print(json.dumps({"requests": len(doc["requests"]), "targets": collections.Counter(r["target"] for r in doc["requests"])}))
        return 0
    from bench.case_groups import load_group_map
    gmap, held = load_group_map()
    doc = json.load(open(a.requests))
    arms = {}
    for f in a.files:
        rows = [json.loads(ln) for ln in open(f) if ln.strip()]
        arms[os.path.basename(f).rsplit(".", 1)[0]] = score_arm(doc, rows, gmap, held)
    out = {"arms": arms}
    if a.reading:
        out["reading"] = reading(arms)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""M9-S234: is the default's steady difference from the one-thread answer (counted as "race" by M9-S226) deterministic,
or fixed per server session?

Per combo, a fresh session (new folder, same driver, prompts, build, arms N1 then D, 2 reps) is compared with an OLD
session of the same combo on the same board. Text level only. Over the prompts P where the OLD default's answers all
agree with each other but differ from the OLD one-thread modal answer:
  same_D   prompts whose NEW default answers all equal the OLD default's answer
  same_N1  prompts whose NEW one-thread answers all equal the OLD one-thread answer
Reading per combo (share = same_D / |P|):
  "deterministic: the default's steady difference repeats in a fresh session"   share >= 0.9
  "session-fixed: the steady difference changes between sessions"               share <= 0.5
  "mixed"                                                                        otherwise
  "no reading: too few prompts"   |P| < 5
  "no reading: invalid"           a NEW arm answered < 95 % of calls, or NEW N1 repeats on < 95 % of prompts (M9-S226's rule)
Also reported: cross_D = prompts (of all) whose NEW default modal answer differs from the OLD default modal answer.
    python -m bench.nd_s234 read <new run dir> <old dir for combo 1> [<old dir for combo 2> ...]   (combo = dir name)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from bench.nd_s226 import ANSWERED, FIX_MIN, by_prompt, load, modal

DET, FIXED, MIN_P = 0.9, 0.5, 5      # DESIGN, fixed in the M9-S234 amendment before any call


def compare(new: Path, old: Path) -> dict:
    on1, od = by_prompt(load(old / "N1.jsonl"), "text"), by_prompt(load(old / "D.jsonl"), "text")
    rn1, rd = load(new / "N1.jsonl"), load(new / "D.jsonl")
    nn1, nd = by_prompt(rn1, "text"), by_prompt(rd, "text")
    answered = [sum(r.get("status") == "ok" for r in v) / len(v) if v else 0.0 for v in (rn1, rd)]
    repeats = sum(len(set(v)) == 1 for v in nn1.values()) / len(nn1) if nn1 else 0.0
    P = [p for p in od if p in on1 and len(set(od[p])) == 1 and od[p][0] != modal(on1[p])]
    same_d = sum(1 for p in P if nd.get(p) and all(v == od[p][0] for v in nd[p]))
    same_n1 = sum(1 for p in P if nn1.get(p) and all(v == modal(on1[p]) for v in nn1[p]))
    cross = sum(1 for p in od if nd.get(p) and modal(nd[p]) != modal(od[p]))
    out = {"P": len(P), "same_D": same_d, "same_N1": same_n1, "cross_D": cross, "n": len(od),
           "answered": [round(a, 4) for a in answered], "new_N1_repeats": round(repeats, 4)}
    if min(answered) < ANSWERED or repeats < FIX_MIN:
        out["reading"] = "no reading: invalid"
    elif len(P) < MIN_P:
        out["reading"] = "no reading: too few prompts"
    else:
        s = same_d / len(P)
        out["share"] = round(s, 4)
        out["reading"] = ("deterministic: the default's steady difference repeats in a fresh session" if s >= DET else
                          "session-fixed: the steady difference changes between sessions" if s <= FIXED else "mixed")
    return out


def read(new: Path, olds: list[Path]) -> dict:
    return {o.name: (compare(new / o.name, o) if (new / o.name / "D.jsonl").exists() else {"reading": "no reading: not run"})
            for o in olds}


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "read":
        r = read(Path(a[1]), [Path(x) for x in a[2:]])
        json.dump(r, open(Path(a[1]) / "reading.json", "w"), indent=1)
        print(json.dumps(r, indent=1))
    else:
        raise SystemExit(__doc__)

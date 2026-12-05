"""M9-S231: M9-S226's Llama race shares with the chat-template date pinned (SM8650, pinned llama.cpp 99b95488c).

Same arms, prompts and race measure as M9-S226 (bench.nd_s226.combo: N1 = one HVX thread, D = default, 2 reps each);
only ND_DATE_STRING is set. Reading per combo (model__format) and level, against M9-S226's own row for that combo:
  "S226's race share holds with the date pinned"   pinned race share inside M9-S226's Wilson interval
  "S226's race share differs with the date pinned" otherwise
  "no reading: invalid"                            M9-S226's validity rule fails for the pinned combo
    python -m bench.nd_s231 read <s231 dir> <s226 dir>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from bench.nd_s226 import ANSWERED, FIX_MIN, LEVELS, combo

COMBOS = ("llama1b__Q4_0", "llama1b__Q8_0", "llama1b__F16", "llama3b__Q4_0", "llama3b__Q8_0")


def valid(c: dict) -> bool:
    return all(x >= ANSWERED for x in c["answered"].values()) and c["fix_repeats"]["text"] >= FIX_MIN


def read(run: Path, s226: Path) -> dict:
    res = {}
    for name in COMBOS:
        if not (run / name / "D.jsonl").exists():
            res[name] = {"reading": "no reading: not run"}
            continue
        p, o = combo(run / name), combo(s226 / name)
        e = {"valid": valid(p), "levels": {}}
        for lv in LEVELS:
            rp, ro = p["race"][lv], o["race"][lv]
            if not e["valid"]:
                rd = "no reading: invalid"
            elif ro["ci"][0] <= rp["share"] <= ro["ci"][1]:
                rd = "S226's race share holds with the date pinned"
            else:
                rd = "S226's race share differs with the date pinned"
            e["levels"][lv] = {"R_pinned": rp, "R_s226": ro, "reading": rd}
        res[name] = e
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "read":
        r = read(Path(a[1]), Path(a[2]))
        json.dump(r, open(Path(a[1]) / "reading.json", "w"), indent=1)
        print(json.dumps({k: ({lv: x["reading"] for lv, x in v["levels"].items()} if "levels" in v else v["reading"])
                          for k, v in r.items()}, indent=1))
    else:
        raise SystemExit(__doc__)

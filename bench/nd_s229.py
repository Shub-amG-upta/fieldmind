"""M9-S229 scorer: does the NPU race persist across decoding hyperparameters, and does the fix hold?

Arms D_a C_a C_b D_b (D = pinned default, 4 HVX threads; C = pin-hmxcap, ND_HMX_NHVX=1 = Fix A), each 20 agent prompts x 3
settings x 5 reps (ids "<prompt><L|H|U>"): L = temperature 0.3, H = 1.2 (server defaults top_k 40, top_p 0.95, min_p 0.05),
U = 0.8 with no truncation (top_k 0, top_p 1, min_p 0); seed 42 on every call. The first 2 rows of an arm are set aside
(as M9-S113). A prompt "varies" in an arm if its calls give more than one token record.
Reading per setting (registered in reports/nd/m9_cause_prereg.md, Amendment M9-S229):
  1 "the race persists at this setting"  D varies on >= 3 of 20 prompts in both D arms and C on <= 1 in both C arms
  2 "this setting hides it"              D varies on <= 1 in both D arms (and C <= 1)
  3 "the fix does not hold"              C varies on > 1 in a C arm
  4 "other"
Validity per arm: >= 95 % of its 300 calls answered; D lane log shows 4 threads; C lane log shows the 'nd hmxcap' line.
    python -m bench.nd_s229 read <out dir>
"""
from __future__ import annotations

import collections
import hashlib
import json
import re
import sys
from pathlib import Path

ARMS = ("D_a", "C_a", "C_b", "D_b")
SETTINGS = ("L", "H", "U")
MIN_VARY = 3          # registered (as M9-S113's D arms varied on 20 / 20; a clear signal)
FIX_MAX = 1           # registered (as M9-S100 / S113)
ANSWERED = 0.95
CALLS = 300


def rec(tokens: list[dict]) -> str:
    return hashlib.sha256(json.dumps(tokens, sort_keys=True).encode()).hexdigest()


def varying(rows: list[dict], level: str = "record") -> dict[str, int]:
    """Prompts (of 20) with more than one result, per setting."""
    by = collections.defaultdict(set)
    for r in rows[2:]:
        if r.get("status") != "ok":
            continue
        i = str(r["id"])
        key = rec(r.get("tokens") or []) if level == "record" else r.get("reply")
        by[i].add(key)
    out = {s: 0 for s in SETTINGS}
    for i, v in by.items():
        if i[-1] in out and len(v) > 1:
            out[i[-1]] += 1
    return out


def reading(d: dict[str, int], c: dict[str, int]) -> str:
    """d, c: {arm: prompts varying} for one setting."""
    if any(c[a] > FIX_MAX for a in c):
        return "the fix does not hold"
    if all(d[a] >= MIN_VARY for a in d):
        return "the race persists at this setting"
    if all(d[a] <= FIX_MAX for a in d):
        return "this setting hides it"
    return "other"


def valid(out: Path, arm: str, rows: list[dict]) -> list[str]:
    bad = []
    ok = sum(r.get("status") == "ok" for r in rows)
    if ok < ANSWERED * CALLS:
        bad.append(f"{arm}: {ok} of {CALLS} answered")
    lane = (out / f"{arm}.lane.log").read_text(errors="ignore") if (out / f"{arm}.lane.log").exists() else ""
    if arm.startswith("D") and not re.search(r"hwinfo: threads 4\b", lane):
        bad.append(f"{arm}: lane log does not show 4 threads")
    if arm.startswith("C") and "nd hmxcap: HMX matmuls use 1 " not in lane:
        bad.append(f"{arm}: 'nd hmxcap' line missing")
    return bad


def read(out: Path) -> dict:
    rows = {a: [json.loads(x) for x in open(out / f"{a}.jsonl") if x.strip()] if (out / f"{a}.jsonl").exists() else []
            for a in ARMS}
    bad = [b for a in ARMS for b in valid(out, a, rows[a])]
    vr = {a: varying(rows[a]) for a in ARMS}
    vt = {a: varying(rows[a], "text") for a in ARMS}
    res = {"invalid": bad, "record": vr, "text": vt, "readings": {}}
    for s in SETTINGS:
        res["readings"][s] = ("no reading: invalid (" + "; ".join(bad) + ")") if bad else reading(
            {a: vr[a][s] for a in ("D_a", "D_b")}, {a: vr[a][s] for a in ("C_a", "C_b")})
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "read":
        r = read(Path(a[1]))
        json.dump(r, open(Path(a[1]) / "reading.json", "w"), indent=1)
        print(json.dumps(r["readings"], indent=1))
    else:
        print(__doc__)

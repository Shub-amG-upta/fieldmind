"""M9-S159 (SM8650, pre-registered; runs only if M9-S154 reads "agent content is more exposed"): does the chat template carry the
agent prompts' exposure? 40 prompts (reports/data/nd_s159_prompts.json): the 20 agent prompts with the chat template and as plain
text (BOS + text, 33 tokens shorter), alternating, raw client, back to back. Arms D_a C_a C_b D_b (pin-hmxsel, default threads;
C = ND_HMX_NHVX=1 as reference); D 5 reps, C 2; first 2 calls aside.
    python -m bench.nd_s159 read <out dir> [threads]
Reading: pooled D, templated vs plain clean, two-sided Fisher p < 0.01 -> "the chat template changes the exposure" (direction
reported); else "no template effect: the agent text itself carries it". No reading unless each C arm has <= 1 of 40 prompts
varying and each D pass >= 10 of 20 templated prompts varying.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from bench.nd_s154 import reference, _ok, _rec

ALPHA = 0.01
ARMS = ("D_a", "C_a", "C_b", "D_b")


def counts(rows: list[dict], ref: dict, family: dict) -> dict:
    out = {f: {"clean": 0, "calls": 0} for f in ("templated", "plain")}
    for r in _ok(rows):
        if r["id"] in ref:
            c = out[family[r["id"]]]
            c["calls"] += 1
            c["clean"] += _rec(r) == ref[r["id"]]
    return out


def varying(rows: list[dict], family: dict, fam: str) -> int:
    by: dict = {}
    for r in _ok(rows):
        if family.get(r["id"]) == fam:
            by.setdefault(r["id"], set()).add(_rec(r))
    return sum(len(v) > 1 for v in by.values())


def read(rows: dict, family: dict) -> dict:
    from scipy.stats import fisher_exact
    ref, worst = reference(rows["C_a"], rows["C_b"])
    d_ok = all(varying(rows[a], family, "templated") >= 10 for a in ("D_a", "D_b"))
    out: dict = {"validity": {"C_fixes": worst <= 1, "D_varies": d_ok}}
    pooled = {f: {k: sum(counts(rows[a], ref, family)[f][k] for a in ("D_a", "D_b")) for k in ("clean", "calls")}
              for f in ("templated", "plain")}
    out["D"] = pooled
    if not all(out["validity"].values()):
        out["reading"] = "no reading"
        return out
    t, p = pooled["templated"], pooled["plain"]
    pv = float(fisher_exact([[t["clean"], t["calls"] - t["clean"]], [p["clean"], p["calls"] - p["clean"]]]).pvalue)
    out["p"] = pv
    if pv < ALPHA:
        d = "plain text is cleaner" if p["clean"] / p["calls"] > t["clean"] / t["calls"] else "plain text is less clean"
        out["reading"] = f"the chat template changes the exposure ({d})"
    else:
        out["reading"] = "no template effect: the agent text itself carries it"
    return out


def read_dir(d: Path, prompts: str = "reports/data/nd_s159_prompts.json") -> dict:
    family = {r["id"]: r["family"] for r in json.load(open(prompts))["requests"]}
    return read({a: [json.loads(x) for x in open(d / f"{a}.jsonl")] for a in ARMS}, family)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2])), indent=1))
    else:
        print(__doc__)

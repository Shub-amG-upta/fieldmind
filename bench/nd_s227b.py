"""M9-S227b scorer: M9-S227's readings (its r1, r2, r4, thresholds unchanged) on Genie's six prompts.

    python -m bench.nd_s227b read <out_dir>

Differences from bench.nd_s227, registered in M9-S227b's notes before any call: 6 prompts; an empty reply is not an answer;
process 2 keeps running (sequentially) after a switch, so the rows before / after the switch block are split for BOTH processes.
"""
from __future__ import annotations

import collections
import json
import os
import sys

from bench import nd_s227 as base

PROMPTS, BLOCKS, NO_SWITCH, ARMS = 6, base.BLOCKS, base.NO_SWITCH, base.ARMS


def load(out, arm, name):
    p = os.path.join(out, f"{arm}_{name}.jsonl")
    return [json.loads(ln) for ln in open(p)] if os.path.exists(p) else []


def ok(r):
    return r.get("status") == "ok" and bool((r.get("reply") or "").strip())


def changed(r, ref):
    return not ok(r) or r["reply"] != ref.get(r["id"])


def varying(rows, ref):
    return len({r["id"] for r in rows if changed(r, ref)})


def reference(arms):
    """{id: text} from R_a and R_b, and why it is not valid (empty = valid)."""
    texts, why = collections.defaultdict(set), []
    for name, rows in arms.items():
        if len({r["id"] for r in rows}) != PROMPTS:
            why.append(f"{name}: {len({r['id'] for r in rows})} prompts, not {PROMPTS}")
        for r in rows:
            if not ok(r):
                why.append(f"{name}: a call was not answered")
            texts[r["id"]].add(r.get("reply"))
    why += [f"prompt {k}: {len(v)} reference texts" for k, v in texts.items() if len(v) != 1]
    return {k: next(iter(v)) for k, v in texts.items()}, sorted(set(why))


def guard_arm(p1, p2, load_rows, ev, ref):
    sw = next((e["check"] for e in ev if e.get("switched")), NO_SWITCH)
    both = p1 + p2
    before = [r for r in both if r["block"] < sw - 1]
    after = [r for r in both if r["block"] >= sw - 1]
    switched = sw != NO_SWITCH
    return {"sw_check": sw, "exposure": sum(changed(r, ref) for r in before),
            "exposure_with_load": sum(changed(r, ref) for r in before + load_rows),
            "after_varying": varying(after, ref) if switched else None,
            "after_varying_p1": varying([r for r in after if r["slot"] == "A"], ref) if switched else None,
            "after_calls": len(after) if switched else 0,
            "canary_after_equal": next((e.get("canary_after_equal") for e in ev if e.get("switched")), None)}


def read(out):
    ref, why = reference({a: load(out, a, "1") for a in ("R_a", "R_b")})
    invalid = [f"V1 {w}" for w in why]
    for a in ARMS:
        if not os.path.exists(os.path.join(out, f"{a}.summary.json")):
            invalid.append(f"arm not finished: {a}")
            continue
        want1 = PROMPTS * (2 if a[0] == "R" else BLOCKS)
        want2 = PROMPTS * BLOCKS if a[0] in "DG" else 0
        got = len(load(out, a, "1")), len(load(out, a, "2"))
        if got != (want1, want2):
            invalid.append(f"{a}: rows {got}, not {(want1, want2)}")
        if a[0] in "GF" and len(load(out, a, "events")) != BLOCKS:
            invalid.append(f"V4 {a}: {len(load(out, a, 'events'))} guard events, not {BLOCKS}")
    if not os.path.exists(os.path.join(out, "ndguard_commit.txt")):
        invalid.append("V5 no ndguard commit recorded")
    if invalid:
        return {"invalid": invalid, "reading": "no reading: invalid (" + "; ".join(invalid) + ")"}
    d = {a: varying(load(out, a, "1") + load(out, a, "2"), ref) for a in ("D_a", "D_b")}
    g = {a: guard_arm(load(out, a, "1"), load(out, a, "2"), load(out, a, "load"), load(out, a, "events"), ref)
         for a in ("G1_a", "G1_b", "G3_a", "G3_b")}
    res = {"invalid": [], "D_prompts_varying": d, "guard": g, "R4": base.r4(d["D_a"], d["D_b"])}
    if res["R4"] == "the default repeats":
        res["R1_G1"] = res["R1_G3"] = res["R2"] = "no reading: the default did not vary"
    else:
        res["R1_G1"], res["R1_G3"] = base.r1(g["G1_a"], g["G1_b"]), base.r1(g["G3_a"], g["G3_b"])
        res["R2"] = base.r2(g["G1_a"], g["G1_b"], g["G3_a"], g["G3_b"])
    fe = load(out, "F", "events")
    pairs, fa = sum(e["canaries"] for e in fe), sum(e["canaries_differing"] for e in fe)
    res["R3"] = f"no false alarms in {pairs} checks" if fa == 0 else f"false alarms: {fa} of {pairs}"
    res["F_prompts_varying"] = varying(load(out, "F", "1"), ref)
    res["R5"] = "one process holds" if res["F_prompts_varying"] <= 1 else "one process leaks"
    return res


def main(argv=None) -> int:
    a = argv or sys.argv[1:]
    r = read(a[1])
    json.dump(r, open(os.path.join(a[1], "reading.json"), "w"), indent=1)
    print(json.dumps(r, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

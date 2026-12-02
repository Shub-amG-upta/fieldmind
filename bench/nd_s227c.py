"""M9-S227c scorer: M9-S227b's readings (M9-S227's r1 / r4 thresholds, unchanged) with the reference rule fixed, plus M9-S232's W arms.

    python -m bench.nd_s227c read <out_dir>

V1 (changed from M9-S227b, registered before any S227c call): per prompt the reference is the text that at least 3 of its 4 reference
calls (R_a + R_b, process 1, one call at a time) give; a prompt without such a text makes the run invalid. (M9-S227b required all 4 to
agree and was invalid because 1 of 12 calls, started at 65.3 C, changed.)
Readings: R1_G1 = r1(G1_a, G1_b)   R1_W = r1(W_a, W_b) (P8's trigger alone)   R4 = r4(D_a, D_b)
          R3 = canary false alarms in F   R3W = checks in F where the trigger fired with one process (trigger false alarms)
          R5 = "one process holds" if F's prompts varying <= 1, else "one process leaks"
V6: probe.json must read ok (the watcher counted 0 idle and >= 1 during one Genie call).
"""
from __future__ import annotations

import collections
import json
import os
import sys

from bench import nd_s227 as base
from bench.nd_s227b import PROMPTS, BLOCKS, NO_SWITCH, load, ok, changed, varying, guard_arm

ARMS = ("R_a", "D_a", "G1_a", "W_a", "F", "W_b", "G1_b", "D_b", "R_b")
REF_MIN = 3        # DESIGN: of the 4 reference calls per prompt; tolerates one changed call (S227b measured 1 of 12)


def reference(rows):
    """{id: text} and why it is not valid (empty = valid)."""
    by, why = collections.defaultdict(list), []
    for r in rows:
        if not ok(r):
            why.append(f"a reference call was not answered ({r['id']})")
        by[r["id"]].append(r.get("reply"))
    if len(by) != PROMPTS:
        why.append(f"{len(by)} reference prompts, not {PROMPTS}")
    ref = {}
    for k, v in by.items():
        text, n = collections.Counter(v).most_common(1)[0]
        if n >= REF_MIN and text:
            ref[k] = text
        else:
            why.append(f"prompt {k}: no text given by {REF_MIN} of {len(v)} reference calls")
    return ref, sorted(set(why))


def read(out):
    ref, why = reference(load(out, "R_a", "1") + load(out, "R_b", "1"))
    invalid = [f"V1 {w}" for w in why]
    for a in ARMS:
        if not os.path.exists(os.path.join(out, f"{a}.summary.json")):
            invalid.append(f"arm not finished: {a}")
            continue
        want = (PROMPTS * (2 if a[0] == "R" else BLOCKS), PROMPTS * BLOCKS if a[0] in "DGW" else 0)
        got = len(load(out, a, "1")), len(load(out, a, "2"))
        if got != want:
            invalid.append(f"{a}: rows {got}, not {want}")
        if a[0] in "GFW" and len(load(out, a, "events")) != BLOCKS:
            invalid.append(f"V4 {a}: {len(load(out, a, 'events'))} guard events, not {BLOCKS}")
    if not os.path.exists(os.path.join(out, "ndguard_commit.txt")):
        invalid.append("V5 no ndguard commit recorded")
    pr = os.path.join(out, "probe.json")
    if not (os.path.exists(pr) and json.load(open(pr)).get("ok")):
        invalid.append("V6 watcher probe missing or not ok")
    if invalid:
        return {"invalid": invalid, "reading": "no reading: invalid (" + "; ".join(invalid) + ")"}
    d = {a: varying(load(out, a, "1") + load(out, a, "2"), ref) for a in ("D_a", "D_b")}
    g = {a: guard_arm(load(out, a, "1"), load(out, a, "2"), load(out, a, "load"), load(out, a, "events"), ref)
         for a in ("G1_a", "G1_b", "W_a", "W_b")}
    res = {"invalid": [], "reference_calls_off_reference": sum(changed(r, ref) for r in load(out, "R_a", "1") + load(out, "R_b", "1")),
           "D_prompts_varying": d, "D_calls_changed": {a: sum(changed(r, ref) for r in load(out, a, "1") + load(out, a, "2")) for a in d},
           "guard": g, "R4": base.r4(d["D_a"], d["D_b"])}
    if res["R4"] == "the default repeats":
        res["R1_G1"] = res["R1_W"] = "no reading: the default did not vary"
    else:
        res["R1_G1"], res["R1_W"] = base.r1(g["G1_a"], g["G1_b"]), base.r1(g["W_a"], g["W_b"])
    fe = load(out, "F", "events")
    pairs, fa = sum(e.get("canaries", 0) for e in fe), sum(e.get("canaries_differing", 0) for e in fe)
    res["R3"] = f"no false alarms in {pairs} checks" if fa == 0 else f"false alarms: {fa} of {pairs}"
    tf = sum(1 for e in fe if e.get("trigger"))
    res["R3W"] = f"no trigger false alarms in {len(fe)} checks" if tf == 0 else f"trigger false alarms: {tf} of {len(fe)}"
    res["F_prompts_varying"] = varying(load(out, "F", "1"), ref)
    res["R5"] = "one process holds" if res["F_prompts_varying"] <= 1 else "one process leaks"
    res["reading"] = {k: res[k] for k in ("R1_G1", "R1_W", "R3", "R3W", "R4", "R5")}
    return res


def main(argv=None) -> int:
    a = argv or sys.argv[1:]
    r = read(a[1])
    json.dump(r, open(os.path.join(a[1], "reading.json"), "w"), indent=1)
    print(json.dumps(r, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

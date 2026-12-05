"""M9-S227 scorer (registered: reports/nd/m9_cause_prereg.md, "Amendment M9-S227"). Readings R1-R5 and validity V1-V6.

    python -m bench.nd_s227 read <out_dir>

Changed call = a call whose reply text differs from the reference text of its prompt (R_a and R_b, one process; they must give
one text per prompt and agree), or a call that did not return ok. Same thresholds as M9-S183 (the llama.cpp guard run).
"""
from __future__ import annotations

import collections
import json
import os
import sys

BLOCKS = 10
NO_SWITCH = BLOCKS + 1
ARMS = ["R_a", "D_a", "G1_a", "G3_a", "F", "G3_b", "G1_b", "D_b", "R_b"]


def rows(out: str, arm: str, proc: int) -> list[dict]:
    p = os.path.join(out, f"{arm}_{proc}.jsonl")
    return [json.loads(ln) for ln in open(p)] if os.path.exists(p) else []


def events(out: str, arm: str) -> list[dict]:
    p = os.path.join(out, f"{arm}.events.jsonl")
    return [json.loads(ln) for ln in open(p)] if os.path.exists(p) else []


def reference(ra: list[dict], rb: list[dict]) -> tuple[dict, list[str]]:
    """{id: text} from the two one-process reference arms, and the reasons it is not valid (empty = valid)."""
    reasons, ref = [], {}
    for name, rs in (("R_a", ra), ("R_b", rb)):
        t = collections.defaultdict(set)
        for r in rs:
            if r.get("status") != "ok":
                reasons.append(f"{name}: a call did not return ok")
            t[str(r["id"])].add(r.get("reply"))
        if len(t) != 20:
            reasons.append(f"{name}: {len(t)} prompts, not 20")
        if any(len(v) != 1 for v in t.values()):
            reasons.append(f"{name}: a prompt has more than one text")
        for k, v in t.items():
            if len(v) == 1:
                txt = next(iter(v))
                if k in ref and ref[k] != txt:
                    reasons.append(f"R_a and R_b disagree on prompt {k}")
                ref.setdefault(k, txt)
    return ref, sorted(set(reasons))


def changed(r: dict, ref: dict) -> bool:
    return r.get("status") != "ok" or r.get("reply") != ref.get(str(r["id"]))


def varying(rs: list[dict], ref: dict) -> int:
    return len({str(r["id"]) for r in rs if changed(r, ref)})


def guard_arm(p1: list[dict], p2: list[dict], ev: list[dict], ref: dict) -> dict:
    sw = next((e["check"] for e in ev if e.get("switched")), NO_SWITCH)
    sw_block = sw - 1
    # process 2 runs its own blocks (not in step with process 1) and is stopped at the switch: all its calls are before it
    before = [r for r in p1 if r["block"] < sw_block] + p2
    after = [r for r in p1 if r["block"] >= sw_block]
    return {"sw_check": sw, "exposure": sum(changed(r, ref) for r in before),
            "after_varying": varying(after, ref) if sw != NO_SWITCH else None,
            "after_calls": len(after) if sw != NO_SWITCH else 0,
            "canary_after_equal": next((e.get("canary_after_equal") for e in ev if e.get("switched")), None)}


def r1(a: dict, b: dict) -> str:
    if a["sw_check"] == NO_SWITCH or b["sw_check"] == NO_SWITCH or a["after_varying"] >= 3 or b["after_varying"] >= 3:
        return "the guard does not work"
    if a["sw_check"] <= 2 and b["sw_check"] <= 2 and a["after_varying"] <= 1 and b["after_varying"] <= 1:
        return "the guard works"
    return "partial"


def r2(g1a: dict, g1b: dict, g3a: dict, g3b: dict) -> str:
    pa, pb = (g3a["sw_check"], g1a["sw_check"]), (g3b["sw_check"], g1b["sw_check"])
    if pa[0] > pa[1] or pb[0] > pb[1]:
        return "3 canaries do not help"
    if pa[0] < pa[1] or pb[0] < pb[1]:
        return "3 canaries detect earlier"
    return "no difference shown"


def r4(da: int, db: int) -> str:
    if da >= 3 and db >= 3:
        return "the default varies"
    if da <= 1 and db <= 1:
        return "the default repeats"
    return "partly"


def read(out: str) -> dict:
    ref, why = reference(rows(out, "R_a", 1), rows(out, "R_b", 1))
    invalid = [f"V1 {w}" for w in why]
    summ = {a: json.load(open(os.path.join(out, f"{a}.summary.json"))) for a in ARMS
            if os.path.exists(os.path.join(out, f"{a}.summary.json"))}
    missing = [a for a in ARMS if a not in summ]
    if missing:
        invalid.append(f"arms not run: {missing}")
    for a, s in summ.items():
        if s.get("watchdog"):
            invalid.append(f"V6 {a}: watchdog tripped")
    for a in summ:
        p = os.path.join(out, f"{a}.npu.tsv")
        if not os.path.exists(p):
            invalid.append(f"V3 {a}: no npu.tsv")
            continue
        bad = [ln.split("\t")[0] for ln in open(p) if ln.strip() and ln.split("\t")[1] != "1"]
        if bad:
            invalid.append(f"V3 {a}: runner log without NPU use: {bad[:3]}")
    for a in ("G1_a", "G1_b", "G3_a", "G3_b", "F"):
        if a in summ and len(events(out, a)) != BLOCKS:
            invalid.append(f"V4 {a}: {len(events(out, a))} guard events, not {BLOCKS}")
    if not os.path.exists(os.path.join(out, "ndguard_commit.txt")):
        invalid.append("V5 no ndguard commit recorded")
    res = {"invalid": invalid}
    if invalid:
        res["reading"] = "no reading: invalid (" + "; ".join(invalid) + ")"
        return res
    d = {a: varying(rows(out, a, 1) + rows(out, a, 2), ref) for a in ("D_a", "D_b")}
    g = {a: guard_arm(rows(out, a, 1), rows(out, a, 2), events(out, a), ref) for a in ("G1_a", "G1_b", "G3_a", "G3_b")}
    fe = events(out, "F")
    res.update({"D_prompts_varying": d, "guard": g, "R4": r4(d["D_a"], d["D_b"])})
    if res["R4"] == "the default repeats":
        res["R1_G1"] = res["R1_G3"] = res["R2"] = "no reading: the default did not vary"
    else:
        res["R1_G1"] = r1(g["G1_a"], g["G1_b"])
        res["R1_G3"] = r1(g["G3_a"], g["G3_b"])
        res["R2"] = r2(g["G1_a"], g["G1_b"], g["G3_a"], g["G3_b"])
    pairs = sum(e["canaries"] for e in fe)
    fa = sum(e["canaries_differing"] for e in fe)
    res["R3"] = f"no false alarms in {pairs} checks" if fa == 0 else f"false alarms: {fa} of {pairs}"
    fv = varying(rows(out, "F", 1), ref)
    res["F_prompts_varying"] = fv
    res["R5"] = "one process holds" if fv <= 1 else "one process leaks"
    return res


def main(argv=None) -> int:
    a = argv or sys.argv[1:]
    if a[0] == "read":
        r = read(a[1])
        json.dump(r, open(os.path.join(a[1], "reading.json"), "w"), indent=1)
        print(json.dumps(r, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

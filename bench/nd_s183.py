"""M9-S183 / M9-S184 scorer: ndguard end to end on the released fix kit (amendment M9-S183, reports/nd/m9_cause_prereg.md; written before any row).

Arms (palindromic): C_a D_a G1_a G3_a G1c_a | G1c_b G3_b G1_b D_b C_b, 5 blocks of the 20 agent prompts each (100 calls). C = fix all session, no guard;
D = default, no guard; G1 / G3 = default start with the guard (one / three canaries); G1c = fix on from the start with the guard (false alarms).
Per arm <arm>.jsonl (rows carry "block"), <arm>.events.jsonl (the guard's events), <arm>.seg<k>.lane.log (one per server start), and in the directory
driver_checks.json {"pkg_ok": {arm: bool}, "ndguard_commit": str, "ndguard_clean": bool}.
"Changed" = the call's full record (token ids and log-probabilities) differs from its prompt's fix record (C_a and C_b, which must agree); a call
without a record differs. No calls are set aside: the warm-up calls were sent outside the arm's rows.

    python -m bench.nd_s183 read results/nd/m9_s183_sm8650 4        (8 Gen 3)
    python -m bench.nd_s183 read results/nd/m9_s184_sm8750 6        (8 Elite)
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "ndguard"))
from ndguard import verify  # noqa: E402  (the released code is the code that is scored)

from bench.nd_s172 import record  # noqa: E402

ARMS = ("C_a", "D_a", "G1_a", "G3_a", "G1c_a", "G1c_b", "G3_b", "G1_b", "D_b", "C_b")
BLOCKS, PROMPTS = 5, 20
NEVER = BLOCKS + 1        # sw_check of an arm whose guard never switched
WORKS_CHECK = 2           # registered R1 (as M9-S162): switch at the first or second check ...
WORKS_AFTER = 1           # ... and at most one prompt varying afterwards
BAD_AFTER = 3             # three or more prompts varying after the switch: does not work
VARIES_MIN = 3            # registered R4: both D arms >= 3 prompts varying
REPEAT_MAX = 1            # registered R4 / R5: <= 1


def load(path: Path) -> list[dict]:
    return [json.loads(x) for x in open(path) if x.strip()] if path.exists() else []


def fix_reference(c_a: list[dict], c_b: list[dict]) -> tuple[dict, bool]:
    ref: dict = {}
    for r in c_a + c_b:
        k = record(r)
        if k is not None:
            ref.setdefault(r["id"], set()).add(k)
    ok = bool(ref) and all(len(v) == 1 for v in ref.values()) and len(ref) == PROMPTS
    return {i: next(iter(v)) for i, v in ref.items() if len(v) == 1}, ok


def is_changed(r: dict, ref: dict) -> bool:
    return record(r) != ref.get(r["id"])


def varying_prompts(rows: list[dict]) -> int:
    recs: dict = {}
    for r in rows:
        recs.setdefault(r["id"], set()).add(record(r))
    return sum(len(v) > 1 for v in recs.values())


def guard_arm(rows: list[dict], events: list[dict], ref: dict) -> dict:
    sw = next((e["block"] for e in events if e.get("switched")), None)
    before = [r for r in rows if sw is None or r["block"] < sw]
    after = [r for r in rows if sw is not None and r["block"] >= sw]
    return {"sw_check": NEVER if sw is None else sw + 1, "switched": sw is not None,
            "exposure": sum(is_changed(r, ref) for r in before), "exposure_blocks": len({r["block"] for r in before}),
            "after_varying": None if sw is None else len({r["id"] for r in after if is_changed(r, ref)}),
            "pairs_checked": sum(e.get("canaries", 1) for e in events), "pairs_differing": sum(e.get("canaries_differing", 0 if e.get("canary_equal", True) else 1) for e in events),
            "events": len(events), "restarts": sum(bool(e.get("switched")) for e in events)}


def r1(a: dict, b: dict) -> str:
    arms = (a, b)
    if any(not x["switched"] or x["after_varying"] >= BAD_AFTER for x in arms):
        return "the guard does not work"
    if all(x["sw_check"] <= WORKS_CHECK and x["after_varying"] <= WORKS_AFTER for x in arms):
        return "the guard works"
    return "partial"


def r2(g1a: dict, g1b: dict, g3a: dict, g3b: dict) -> str:
    pairs = [(g3a["sw_check"], g1a["sw_check"]), (g3b["sw_check"], g1b["sw_check"])]
    if any(g3 > g1 for g3, g1 in pairs):
        return "3 canaries do not help"
    if all(g3 <= g1 for g3, g1 in pairs) and any(g3 < g1 for g3, g1 in pairs):
        return "3 canaries detect earlier"
    return "no difference shown"


def score(rows: dict, events: dict, lanes: dict, threads: int, checks: dict) -> dict:
    out: dict = {"arms": {}}
    ref, ref_ok = fix_reference(rows["C_a"], rows["C_b"])
    expect_fix0 = {a: a.startswith(("C", "G1c")) for a in ARMS}              # the fix is on at the first start
    val = {"V1_fix_records_agree": ref_ok, "V2_package_equals_manifest": all(checks.get("pkg_ok", {}).get(a) is True for a in ARMS),
           "V5_ndguard_commit_clean": bool(checks.get("ndguard_commit")) and checks.get("ndguard_clean") is True}
    v3, v4 = True, True
    for a in ARMS:
        segs = lanes[a]                                                    # list of lane-log texts, one per server start
        nsw = sum(bool(e.get("switched")) for e in events[a])
        guarded = a.startswith("G")
        v4 &= (len(events[a]) == BLOCKS if guarded else True) and len(segs) == 1 + (nsw if guarded else 0)
        for k, txt in enumerate(segs):
            want_fix = expect_fix0[a] if k == 0 else True
            from bench.nd_s135 import threads_ok
            v = verify.check_startup(txt, want_fix=want_fix)
            v3 &= v["ok"] and threads_ok(txt, threads)
    val["V3_lane_logs"], val["V4_events_match_restarts"] = v3, v4
    out["validity"] = val
    stats = {}
    for a in ARMS:
        rs = rows[a]
        base = {"calls": len(rs), "failed": sum(r.get("status") != "ok" for r in rs), "prompts_varying": varying_prompts(rs),
                "median_s": round(statistics.median(r["latency_ms"] for r in rs if r.get("latency_ms")) / 1000, 3) if any(r.get("latency_ms") for r in rs) else None}
        stats[a] = base | (guard_arm(rs, events[a], ref) if a.startswith("G") else {})
    out["arms"] = stats
    if not all(val.values()):
        out["reading"] = "no reading: invalid (" + ", ".join(k for k, ok in val.items() if not ok) + ")"
        return out
    dv = [stats["D_a"]["prompts_varying"], stats["D_b"]["prompts_varying"]]
    out["R4_baseline"] = "the default varies" if min(dv) >= VARIES_MIN else "the default repeats" if max(dv) <= REPEAT_MAX else "partly"
    out["R5_kit"] = "the kit's fix holds" if max(stats["C_a"]["prompts_varying"], stats["C_b"]["prompts_varying"]) <= REPEAT_MAX else "the kit's fix leaks"
    n = stats["G1c_a"]["pairs_checked"] + stats["G1c_b"]["pairs_checked"]
    k = stats["G1c_a"]["pairs_differing"] + stats["G1c_b"]["pairs_differing"]
    out["R3_false_alarms"] = f"no false alarms in {n} checks" if k == 0 else f"false alarms: {k} of {n}"
    if out["R4_baseline"] == "the default repeats":
        out["R1_G1"] = out["R1_G3"] = out["R2"] = "no reading: the default did not vary"
    else:
        out["R1_G1"], out["R1_G3"] = r1(stats["G1_a"], stats["G1_b"]), r1(stats["G3_a"], stats["G3_b"])
        out["R2"] = r2(stats["G1_a"], stats["G1_b"], stats["G3_a"], stats["G3_b"])
    out["reading"] = f"G1: {out['R1_G1']}; G3: {out['R1_G3']}; {out['R2']}; {out['R3_false_alarms']}; {out['R4_baseline']}; {out['R5_kit']}"
    return out


def read_dir(d: Path, threads: int) -> dict:
    rows = {a: load(d / f"{a}.jsonl") for a in ARMS}
    events = {a: load(d / f"{a}.events.jsonl") for a in ARMS}
    lanes = {a: [p.read_text(errors="replace") for p in sorted(d.glob(f"{a}.seg*.lane.log"), key=lambda p: int(p.name.split(".seg")[1].split(".")[0]))] for a in ARMS}
    chk = json.load(open(d / "driver_checks.json")) if (d / "driver_checks.json").exists() else {}
    return score(rows, events, lanes, threads, chk)


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3])), indent=1))
    else:
        print(__doc__)

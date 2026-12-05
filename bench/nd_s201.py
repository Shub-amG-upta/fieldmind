"""M9-S201 (D2): guard v2 on the 8 Gen 3 (amendment M9-S201, reports/nd/m9_cause_prereg.md; written before any call).

M9-S183's design, arms and readings with two changes: (1) the canary is prompt 17 of nd_m9_first20.json, chosen by the registered rule
(earliest median first change across M9-S183's D_a and D_b: call 17 in both; v1 used prompt 0); (2) besides the check before each block
of 20, one extra check the first time cpu_max_c reaches 60.0 C in a session (tested between calls).

Because a check can now fall inside a block, the runner marks every row with `after_switch` and every event with its `trigger`
(block | temp). Scoring is M9-S183's (`nd_s183.r1/r2`, the same constants) with two definitions adapted to that: sw_check = the
1-based index of the first switching check among the session's checks (block and temperature checks alike), and the rows before
or after the switch are taken from `after_switch`, not from the block number.

    python -m bench.nd_s201_run ... (runner)        python -m bench.nd_s201 read <dir>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from bench import nd_s183 as V1

CANARY_ID = "17"        # registered rule applied to M9-S183's D_a / D_b (run note 1)
TEMP_CHECK_C = 60.0     # registered
ARMS = V1.ARMS


def guard_arm(rows: list[dict], events: list[dict], ref: dict) -> dict:
    sw = next((i for i, e in enumerate(events) if e.get("switched")), None)
    before = [r for r in rows if not r.get("after_switch")]
    after = [r for r in rows if r.get("after_switch")]
    return {"sw_check": V1.NEVER if sw is None else sw + 1, "switched": sw is not None,
            "switch_trigger": None if sw is None else events[sw].get("trigger"),
            "exposure": sum(V1.is_changed(r, ref) for r in before),
            "after_varying": None if sw is None else len({r["id"] for r in after if V1.is_changed(r, ref)}),
            "checks": len(events), "temp_checks": sum(e.get("trigger") == "temp" for e in events),
            "pairs_differing": sum(e.get("canaries_differing", 0 if e.get("canary_equal", True) else 1) for e in events)}


def score(rows: dict, events: dict) -> dict:
    ref, ok = V1.fix_reference(rows["C_a"], rows["C_b"])
    arms = {a: guard_arm(rows[a], events[a], ref) for a in ARMS if a[:2] in ("G1", "G3")}
    complete = all(len(rows[a]) == V1.BLOCKS * V1.PROMPTS for a in ARMS)
    d = [V1.varying_prompts(rows[a]) for a in ("D_a", "D_b")]
    val = {"fix_records_agree": ok, "complete": complete, "default_varies": min(d) >= V1.VARIES_MIN}
    out = {"validity": val, "arms": arms, "default_varying": d,
           "false_alarms_fixed_server": sum(arms[a]["switched"] for a in ("G1c_a", "G1c_b"))}
    if not all(val.values()):
        out["reading"] = "no reading: invalid (" + ", ".join(k for k, v in val.items() if not v) + ")"
        return out
    out["R1_G1"] = V1.r1(arms["G1_a"], arms["G1_b"])
    out["R1_G3"] = V1.r1(arms["G3_a"], arms["G3_b"])
    out["R2"] = V1.r2(arms["G1_a"], arms["G1_b"], arms["G3_a"], arms["G3_b"])
    out["reading"] = f"G1: {out['R1_G1']}; G3: {out['R1_G3']}; {out['R2']}; false alarms on a fixed server: {out['false_alarms_fixed_server']}"
    return out


def read_dir(d: Path) -> dict:
    rows = {a: V1.load(d / f"{a}.jsonl") for a in ARMS}
    events = {a: V1.load(d / f"{a}.events.jsonl") for a in ARMS}
    return score(rows, events)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2])), indent=1))
    else:
        print(__doc__)

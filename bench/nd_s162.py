"""M9-S162 (1.5, adaptive determinism; pre-registered in reports/nd/m9_cause_prereg.md, "Amendments M9-S160 to M9-S163").
Per arm: <arm>.events.jsonl, one line per block: {"block": k, "canary_equal": bool, "switched": bool, "canary_after_equal": bool|None}
(switched = the server was restarted with the cap after this block's canary pair), and <arm>.jsonl, the block calls with a "block" field.
Arms AD_a / AD_b start at the default, AC_a / AC_b start capped (and must never switch).
    python -m bench.nd_s162 read <out dir>
Reading: "adaptive works" if in both AD arms the switch is at block 0 or 1 (the first or second canary pair) and, after it, <= 1 prompt
varies (calls of the blocks from the switch on, at least 2 blocks); "adaptive does not work" if an AD arm never switches or >= 3
prompts still vary after the switch; else "partial". AC switches are reported as false alarms.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

MAX_SWITCH_BLOCK, WORKS_MAX_VARYING, FAILS_MIN_VARYING, MIN_BLOCKS_AFTER = 1, 1, 3, 2
ARMS = ("AD_a", "AC_a", "AC_b", "AD_b")


def first_switch(events: list[dict]):
    for e in events:
        if e["switched"]:
            return e["block"]
    return None


def varying_after(rows: list[dict], start: int) -> tuple[int, int]:
    """(prompts whose token record differs between calls, blocks counted) over the blocks >= start."""
    by: dict = {}
    blocks = set()
    for r in rows:
        if r["block"] >= start and r.get("status") == "ok" and r.get("tokens"):
            by.setdefault(r["id"], set()).add(json.dumps(r["tokens"], sort_keys=True))
            blocks.add(r["block"])
    return sum(len(v) > 1 for v in by.values()), len(blocks)


def arm_summary(events: list[dict], rows: list[dict], threads_ok: bool = True) -> dict:
    sw = first_switch(events)
    out = {"switch_block": sw, "switches": sum(e["switched"] for e in events), "threads_ok": threads_ok}
    if sw is not None:
        out["varying_after"], out["blocks_after"] = varying_after(rows, sw)
    return out


def read(arms: dict[str, dict]) -> dict:
    out = {"arms": arms, "false_alarms": {a: arms[a]["switches"] for a in ("AC_a", "AC_b")}}
    if not all(arms[a]["threads_ok"] for a in ARMS):
        out["reading"] = "no reading (thread count)"
        return out
    verdicts = []
    for a in ("AD_a", "AD_b"):
        s = arms[a]
        if s["switch_block"] is None:
            verdicts.append("fails")
        elif s.get("blocks_after", 0) < MIN_BLOCKS_AFTER:
            verdicts.append("no reading")
        elif s["varying_after"] >= FAILS_MIN_VARYING:
            verdicts.append("fails")
        elif s["switch_block"] <= MAX_SWITCH_BLOCK and s["varying_after"] <= WORKS_MAX_VARYING:
            verdicts.append("works")
        else:
            verdicts.append("partial")
    if "no reading" in verdicts:
        out["reading"] = "no reading (too few blocks after the switch)"
    elif "fails" in verdicts:
        out["reading"] = "adaptive does not work"
    elif verdicts == ["works", "works"]:
        out["reading"] = "adaptive works"
    else:
        out["reading"] = "partial"
    return out


def read_dir(d: Path, threads: int = 4) -> dict:   # threads: 4 (M9-S162, SM8650) or 6 (M9-S170, SM8750)
    arms = {}
    for a in ARMS:
        ev = [json.loads(x) for x in open(d / f"{a}.events.jsonl")]
        rows = [json.loads(x) for x in open(d / f"{a}.jsonl")]
        logs = [x.read_text(errors="replace") for x in sorted(d.glob(f"{a}.seg*.lane.log"))]   # one log per server start
        arms[a] = arm_summary(ev, rows, bool(logs) and all(f"hwinfo: threads {threads}" in t for t in logs))
    return read(arms)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 4), indent=1))
    else:
        print(__doc__)

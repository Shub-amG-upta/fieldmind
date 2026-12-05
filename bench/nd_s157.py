"""M9-S157 (SM8750, pre-registered): is M9-S136's remainder the output head? and M9-S158 (both chips): does the repeat-counter
path work on the device? Package pin-wqsel2 (pin-wqonce + '+'-joined ND_HMX_MATCH + ND_WQ_SELFTEST).
Arms (palindromic): D (nothing), O (ND_HMX_NHVX=1 ND_HMX_MATCH=token_embd), FO (ND_HMX_NHVX=1 ND_HMX_MATCH=ffn+token_embd),
C (ND_HMX_NHVX=1), as D_a O_a FO_a C_a C_b FO_b O_b D_b; 20 agent prompts x 5; first 2 calls aside. S158: arm T (ND_WQ_SELFTEST=1).
    python -m bench.nd_s157 read <out dir> [threads]
Per class X in {O, FO}: "fixes it" (<= 1 prompt varying in both passes), "does not fix it" (share < 0.95 in both), else "partly".
Reading: FO fixes it and O does not -> "the remainder is the output head, together with the ffn matmuls"; O fixes it ->
"the output head alone carries it"; FO does not fix it -> "the remainder lies outside the ffn and output-head matmuls"; else
"partly". No reading unless D varies (>= 10 / 20 in each D pass) and C fixes it. S158: "the counter path works" if the T arm's
lane log has an 'nd wqdup' line with run >= 1, else "the counter path does not report".
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from bench.nd_s135 import arm_stats, threads_ok, D_MIN_VARYING, FIX_MAX_VARYING, SHARE_FAIL, _SEL

ARMS = ("D_a", "O_a", "FO_a", "C_a", "C_b", "FO_b", "O_b", "D_b")
MATCH = {"O": ("token_embd",), "FO": ("ffn", "token_embd")}
_DUP = re.compile(r"nd wqdup: run (\d+) any (\d+)")


def sel_ok(log_text: str, parts: tuple[str, ...]) -> bool:
    """Every capped weight's name contains one of the parts, and no uncapped one does; at least one of each."""
    lines = _SEL.findall(log_text)
    capped = {n for n, _, _, c in lines if c == "capped"}
    uncapped = {n for n, _, _, c in lines if c == "uncapped"}
    hit = lambda n: any(p in n for p in parts)
    return bool(capped) and bool(uncapped) and all(hit(n) for n in capped) and not any(hit(n) for n in uncapped)


def _cls(a: dict, b: dict) -> str:
    if a["varying"] <= FIX_MAX_VARYING and b["varying"] <= FIX_MAX_VARYING:
        return "fixes it"
    if a["share"] < SHARE_FAIL and b["share"] < SHARE_FAIL:
        return "does not fix it"
    return "partly"


def read(stats: dict, sel: dict | None = None, threads: dict | None = None) -> dict:
    sel, threads = sel or {}, threads or {}
    void = [a for a in ARMS if a in sel and not sel[a]]
    d_ok = all(stats[a]["varying"] >= D_MIN_VARYING for a in ("D_a", "D_b"))
    c_ok = all(stats[a]["varying"] <= FIX_MAX_VARYING for a in ("C_a", "C_b"))
    bad = [a for a in ARMS if a in threads and not threads[a]]
    out: dict = {"arms": stats, "void_arms": void, "validity": {"D_varies": d_ok, "C_fixes": c_ok, "threads_ok": not bad}}
    if not (d_ok and c_ok) or bad:
        out["reading"] = "no reading"
        return out
    cls = {x: ("void" if f"{x}_a" in void or f"{x}_b" in void else _cls(stats[f"{x}_a"], stats[f"{x}_b"])) for x in MATCH}
    out["class"] = cls
    if "void" in cls.values():
        out["reading"] = "void class arm"
    elif cls["O"] == "fixes it":
        out["reading"] = "the output head alone carries it"
    elif cls["FO"] == "fixes it":
        out["reading"] = "the remainder is the output head, together with the ffn matmuls"
    elif cls["FO"] == "does not fix it":
        out["reading"] = "the remainder lies outside the ffn and output-head matmuls"
    else:
        out["reading"] = "partly: FO " + cls["FO"] + ", O " + cls["O"]
    return out


def selftest(log_text: str) -> str:
    m = _DUP.findall(log_text)
    return "the counter path works" if m and int(m[-1][0]) >= 1 else "the counter path does not report"


def read_dir(d: Path, want_threads: int) -> dict:
    stats, sel, thr = {}, {}, {}
    for a in ARMS:
        if not (d / f"{a}.jsonl").exists():
            continue
        stats[a] = arm_stats([json.loads(x) for x in open(d / f"{a}.jsonl")])
        log = (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else ""
        thr[a] = threads_ok(log, want_threads)
        if a.split("_")[0] in MATCH:
            sel[a] = sel_ok(log, MATCH[a.split("_")[0]])
    out = read(stats, sel, thr) if len(stats) == len(ARMS) else {"reading": "S157 arms not run on this board"}
    t = d / "T.lane.log"
    out["S158"] = selftest(t.read_text(errors="replace")) if t.exists() else "not run"
    return out


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 6), indent=1))
    else:
        print(__doc__)

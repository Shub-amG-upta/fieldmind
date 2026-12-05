"""M9-S135 / M9-S136 (pre-registered, reports/nd/m9_cause_prereg.md): which HMX matmuls carry the race. Arms D (no cap),
A (cap attn only), F (cap ffn only), C (cap every HMX matmul), two passes each; first 2 calls of a session set aside.
    python -m bench.nd_s135 read <out dir>        (reads D_a..D_b .jsonl and .lane.log in that folder)
Reading per class X in {A, F}: "fixes it" if <= 1 prompt varies in both passes, "does not fix it" if the bit-identical share
< 0.95 in both passes, else "partly"; no reading unless D varies (>= 10 / 20 prompts in each D pass) and C fixes it.
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

SKIP = 2
D_MIN_VARYING, FIX_MAX_VARYING, SHARE_FAIL = 10, 1, 0.95
ARMS = ("D_a", "A_a", "F_a", "C_a", "C_b", "F_b", "A_b", "D_b")
MATCH = {"A": "attn", "F": "ffn"}
_SEL = re.compile(r"nd hmxsel: (\S+) rows=(\d+) threads=(\d+) (capped|uncapped)")


def _key(r: dict) -> str:
    return json.dumps(r.get("tokens"), sort_keys=True)


def arm_stats(rows: list[dict]) -> dict:
    """Varying prompts (record and text), bit-identical share, median call, over the calls after the first SKIP."""
    from bench.nd_probs import jitter
    kept = [r for r in rows[SKIP:] if r.get("status") == "ok" and r.get("tokens")]
    rec, txt, by = {}, {}, {}
    for r in kept:
        rec.setdefault(r["id"], []).append(_key(r))
        txt.setdefault(r["id"], set()).add(r.get("reply"))
        by.setdefault(r["id"], []).append(r)
    # share: M9-S85's measure, bench.nd_probs' position-level bit-identical share (positions where every call has the
    # same tokens so far, whose chosen-token logprob is identical across the calls). call_share: calls whose record
    # equals their prompt's first kept record (reported only).
    same = sum(sum(k == ks[0] for k in ks) for ks in rec.values())
    lat = [r["latency_ms"] for r in rows if r.get("latency_ms")]
    return {"calls": len(kept), "failed": sum(r.get("status") != "ok" for r in rows),
            "varying": sum(len(set(ks)) > 1 for ks in rec.values()),
            "text_varying": sum(len(s) > 1 for s in txt.values()),
            "share": jitter(by)["share_bit_identical"] if kept else None,
            "call_share": round(same / len(kept), 4) if kept else None,
            "median_s": round(statistics.median(lat) / 1000, 3) if lat else None}


def sel_check(log_text: str, match: str) -> dict:
    """Validity (iv): the "nd hmxsel" lines show capped and uncapped weights; every capped one contains the match and
    every uncapped one does not."""
    lines = _SEL.findall(log_text)
    capped = {n for n, _, _, c in lines if c == "capped"}
    uncapped = {n for n, _, _, c in lines if c == "uncapped"}
    ok = bool(capped) and bool(uncapped) and all(match in n for n in capped) and not any(match in n for n in uncapped)
    return {"ok": ok, "capped": sorted(capped), "uncapped": sorted(uncapped)}


def threads_ok(log_text: str, want: int) -> bool:
    m = re.search(r"hwinfo: threads (\d+)", log_text)
    return bool(m) and int(m.group(1)) == want


def read(stats: dict[str, dict], sel: dict[str, dict] | None = None, threads: dict[str, bool] | None = None) -> dict:
    sel, threads = sel or {}, threads or {}
    out: dict = {"arms": stats, "void_arms": []}
    for a in ARMS:
        if a[0] in MATCH and a in sel and not sel[a]["ok"]:
            out["void_arms"].append(a)
    bad_threads = [a for a in ARMS if a in threads and not threads[a]]
    d_ok = all(stats[a]["varying"] >= D_MIN_VARYING for a in ("D_a", "D_b"))
    c_ok = all(stats[a]["varying"] <= FIX_MAX_VARYING for a in ("C_a", "C_b"))
    out["validity"] = {"D_varies": d_ok, "C_fixes": c_ok, "threads_ok": not bad_threads}
    if not (d_ok and c_ok) or bad_threads:
        out["reading"] = "no reading"
        return out
    cls = {}
    for x in MATCH:
        pa, pb = stats[f"{x}_a"], stats[f"{x}_b"]
        if f"{x}_a" in out["void_arms"] or f"{x}_b" in out["void_arms"]:
            cls[x] = "void"
        elif pa["varying"] <= FIX_MAX_VARYING and pb["varying"] <= FIX_MAX_VARYING:
            cls[x] = "fixes it"
        elif pa["share"] < SHARE_FAIL and pb["share"] < SHARE_FAIL:
            cls[x] = "does not fix it"
        else:
            cls[x] = "partly"
    out["class"] = {MATCH[x]: v for x, v in cls.items()}
    fixes = [MATCH[x] for x, v in cls.items() if v == "fixes it"]
    if "void" in cls.values():
        out["reading"] = "void class arm: " + ", ".join(MATCH[x] for x, v in cls.items() if v == "void")
    elif len(fixes) == 1:
        out["reading"] = f"the race sits in the {fixes[0]} HMX matmuls"
    elif len(fixes) == 2:
        out["reading"] = "capping either class removes it (contention between concurrent HMX work, not one operation)"
    elif all(v == "does not fix it" for v in cls.values()):
        out["reading"] = "it needs both capped (or lies in the remaining HMX matmuls)"
    else:
        out["reading"] = "partly: " + ", ".join(f"{MATCH[x]} {v}" for x, v in cls.items())
    return out


def read_dir(d: Path, want_threads: int) -> dict:
    stats, sel, thr = {}, {}, {}
    for a in ARMS:
        stats[a] = arm_stats([json.loads(x) for x in open(d / f"{a}.jsonl")])
        log = (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else ""
        thr[a] = threads_ok(log, want_threads)
        if a[0] in MATCH:
            sel[a] = sel_check(log, MATCH[a[0]])
    r = read(stats, sel, thr)
    r["hmxsel"] = sel
    return r


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 4), indent=1))
    else:
        print(__doc__)

"""M9-S177 scorer: stale-read detector at the HMX output copy (amendment M9-S177, reports/nd/m9_cause_prereg.md; written before any row).

Arms C_a T_a D_a S0_a S60_a | S60_b S0_b D_b C_b (every arm ND_NOPIPE=1). "Changed" = full record differs from the fix record (C_a, C_b),
first SKIP calls of each arm and failed calls set aside. Per call stale counts come from the lane log: call i spans from its
`processing task` line to the next one; its counts = last `nd stale: chunks` line inside the span minus the last one before it.
Readings: validity V1-V5, perturbation, reading 1 (link), reading 2 (shape), reading 3 (wait), exactly as registered.

    python -m bench.nd_s177 read results/nd/m9_s177_sm8650        (8 Gen 3, 4 threads)
    python -m bench.nd_s177 read results/nd/m9_s177_sm8750 6      (8 Elite, 6 threads)
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

from bench.nd_s172 import SKIP, record, reference

ARMS = ("C_a", "T_a", "D_a", "S0_a", "S60_a", "S60_b", "S0_b", "D_b", "C_b")
MIN_CHANGED = 10        # registered: fewer changed S0 calls -> no reading 1
LINK_SHARE = 0.5        # registered: P(stale event | changed) must reach this
ALPHA = 0.05
PARTIAL_MAX = 512       # registered: median elements per stale tile below this -> "partial landing"
WHOLE_MIN = 922         # registered: at or above this (90 % of 1,024) -> "whole tiles"
MIN_VARYING = 3         # registered V3: prompts varying (of 20) in D and S0 arms
WANT_BITS = {"C": 16384, "T": 49152, "D": 0, "S0": 16384, "S60": 16384}
WANT_LINE = {"S60": 256}
WANT_THREADS = 4

_START = re.compile(r"processing task, is_child")
_CTR = re.compile(r"nd stale: chunks (\d+) stale_chunks (\d+) stale_elems (\d+) stale_tiles (\d+) pass2_elems (\d+) skipped (\d+) "
                  r"first ([0-9a-f]{8}) ([0-9a-f]{8}) ([0-9a-f]{8})")
_SET = re.compile(r"nd stale: ND_STALE=\S+ ND_STALE_SELFTEST=\S+ bits=(\d+)")
_PIPE = re.compile(r"nd pipe: ND_NOPIPE=\S+ \(pipeline (forced off|as solved)\)")
_LINE = re.compile(r"nd line: ND_LINE=\S+ bits=(\d+)")
_HW = re.compile(r"hwinfo: threads (\d+)")
KEYS = ("chunks", "stale_chunks", "stale_elems", "stale_tiles", "pass2_elems", "skipped")


def cls_of(arm: str) -> str:
    return arm.split("_")[0]


def ctr(line: str) -> dict | None:
    m = _CTR.search(line)
    if not m:
        return None
    d = {k: int(m.group(i + 1)) for i, k in enumerate(KEYS)}
    d["first"] = m.group(7)
    return d


def per_call(lane: str) -> list[dict]:
    """One dict per call (stale_elems, stale_tiles, pass2_elems differences), in lane-log order."""
    calls, prev, cur, inside = [], {k: 0 for k in KEYS}, None, False
    def close():
        nonlocal prev
        last = cur if cur is not None else prev
        calls.append({k: last[k] - prev[k] for k in ("stale_elems", "stale_tiles", "pass2_elems")})
        prev = last
    for line in lane.splitlines():
        if _START.search(line):
            if inside:
                close()
            inside, cur = True, None
            continue
        c = ctr(line)
        if c is not None:
            if inside:
                cur = c
            else:
                prev = c          # a line before the first call belongs to no call
    if inside:
        close()
    return calls


def changed_flags(rows: list[dict], ref: dict) -> list[int | None]:
    out = []
    for i, r in enumerate(rows):
        k = record(r)
        out.append(None if (i < SKIP or k is None or r["id"] not in ref) else int(k != ref[r["id"]]))
    return out


def _fisher_less(a1: int, n1: int, a2: int, n2: int) -> float:
    """One-sided p that group 1's rate is lower than group 2's."""
    from scipy.stats import fisher_exact
    return float(fisher_exact([[a1, n1 - a1], [a2, n2 - a2]], alternative="less").pvalue)


def _fisher_greater(a1: int, n1: int, a2: int, n2: int) -> float:
    from scipy.stats import fisher_exact
    return float(fisher_exact([[a1, n1 - a1], [a2, n2 - a2]], alternative="greater").pvalue)


def flags_ok(lane: str, arm: str, threads: int = WANT_THREADS) -> bool:
    c = cls_of(arm)
    s, p, l, h = _SET.findall(lane), _PIPE.findall(lane), _LINE.findall(lane), _HW.findall(lane)
    if not s or not p or not h:
        return False
    return (all(int(b) == WANT_BITS[c] for b in s) and all(x == "forced off" for x in p)
            and all(int(b) == WANT_LINE.get(c, 0) for b in l) and all(int(t) == threads for t in h))


def score(rows: dict[str, list[dict]], lanes: dict[str, str], threads: int = WANT_THREADS) -> dict:
    from bench.nd_s135 import arm_stats
    out: dict = {}
    ref = reference([rows["C_a"], rows["C_b"]])
    calls = {a: per_call(lanes[a]) for a in ARMS}
    st = {a: arm_stats(rows[a]) for a in ARMS}
    selftest = any((c := ctr(l)) is not None and c["first"] == "80000000" and c["stale_elems"] >= 1 for l in lanes["T_a"].splitlines())
    v = {"V1_selftest_seen": selftest,
         "V2_fix_reads_zero": sum(c["stale_elems"] for a in ("C_a", "C_b") for c in calls[a]) == 0,
         "V3_race_present": all(st[a]["varying"] >= MIN_VARYING for a in ("D_a", "D_b", "S0_a", "S0_b")),
         "V4_flags": all(flags_ok(lanes[a], a, threads) for a in ARMS),
         "V5_calls_attributed": all(len(calls[a]) == len(rows[a]) for a in ARMS)}
    out["validity"] = v
    if not all(v.values()):
        out["reading"] = "no reading: invalid (" + ", ".join(k for k, ok in v.items() if not ok) + ")"
        return out

    def pairs(arms):
        res = []
        for a in arms:
            ch = changed_flags(rows[a], ref)
            res += [(c, calls[a][i]) for i, c in enumerate(ch) if c is not None]
        return res
    d, s0, s60 = pairs(("D_a", "D_b")), pairs(("S0_a", "S0_b")), pairs(("S60_a", "S60_b"))
    dc, s0c = sum(c for c, _ in d), sum(c for c, _ in s0)
    p_pert = _fisher_less(s0c, len(s0), dc, len(d))
    moved = len(s0) > 0 and len(d) > 0 and (s0c / len(s0)) < 0.5 * (dc / len(d)) and p_pert < ALPHA
    out["perturbation"] = {"D": [dc, len(d)], "S0": [s0c, len(s0)], "p_one_sided": p_pert,
                           "reading": "the detector moves the race" if moved else "not moved"}
    ev = lambda x: int(x["stale_elems"] > 0)                                  # noqa: E731
    ch_n = s0c; ch_ev = sum(ev(x) for c, x in s0 if c); un_n = len(s0) - s0c; un_ev = sum(ev(x) for c, x in s0 if not c)
    r1: dict = {"changed": ch_n, "changed_with_event": ch_ev, "unchanged": un_n, "unchanged_with_event": un_ev}
    if ch_n < MIN_CHANGED:
        r1["reading"] = "no reading: too few changed calls"
    elif ch_ev == 0:
        r1["reading"] = "not visible at the output copy"
    else:
        p = _fisher_greater(ch_ev, ch_n, un_ev, un_n); r1["p_one_sided"] = p
        r1["reading"] = ("the race is a stale read at the output copy" if p < ALPHA and ch_ev / ch_n >= LINK_SHARE else "partly")
    out["reading1_link"] = r1

    def shape(ps):
        per = [x["stale_elems"] / x["stale_tiles"] for _, x in ps if x["stale_elems"] > 0 and x["stale_tiles"] > 0]
        p2 = [x for _, x in ps if x["stale_elems"] > 0]
        return {"events": len(p2), "median_elems_per_tile": statistics.median(per) if per else None,
                "share_pass2": (sum(x["pass2_elems"] > 0 for x in p2) / len(p2)) if p2 else None}
    sh0, sh60 = shape(s0), shape(s60)
    if r1["reading"] == "the race is a stale read at the output copy":
        m = sh0["median_elems_per_tile"]
        sh0["reading"] = "partial landing" if m < PARTIAL_MAX else "whole tiles" if m >= WHOLE_MIN else "mixed"
        e0, e60 = sum(ev(x) for _, x in s0), sum(ev(x) for _, x in s60)
        p3 = _fisher_less(e60, len(s60), e0, len(s0))
        out["reading3_wait"] = {"S0_events": [e0, len(s0)], "S60_events": [e60, len(s60)], "p_one_sided": p3,
                                "reading": "the wait reduces stale reads" if p3 < ALPHA else "not shown", "S60_shape": sh60}
    out["reading2_shape"] = sh0
    out["registered"] = not moved      # if the detector moves the race, readings 1-3 are post hoc only
    out["reading"] = (("post hoc only: " if moved else "") + r1["reading"])
    return out


def read_dir(d: Path, threads: int = WANT_THREADS) -> dict:
    rows = {a: [json.loads(x) for x in open(d / f"{a}.jsonl") if x.strip()] for a in ARMS}
    lanes = {a: (d / f"{a}.lane.log").read_text(errors="replace") for a in ARMS}
    return score(rows, lanes, threads)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else WANT_THREADS), indent=1))
    else:
        print(__doc__)

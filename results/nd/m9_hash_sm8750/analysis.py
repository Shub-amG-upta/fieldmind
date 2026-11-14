"""Amendment M9-19 (reports/nd/m9_cause_prereg.md): the hash test. Reads a lane log of the probe build and the arm's
nd_probs rows, and finds where, in execution order, the first bit differs between repeat calls of the same prompt.

    python analysis.py <arm prefix>...   e.g. results/nd/m9_hash_sm8750/H6 (reads H6.lane.log and H6.jsonl)
    python analysis.py --selftest
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

KINDS = {0: "act", 1: "wt", 2: "sc", 3: "out_hmx", 4: "out_used", 5: "dst", 6: "njobs"}
SET_ASIDE = 2          # the session's first two calls (M9-16 rule)
OPTRACE = 16384        # trace events per thread per batch (the arm's GGML_HEXAGON_OPTRACE)
RE_CALL = re.compile(r"new prompt, n_ctx_slot")
RE_BATCH = re.compile(r"profile-op OPBATCH\|.*?evt-cnt ([0-9,]+)")
RE_OP = re.compile(r"profile-op (?!OPBATCH)([^|]+)\|([^|]*)\|([^|]*)\|")
RE_EVT = re.compile(r"trace-evt UNKNOWN: thread (\d+) info (\d+) start (\d+)")
READINGS = {1: "HMX inputs vary: activation staging", 2: "HMX inputs vary: weight dequantisation",
            3: "HMX inputs vary: scales", 4: "HMX result varies for identical inputs",
            5: "HMX store not complete when read", 6: "Output copy or conversion",
            7: "Outside the HMX matrix multiply"}


def parse(text: str) -> dict:
    """{'calls': [[batch, ...], ...], 'overflow': bool}; batch = {'ops': [(name, names, dims)], 'ev': [(kind, op, val)]}.
    Batches before the first request (warm-up, graph reservation) are dropped."""
    calls, cur, batch, overflow = [], None, None, False
    for line in text.splitlines():
        if RE_CALL.search(line):
            cur = []; calls.append(cur); batch = None; continue
        m = RE_BATCH.search(line)
        if m:
            cnt = [int(x) for x in m.group(1).split(",")]
            overflow |= any(c >= OPTRACE for c in cnt)
            batch = {"ops": [], "ev": []}
            if cur is not None:
                cur.append(batch)
            continue
        if batch is None:
            continue
        m = RE_OP.search(line)
        if m:
            batch["ops"].append((m.group(1), m.group(2), m.group(3))); continue
        m = RE_EVT.search(line)
        if m and m.group(1) == "0":
            info, val = int(m.group(2)), int(m.group(3))
            batch["ev"].append(((info >> 12) & 7, info & 0xFFF, val))
    return {"calls": calls, "overflow": overflow}


def flat(call: list) -> list:
    return [(b, k, op, v) for b, bt in enumerate(call) for (k, op, v) in bt["ev"]]


def first_diff(ref: list, other: list):
    """first index where the two event sequences differ (in value or in structure), or None"""
    for i, (a, b) in enumerate(zip(ref, other)):
        if a != b:
            return i
    return None if len(ref) == len(other) else min(len(ref), len(other))


def classify(ref_call, oth_call, b: int, op: int) -> dict:
    ra = {k: v for (k, o, v) in ref_call[b]["ev"] if o == op}
    rb = {k: v for (k, o, v) in oth_call[b]["ev"] if o == op} if b < len(oth_call) else {}
    D = {k for k in set(ra) | set(rb) if ra.get(k) != rb.get(k)}
    hmx = any(k in ra for k in (0, 1, 2, 3, 4))
    if not hmx:
        r = 7
    elif 0 in D: r = 1
    elif 1 in D: r = 2
    elif 2 in D: r = 3
    elif 3 in D and 4 in D: r = 4
    elif (3 in D) != (4 in D): r = 5
    else: r = 6
    name = ref_call[b]["ops"][op] if op < len(ref_call[b]["ops"]) else None
    return {"reading_no": r, "reading": READINGS[r] + (f": {name[0]}" if r == 7 and name else ""),
            "batch": b, "op": op, "op_name": name, "kinds_differing": sorted(KINDS[k] for k in D)}


def per_prompt(parsed: dict, rows: list) -> dict:
    calls = parsed["calls"]
    out = {"n_calls_log": len(calls), "n_rows": len(rows), "prompts": {}}
    if len(calls) != len(rows):
        out["error"] = "log calls and result rows differ in number"; return out
    by = {}
    for i, (c, r) in enumerate(zip(calls, rows)):
        if i >= SET_ASIDE:
            by.setdefault(r["id"], []).append(c)
    for pid, cs in by.items():
        ref = flat(cs[0]); best = None
        for c in cs[1:]:
            i = first_diff(ref, flat(c))
            if i is not None and (best is None or i < best[0]):
                best = (i, c)
        if best is None:
            out["prompts"][pid] = {"kept_calls": len(cs), "events": len(ref), "differs": False}; continue
        i, c = best
        b, k, op, _ = ref[i] if i < len(ref) else flat(c)[i]
        out["prompts"][pid] = {"kept_calls": len(cs), "events": len(ref), "differs": True, "position": i,
                               "first_kind": KINDS[k]} | classify(cs[0], c, b, op)
    return out


def arm(prefix: str) -> dict:
    p = Path(prefix)
    parsed = parse(p.with_suffix(".lane.log").read_text(errors="replace"))
    rows = [json.loads(l) for l in p.with_suffix(".jsonl").read_text().splitlines() if l.strip()]
    res = per_prompt(parsed, rows)
    res["overflow"] = parsed["overflow"]
    try:
        from bench.nd_probs import analyse
        a = analyse(rows[SET_ASIDE:]); res["share_bit_identical_primary"] = list(a.values())[0]["jitter"]["share_bit_identical"]
    except Exception as e:  # noqa: BLE001 - reported, not hidden
        res["share_error"] = str(e)[:200]
    pr = [v for v in res["prompts"].values() if v.get("differs")]
    res["any_event_differs"] = bool(pr)
    if pr:
        first = min(pr, key=lambda v: (v["batch"], v["op"]))
        res["first_divergence"] = {k: first[k] for k in ("reading", "batch", "op", "op_name", "kinds_differing", "first_kind")}
        res["prompts_agree"] = len({v["reading_no"] for v in pr}) == 1
    return res


def verdict(h6: dict, h1: dict) -> str:
    if h6.get("overflow") or h1.get("overflow"): return "not read: a trace buffer overflowed (V3)"
    if "error" in h6 or "error" in h1: return "not read: calls and rows do not match"
    if h1["any_event_differs"]: return "not read: the control H1 differs (V1, probe unreliable)"
    s = h6.get("share_bit_identical_primary")
    if s is None: return "not read: H6 share missing"
    if s >= 0.95: return "probe perturbs (V2): H6 no longer varies"
    if not h6["any_event_differs"]: return "probe blind (V2): reading 8, no event differs before the replies split"
    return h6["first_divergence"]["reading"]


def selftest() -> int:
    fails = 0
    def check(name, ok):
        nonlocal fails; print(("PASS " if ok else "FAIL ") + name); fails += 0 if ok else 1
    def log(calls, cnt=10):
        L = ["0.0 I srv warm", "D ggml-hex: s profile-op OPBATCH|----|n-ops 2|evt-cnt 3,0|----|----|usec 1",
             "D ggml-hex: s trace-evt UNKNOWN: thread 0 info 5 start 9"]
        for evs in calls:
            L.append("I slot operator(): id 0 | task 1 | new prompt, n_ctx_slot = 4096")
            L.append(f"D ggml-hex: s profile-op OPBATCH|----|n-ops 2|evt-cnt {cnt},0,0|----|----|usec 1")
            L += ["D ggml-hex: s profile-op MUL_MAT|a x b|3072x512|f32|", "D ggml-hex: s profile-op ADD|a|3072x512|f32|"]
            L += [f"D ggml-hex: s trace-evt UNKNOWN: thread 0 info {(k << 12) | op} start {v}" for k, op, v in evs]
        return "\n".join(L)
    base = [(0, 0, 11), (1, 0, 12), (2, 0, 13), (3, 0, 14), (4, 0, 15), (6, 0, 4), (5, 0, 16), (5, 1, 17)]
    def mod(k, op, v): return [(kk, oo, v if (kk, oo) == (k, op) else vv) for kk, oo, vv in base]
    rows = [{"id": "p0"}] * 2 + [{"id": "p0"}] * 3
    def run(third):
        return per_prompt(parse(log([base, base, base, base, third])), rows)["prompts"]["p0"]
    check("identical calls: no difference", not run(base)["differs"])
    check("act differs -> reading 1", run(mod(0, 0, 99))["reading_no"] == 1)
    check("wt differs -> reading 2", run(mod(1, 0, 99))["reading_no"] == 2)
    both = [(k, o, 99 if k in (3, 4) else v) for k, o, v in base]
    check("out_hmx and out_used differ -> reading 4", run(both)["reading_no"] == 4)
    check("only out_used differs -> reading 5", run(mod(4, 0, 99))["reading_no"] == 5)
    check("only dst of the HMX op differs -> reading 6", run(mod(5, 0, 99))["reading_no"] == 6)
    r7 = run(mod(5, 1, 99))
    check("dst of a non-HMX op differs -> reading 7 naming ADD", r7["reading_no"] == 7 and r7["reading"].endswith("ADD"))
    check("set-aside calls are ignored", not per_prompt(parse(log([mod(0, 0, 1), mod(1, 0, 1), base, base, base])), rows)["prompts"]["p0"]["differs"])
    check("warm-up batch before the first call is dropped", len(parse(log([base]))["calls"][0]) == 1)
    check("overflow detected", parse(log([base], cnt=OPTRACE))["overflow"])
    check("call/row count mismatch is an error", "error" in per_prompt(parse(log([base] * 4)), rows))
    h = lambda d, s=0.1: {"overflow": False, "any_event_differs": d, "share_bit_identical_primary": s,
                          "first_divergence": {"reading": "X"}}
    check("verdict: control differs -> not read", verdict(h(True), h(True)).startswith("not read: the control"))
    check("verdict: H6 repeatable -> probe perturbs", verdict(h(True, 0.99), h(False)).startswith("probe perturbs"))
    check("verdict: no event differs -> probe blind", verdict(h(False), h(False)).startswith("probe blind"))
    check("verdict: normal -> reading", verdict(h(True), h(False)) == "X")
    n = 15
    print(f"{n - fails} passed, {fails} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    res = {Path(a).name: arm(a) for a in sys.argv[1:]}
    if {"H6", "H1"} <= set(res):
        res["verdict"] = verdict(res["H6"], res["H1"])
    print(json.dumps(res, indent=1, default=str))

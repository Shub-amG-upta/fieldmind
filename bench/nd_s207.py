"""M9-S207: long answers (amendment M9-S207, reports/nd/m9_cause_prereg.md; written before any S207 call).

ST-1's 12 prompts (reports/data/nd_stress_ids.json), Llama 3.2 3B Q4_0, greedy, seed 0, no prompt cache, top-20 log-probabilities,
**256 answer tokens** (ST-1 and every earlier screen: 16), 10 repeats per arm (120 calls), arms D_a C_a C_b D_b (D = pinned package,
default threads; C = pin-hmxcap with ND_HMX_NHVX=1), one server start per arm after the board's cool gate. Calls through
bench.nd_stress.run with bench.nd_shape_run.N_PREDICT set to 256 for this process only.

    python -m bench.nd_s207 run <arm> <out dir> [--url URL]
    python -m bench.nd_s207 score <out dir>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from bench.nd_s203v2 import mann_whitney_less

N_PREDICT, REPS, N_PROMPTS = 256, 10, 12
ARMS = ("D_a", "C_a", "C_b", "D_b")
VARIES_MIN, REPEAT_MAX = 3, 1        # prompt levels as M9-S185 / S194 ("varies" >= 3, "repeats" <= 1 of 12)
PROMPTS = "reports/data/nd_stress_ids.json"
EARLY = 16                           # the old screens' answer length


def toks(r: dict) -> list[int]:
    return [t["id"] for t in r.get("tokens") or []]


def first_diff(a: list[int], b: list[int]) -> int | None:
    for i in range(max(len(a), len(b))):
        if (a[i] if i < len(a) else None) != (b[i] if i < len(b) else None):
            return i
    return None


def gap(t: dict) -> float | None:
    v = sorted((x for x in (t.get("top") or {}).values() if x is not None), reverse=True)   # run note: null log-probs excluded
    return v[0] - v[1] if len(v) >= 2 else None


def arm_stats(rows: list[dict]) -> dict:
    by: dict = {}
    for r in rows:
        if r.get("status") == "ok" and r.get("tokens"):
            by.setdefault(r["id"], []).append(r)
    varying, late_only, firsts, first_gaps, all_gaps = 0, 0, [], [], []
    for pid, rs in by.items():
        ref = toks(rs[0])
        fs = [f for f in (first_diff(ref, toks(r)) for r in rs[1:]) if f is not None]
        for r in rs:
            all_gaps += [g for g in (gap(t) for t in r["tokens"]) if g is not None]
        if fs:
            varying += 1
            f = min(fs); firsts.append(f)
            late_only += f >= EARLY
            for r in rs:
                if first_diff(ref, toks(r)) == f:          # a repeat that departs from the first one at the earliest point
                    gs = [g for g in (gap(rs[0]["tokens"][f]) if f < len(rs[0]["tokens"]) else None,
                                      gap(r["tokens"][f]) if f < len(r["tokens"]) else None) if g is not None]
                    if gs:
                        first_gaps.append(min(gs))
                    break
    ok = sum(1 for r in rows if r.get("status") == "ok")
    null_top = sum(any(x is None for x in (t.get("top") or {}).values()) for r in rows for t in (r.get("tokens") or []))
    return {"calls": len(rows), "ok": ok, "prompts": len(by), "varying": varying, "varying_only_after_16": late_only,
            "first_divergence_tokens": sorted(firsts), "tokens_with_null_top": null_top,
            "first_gaps": first_gaps, "all_gaps": all_gaps}


def level(a: int, b: int) -> str:
    return "varies" if min(a, b) >= VARIES_MIN else "repeats" if max(a, b) <= REPEAT_MAX else "partly"


def score(rows: dict[str, list[dict]]) -> dict:
    st = {a: arm_stats(rows.get(a, [])) for a in ARMS}
    valid = all(s["calls"] == N_PROMPTS * REPS and s["ok"] >= 0.99 * N_PROMPTS * REPS and s["prompts"] == N_PROMPTS for s in st.values())
    out = {"arms": {a: {k: v for k, v in s.items() if k not in ("first_gaps", "all_gaps")} for a, s in st.items()}, "valid": valid}
    if not valid:
        out["reading"] = "no reading: invalid"
        return out
    d, c = level(st["D_a"]["varying"], st["D_b"]["varying"]), level(st["C_a"]["varying"], st["C_b"]["varying"])
    out["R1"] = ("long answers vary and the cap holds" if d == "varies" and c == "repeats" else
                 "long answers vary and the cap does not hold" if d == "varies" and c != "repeats" else
                 "no reading: the default did not vary")
    fg = st["D_a"]["first_gaps"] + st["D_b"]["first_gaps"]; ag = st["D_a"]["all_gaps"] + st["D_b"]["all_gaps"]
    p = mann_whitney_less(fg, ag)
    med = lambda v: sorted(v)[len(v) // 2] if v else None
    out["R2"] = {"n_first": len(fg), "median_gap_first": med(fg), "median_gap_all": med(ag), "p_one_sided": p,
                 "reading": "divergence starts at near-ties" if fg and p < 0.05 else "no near-tie signal" if fg else "no reading"}
    out["reading"] = f"{out['R1']}; {out['R2']['reading']}"
    return out


def load(d: Path) -> dict:
    return {a: [json.loads(x) for x in open(d / f"{a}.jsonl") if x.strip()] if (d / f"{a}.jsonl").exists() else [] for a in ARMS}


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("arm", choices=ARMS); r.add_argument("out", type=Path); r.add_argument("--url", default="http://127.0.0.1:8080")
    s = sub.add_parser("score"); s.add_argument("out", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "score":
        print(json.dumps(score(load(a.out)), indent=1)); return 0
    from bench import nd_shape_run as R, nd_stress
    R.N_PREDICT = N_PREDICT
    a.out.mkdir(parents=True, exist_ok=True)
    p = a.out / f"{a.arm}.jsonl"
    if p.exists():
        print(f"{p} exists: an arm is never overwritten"); return 1
    doc = json.load(open(PROMPTS)); assert len(doc["requests"]) == N_PROMPTS
    print(json.dumps(nd_stress.run(doc, a.url, a.arm, REPS, str(p), "npu")))
    return 0


if __name__ == "__main__":
    sys.exit(main())

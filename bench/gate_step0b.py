"""Gate step 0b (reports/gate_step0b_prereg.md): the real saving, the code trick, the gate's accuracy, and the energy.

    python bench/gate_step0b.py [--energy-j-per-call J] [--out f.json]

From the saved board dev runs (the same runs as stage 0) and the echo replay's request prompts:
(a) calls: every diagnostician call the agent made, counted as the distinct (side, evidence tick) answers its merge
    records show fresh, checked against the run's own `diag_calls`; each call's regime is the one recorded at its
    evidence tick. The gate would skip the calls made on clear ticks.
(b) code trick: on the echo requests whose tick is scored and unsure, the first case line of the request's own prompt
    that is not a flat case (`merge_rules.flat_case_ids` of that plant's library), against the published answer.
(c) gate estimate: on every scored tick, the published answer on unsure ticks and the code-only answer on clear ticks,
    against the published answer everywhere.
(d) energy: skipped calls x J per call (fuel-gauge readings as read; the J value is passed in and recorded).
Synthetic plants; model calls ran on the board.
"""
from __future__ import annotations

import argparse
import collections
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench import evaluator as EV  # noqa: E402
from bench import echo_test as ET  # noqa: E402
from bench import gate_stage0 as G  # noqa: E402
from fieldmind.multi.merge_rules import flat_case_ids  # noqa: E402

FOLDERS = ("results/benchmarks/bevideas_A1", "results/benchmarks/cranfield_dev_v3", "results/benchmarks/af_tep_v3_board")
LIBRARY = {"boiler": "data/kb/case_library.json", "cranfield": "data/kb_cranfield/case_library.json",
           "tep": "data/kb_tep/case_library.json"}
BUILD_SAVING = 0.20     # DESIGN (range 0.10-0.30), gate_step0b_prereg.md: share of calls the gate removes
TRICK_CLOSE, TRICK_WORSE = -0.02, -0.05   # DESIGN, gate_step0b_prereg.md


def regime_at(a: dict) -> str:
    rules = [c for c in ((a.get("multi") or {}).get("compact") or []) if c.get("agent") == "rule"]
    return rules[-1].get("regime") if rules else "no_rule_record"


def calls(run: dict) -> list[dict]:
    """One record per diagnostician call: the distinct fresh (side, evidence tick) answers in the merge records."""
    by_tick = {a["tick"]: a for a in run["assessments"]}
    seen = set()
    for a in run["assessments"]:
        for c in ((a.get("multi") or {}).get("compact") or []):
            if c.get("agent") != "merge":
                continue
            reused = set(c.get("reused") or [])
            ev = c.get("evidence_ticks") or []
            for i, side in enumerate(c.get("order") or []):
                if side in reused:
                    continue
                t = ev[i] if i < len(ev) else (ev[-1] if ev else a["tick"])
                seen.add((side, t))
    return [{"side": s, "evidence_tick": t, "regime": regime_at(by_tick[t]) if t in by_tick else "unknown"}
            for s, t in sorted(seen, key=lambda x: (x[1], x[0]))]


def code_answer(a: dict) -> str | None:
    det = ((a.get("multi") or {}).get("deterministic") or {}).get("rank1")
    if det:
        return det
    brk = a.get("belief_ranking") or []
    return brk[0]["case_ref"] if brk else None


def trick(prompt: str, flats: frozenset, fallback: str | None) -> str | None:
    lines = ET.case_lines(prompt)
    for k in sorted(lines):
        if lines[k] not in flats:
            return lines[k]
    return fallback


def _truth(run: dict):
    gt = run["ground_truth"]
    target = gt.get("root_cause_id")
    if target in (None, "NONE"):
        return None
    gmap, held, held_ids = EV._groups(gt.get("asset", "boiler"))
    tgroup = held.get(target) if target in held_ids else gmap.get(target, target)
    return None if tgroup is None else (gmap, tgroup, gt.get("fault_onset_t") or 0, float(gt.get("tick_period_s", 30.0)))


def analyse(runs: dict, requests: list[dict], flats_by_asset: dict, j_per_call: float | None) -> dict:
    # (a) calls and the saving
    per_run, all_calls = {}, []
    for ep, run in runs.items():
        cs = calls(run)
        per_run[ep] = {"counted": len(cs), "diag_calls": run.get("diag_calls")}
        all_calls += cs
    n = len(all_calls)
    by_reg = collections.Counter(c["regime"] for c in all_calls)
    skipped = by_reg.get("clear", 0)
    ticks_total = sum(len(r["assessments"]) for r in runs.values())
    a_out = {"calls": n, "by_regime": dict(by_reg), "skipped_by_gate": skipped,
             "saving_share": round(skipped / n, 4) if n else None,
             "count_check": {"runs": len(per_run), "equal": sum(v["counted"] == v["diag_calls"] for v in per_run.values()),
                             "differ": {k: v for k, v in per_run.items() if v["counted"] != v["diag_calls"]}},
             "ticks": ticks_total}
    # (c) gate estimate over every scored tick
    recs = []
    for ep, run in runs.items():
        tr = _truth(run)
        if tr is None:
            continue
        gmap, tgroup, onset, tick_s = tr
        for a in run["assessments"]:
            if a["tick"] * tick_s < onset or not a["hypotheses"]:
                continue
            pub = float(gmap.get(a["hypotheses"][0].get("case_ref")) == tgroup)
            gate = pub if G.klass(regime_at(a)) == "unsure" else float(gmap.get(code_answer(a)) == tgroup)
            recs.append({"episode": ep, "agent": gate, "code": pub})      # diff_ci gives agent - code = gate - published
    c_out = G.diff_ci(recs)
    # (b) the code trick on the echo requests that are scored and unsure
    trk = []
    for q in requests:
        run = runs.get(q["episode"])
        tr = _truth(run) if run else None
        if tr is None:
            continue
        gmap, tgroup, onset, tick_s = tr
        a = {x["tick"]: x for x in run["assessments"]}.get(int(q["evidence_tick"]))
        if a is None or a["tick"] * tick_s < onset or not a["hypotheses"] or G.klass(regime_at(a)) != "unsure":
            continue
        t_ans = trick(q["prompt"], flats_by_asset[q["asset"]], code_answer(a))
        trk.append({"episode": q["episode"], "agent": float(gmap.get(t_ans) == tgroup),
                    "code": float(gmap.get(a["hypotheses"][0].get("case_ref")) == tgroup)})   # trick - published
    b_out = G.diff_ci(trk)
    if b_out["ci95"] is None:
        b_read = "incomplete"
    elif b_out["diff"] >= TRICK_CLOSE and b_out["ci95"][0] >= TRICK_WORSE:
        b_read = "the code trick matches the agent"
    elif b_out["diff"] <= TRICK_WORSE and b_out["ci95"][1] < 0:
        b_read = "the agent (with the LLM) beats the code trick"
    else:
        b_read = "undetermined"
    # (d) energy
    d_out = {"j_per_call": j_per_call,
             "saved_j_total": round(skipped * j_per_call, 3) if j_per_call is not None else None,
             "saved_j_per_tick": round(skipped * j_per_call / ticks_total, 5) if j_per_call is not None and ticks_total else None,
             "label": "fuel-gauge reading as read (failed validity probe); follows call time"}
    decision = ("build stage 1" if (a_out["saving_share"] or 0) >= BUILD_SAVING or b_read == "the code trick matches the agent"
                else "stop: write up stage 0")
    return {"a_calls": a_out, "b_trick": dict(b_out, reading=b_read), "c_gate_minus_always": c_out,
            "d_energy": d_out, "decision": decision}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--requests", default="reports/data/echo_requests.json")
    ap.add_argument("--energy-j-per-call", type=float, default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    runs = {}
    for f in FOLDERS:
        for p in sorted(Path(f).glob("*_multi.run.json.gz")):
            r = json.load(gzip.open(p))
            runs[r["ground_truth"]["episode_id"]] = r
    flats = {k: flat_case_ids(json.loads(Path(v).read_text())["cases"]) for k, v in LIBRARY.items()}
    out = analyse(runs, json.load(open(a.requests))["requests"], flats, a.energy_j_per_call)
    out["flat_cases"] = {k: sorted(v) for k, v in flats.items()}
    s = json.dumps(out, indent=1)
    if a.out:
        Path(a.out).write_text(s)
    print(s)
    return 0


if __name__ == "__main__":
    sys.exit(main())

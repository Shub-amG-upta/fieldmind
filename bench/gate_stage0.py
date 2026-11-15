"""Gate stage 0 (reports/gate_stage0_prereg.md): does the model's input help where the code is unsure?

    python bench/gate_stage0.py results/benchmarks/bevideas_A1 results/benchmarks/cranfield_dev_v3 \
        results/benchmarks/af_tep_v3_board [--out f.json]

Reads saved board dev runs of the deployed agent (multi, hybrid merge rule, Llama 3.2 3B on the NPU). Per scored tick
(the evaluator's rule: fault onset onward, hypotheses present):
- **regime:** the agent's own, as recorded by the merge rule at that tick (`multi.compact`, agent "rule");
- **agent:** 1 if the published rank-1 case is in the true case's look-alike group;
- **code:** the code-only ranking's tie-fair group credit, `bench.evaluator`'s belief_group_tiefair for that tick: the
  share of belief's tied top set that lies in the true group.
The difference agent - code is averaged per regime class, with 95% intervals from resampling episodes. No plant data is
read beyond the saved runs (synthetic plants); the model ran on the board.
"""
from __future__ import annotations

import argparse
import collections
import gzip
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench import evaluator as EV  # noqa: E402

UNSURE = ("tie", "weak")       # merge_rules.regime: the ticks where the hybrid rule lets the model lead
HELPS, NOTHING = 0.05, 0.02    # DESIGN, reports/gate_stage0_prereg.md
BOOT, SEED = 2000, 20261111


def tick_records(run: dict) -> list[dict]:
    gt = run["ground_truth"]
    target = gt.get("root_cause_id")
    if target in (None, "NONE"):
        return []
    gmap, held, held_ids = EV._groups(gt.get("asset", "boiler"))
    tgroup = held.get(target) if target in held_ids else gmap.get(target, target)
    if tgroup is None:
        return []
    onset = gt.get("fault_onset_t") or 0
    tick_s = float(gt.get("tick_period_s", 30.0))
    out = []
    for a in run["assessments"]:
        if a["tick"] * tick_s < onset or not a["hypotheses"]:
            continue
        rules = [c for c in ((a.get("multi") or {}).get("compact") or []) if c.get("agent") == "rule"]
        regime = rules[-1].get("regime") if rules else "no_rule_record"
        agent = float(gmap.get(a["hypotheses"][0].get("case_ref")) == tgroup)
        brk = a.get("belief_ranking") or []
        top = [b for b in brk if brk and b["log_odds"] == brk[0]["log_odds"]]
        code = (sum(gmap.get(b.get("case_ref")) == tgroup for b in top) / len(top)) if top else 0.0
        out.append({"episode": gt["episode_id"], "asset": gt.get("asset", "boiler"), "tick": a["tick"],
                    "regime": regime, "agent": agent, "code": code})
    return out


def load(folders: list[str]) -> list[dict]:
    recs = []
    for f in folders:
        for p in sorted(Path(f).glob("*_multi.run.json.gz")):
            recs += tick_records(json.load(gzip.open(p)))
    return recs


def klass(regime: str) -> str:
    return "unsure" if regime in UNSURE else "clear" if regime == "clear" else regime


def diff_ci(recs: list[dict], boot: int = BOOT, seed: int = SEED) -> dict:
    """Mean over ticks of agent - code, and a 95% interval from resampling episodes (ticks pooled within)."""
    if not recs:
        return {"ticks": 0, "episodes": 0, "agent": None, "code": None, "diff": None, "ci95": None}
    by = collections.defaultdict(list)
    for r in recs:
        by[r["episode"]].append(r)
    eps = sorted(by)

    def stat(sample):
        rs = [r for e in sample for r in by[e]]
        return sum(r["agent"] - r["code"] for r in rs) / len(rs)
    rng = random.Random(seed)
    xs = sorted(stat([eps[rng.randrange(len(eps))] for _ in eps]) for _ in range(boot))
    n = len(recs)
    return {"ticks": n, "episodes": len(eps), "agent": round(sum(r["agent"] for r in recs) / n, 4),
            "code": round(sum(r["code"] for r in recs) / n, 4), "diff": round(stat(eps), 4),
            "ci95": [round(xs[int(0.025 * (boot - 1))], 4), round(xs[int(0.975 * (boot - 1))], 4)]}


def reading(unsure: dict, clear: dict) -> str:
    if unsure["ci95"] is None or clear["ci95"] is None:
        return "incomplete"
    u_helps = unsure["diff"] >= HELPS and unsure["ci95"][0] > 0
    c_helps = clear["diff"] >= HELPS and clear["ci95"][0] > 0
    if c_helps:
        return "the model helps on clear ticks too: no gate"
    if u_helps and clear["ci95"][1] <= NOTHING:
        return "gate worth building"
    if unsure["ci95"][1] <= NOTHING:
        return "the model helps nowhere"
    return "undetermined"


def summarise(recs: list[dict]) -> dict:
    groups = collections.defaultdict(list)
    for r in recs:
        groups[klass(r["regime"])].append(r)
    per = {k: diff_ci(v) for k, v in sorted(groups.items())}
    per_asset = {a: {k: diff_ci([r for r in v if r["asset"] == a])["diff"] for k, v in sorted(groups.items())}
                 for a in sorted({r["asset"] for r in recs})}
    regimes = collections.Counter(r["regime"] for r in recs)
    return {"by_class": per, "by_asset_diff": per_asset, "regime_counts": dict(regimes),
            "reading": reading(per.get("unsure", diff_ci([])), per.get("clear", diff_ci([])))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folders", nargs="+")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    s = json.dumps(summarise(load(a.folders)), indent=1)
    if a.out:
        Path(a.out).write_text(s)
    print(s)
    return 0


if __name__ == "__main__":
    sys.exit(main())

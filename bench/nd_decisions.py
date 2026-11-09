#!/usr/bin/env python3
"""
Decision impact of reply differences (nondeterminism paper, module 5). No board.

    .venv/bin/python -m bench.nd_decisions results/benchmarks/bevideas_A1 ... \
        --rules published,model,hybrid,belief_only --out results/nd/m5_decisions/ticks.json

Input: two or more saved multi-agent runs ("arms") of the SAME dev episodes. Each
episode's runs are compared tick by tick, across arms, at each level of the chain

    reply -> the reply's rank-1 case -> published top cause / top 3
          -> right vs wrong look-alike group (scored ticks) -> state, escalation, actions

A comparison is only an identical-request comparison when the arms saw the same
inputs. Per tick, the tool checks that every arm sent the same model prompts, held
the same belief ranking and emitted the same facts ("aligned"). Misaligned ticks
are counted and left out of every rate.

Rankings come from the run as published, or from bench/replay_multi.replay under
another merge rule applied to the SAME saved model answers. Before any replayed
rule is used, the arms' own recorded rule (--recorded-rule) must replay to the
published ranking on every tick; otherwise the tool stops.

A replay changes what is done with an answer, not which calls were made: under
another rule the verifier (whose prompt holds the published claims) might have run
on different claims or not at all. Its saved verdicts are applied as replay_multi
applies them. State, escalation, triage, actions and facts are read only from the
published run; they are not replayed.

All plant data is synthetic. Host-side tooling; imports fieldmind/ read-only.
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import sys

from bench import replay_multi
from bench.evaluator import _groups

LEVELS_PUBLISHED_ONLY = ("state", "escalate", "triage", "actions", "facts")


def load_arms(folders: list[str]) -> dict[str, list[dict]]:
    """{episode_id: [run of arm 0, run of arm 1, ...]}; dev episodes only, every arm
    holding the same episodes with the same tick count."""
    if len(folders) < 2:
        raise SystemExit("need at least two arms to compare")
    per_arm = []
    for folder in folders:
        paths = sorted(glob.glob(os.path.join(folder, "*.run.json.gz")))
        if not paths:
            raise SystemExit(f"no saved runs in {folder}")
        runs = {}
        for p in paths:
            run = replay_multi.load_run(p)
            if not run["episode_id"].startswith("dev_"):
                raise SystemExit(f"{p}: not a dev episode; reporting episodes are not used "
                                 "to design or decide")
            runs[run["episode_id"]] = run
        per_arm.append(runs)
    episodes = set(per_arm[0])
    for folder, runs in zip(folders, per_arm):
        if set(runs) != episodes:
            raise SystemExit(f"{folder}: episodes differ from {folders[0]}")
    out = {}
    for ep in sorted(episodes):
        runs = [r[ep] for r in per_arm]
        if len({len(r["assessments"]) for r in runs}) != 1:
            raise SystemExit(f"{ep}: tick counts differ across arms")
        out[ep] = runs
    return out


def _key(x) -> str:
    return json.dumps(x, sort_keys=True)


def _differ(values: list) -> bool:
    return len({_key(v) for v in values}) > 1


def _pairs_differ(values: list) -> int:
    keys = [_key(v) for v in values]
    return sum(keys[i] != keys[j] for i in range(len(keys)) for j in range(i + 1, len(keys)))


def aligned(ticks: list[dict]) -> bool:
    """Same inputs in every arm: model prompts sent, belief ranking, facts."""
    prompts = [sorted((e.get("agent"), e.get("backend"), e.get("prompt"))
                      for e in a.get("envelopes") or []) for a in ticks]
    belief = [[(b["case_ref"], b["confidence"]) for b in a.get("belief_ranking") or []]
              for a in ticks]
    facts = [[(f["id"], f["check"], f.get("value")) for f in a["facts"]] for a in ticks]
    return not (_differ(prompts) or _differ(belief) or _differ(facts))


def reply_texts(a: dict) -> list:
    """The NPU diagnostician replies of one tick, keyed by prompt."""
    return sorted((e.get("prompt"), e.get("raw_reply")) for e in a.get("envelopes") or []
                  if e.get("agent") == "diagnostician")


def reply_rank1(a: dict) -> list:
    """Per diagnostician answer of the tick: (side, evidence tick, the case its rank-1
    line stood for), expanded as the gate expands it."""
    live = replay_multi._belief(a)
    out = []
    for rec in a.get("multi", {}).get("compact", []):
        if rec.get("agent") != "diagnostician" or rec.get("answer") is None:
            continue
        hyps = replay_multi.expand(rec, live).get("hypotheses") or []
        out.append((rec["side"], rec["evidence_tick"], hyps[0]["case_ref"] if hyps else None))
    return sorted(out, key=_key)


def rankings(run: dict, rule: str) -> list[list[str]]:
    """Per tick, the published case order under `rule` ('published' = as saved)."""
    rows = replay_multi.published(run) if rule == "published" else replay_multi.replay(run, rule)
    return [[h[0] for h in r["hyps"]] for r in rows]


def check_recorded_rule(arms: dict[str, list[dict]], rule: str) -> int:
    """Tick-runs where replaying the recorded rule does not give the published order."""
    bad = 0
    for runs in arms.values():
        for run in runs:
            bad += sum(x != y for x, y in zip(rankings(run, rule), rankings(run, "published")))
    return bad


def scored(run: dict, tick: dict):
    """(scored, true group). Scored as bench/evaluator.t2_root_cause scores: an applicable
    true case, tick at or after fault onset. The group map is the evaluator's."""
    gt = run["ground_truth"]
    target = gt.get("root_cause_id")
    if target in (None, "NONE"):
        return False, None
    gmap, held, held_ids = _groups()
    tgroup = held.get(target) if target in held_ids else gmap.get(target, target)
    onset = gt.get("fault_onset_t") or 0
    return tick["tick"] * float(gt["tick_period_s"]) >= onset, tgroup


def right(order: list[str], tgroup) -> bool:
    gmap, _, _ = _groups()
    return bool(order) and tgroup is not None and gmap.get(order[0]) == tgroup


def tick_table(arms: dict[str, list[dict]], rules: list[str]) -> list[dict]:
    """One row per (episode, tick) with the across-arm comparison at every level."""
    rows = []
    for ep, runs in arms.items():
        ranks = {rule: [rankings(run, rule) for run in runs] for rule in rules}
        for t in range(len(runs[0]["assessments"])):
            ticks = [run["assessments"][t] for run in runs]
            is_scored, tgroup = scored(runs[0], ticks[0])
            row = {"episode": ep, "tick": ticks[0]["tick"], "aligned": aligned(ticks),
                   "reply": _differ([reply_texts(a) for a in ticks]),
                   "reply_rank1": _differ([reply_rank1(a) for a in ticks]),
                   "scored": is_scored and any(ranks[rules[0]][i][t] for i in range(len(runs))),
                   "rules": {}}
            for name in LEVELS_PUBLISHED_ONLY:
                vals = {"state": [a["state"] for a in ticks],
                        "escalate": [a["escalate"] for a in ticks],
                        "triage": [a["triage"] for a in ticks],
                        "actions": [[x["id"] for x in a["actions"]] for a in ticks],
                        "facts": [[f["id"] for f in a["facts"]] for a in ticks]}[name]
                row[name] = _differ(vals)
            for rule in rules:
                orders = [ranks[rule][i][t] for i in range(len(runs))]
                top1 = [o[:1] for o in orders]
                rw = [right(o, tgroup) for o in orders] if row["scored"] else None
                row["rules"][rule] = {
                    "top1": _differ(top1), "top3": _differ([o[:3] for o in orders]),
                    "top1_pairs": _pairs_differ(top1),
                    "right": _differ(rw) if rw is not None else None,
                    "n_right": sum(rw) if rw is not None else None}
            rows.append(row)
    return rows


def incidents(rows: list[dict], flag) -> int:
    """Runs of consecutive flagged ticks within one episode, counted once each: a
    difference that persists for several ticks is one event, not several."""
    n, prev = 0, None
    for r in rows:
        on = flag(r)
        n += on and prev != (r["episode"], r["tick"] - 1)
        prev = (r["episode"], r["tick"]) if on else None
    return n


def summarise(rows: list[dict], n_arms: int, rules: list[str]) -> dict:
    ok = [r for r in rows if r["aligned"]]
    sc = [r for r in ok if r["scored"]]
    pairs_per_tick = n_arms * (n_arms - 1) // 2
    out = {"arms": n_arms, "ticks": len(rows), "ticks_misaligned": len(rows) - len(ok),
           "ticks_aligned": len(ok), "ticks_scored": len(sc),
           "reply_differ": sum(r["reply"] for r in ok),
           "reply_rank1_differ": sum(r["reply_rank1"] for r in ok),
           "published_only": {n: sum(r[n] for r in ok) for n in LEVELS_PUBLISHED_ONLY},
           "rules": {}}
    for rule in rules:
        top1 = [r for r in ok if r["rules"][rule]["top1"]]
        right_counts = collections.Counter()
        for r in sc:
            right_counts[r["rules"][rule]["n_right"]] += 1
        out["rules"][rule] = {
            "top1_differ": len(top1),
            "top3_differ": sum(r["rules"][rule]["top3"] for r in ok),
            "top1_incidents": incidents(ok, lambda r: r["rules"][rule]["top1"]),
            "top3_incidents": incidents(ok, lambda r: r["rules"][rule]["top3"]),
            "top1_pairs_differ": sum(r["rules"][rule]["top1_pairs"] for r in ok),
            "top1_pairs": pairs_per_tick * len(ok),
            "right_differ": sum(r["rules"][rule]["right"] for r in sc),
            "scored_ticks_by_arms_right": {str(k): v for k, v in sorted(right_counts.items())},
            "top1_differ_same_tick_reply_differ": sum(r["reply"] for r in top1),
            "top1_differ_same_tick_reply_rank1_differ": sum(r["reply_rank1"] for r in top1),
            "top1_differ_no_reply_difference_this_tick": sum(not r["reply"] for r in top1)}
    return out


def per_arm_group_top1(arms: dict[str, list[dict]], rules: list[str]) -> dict:
    """Pooled share of scored ticks whose rank-1 case is in the true group, per arm and
    rule: how far the headline accuracy moves across identical repeats."""
    out = {}
    for rule in rules:
        hits = None
        n = 0
        for runs in arms.values():
            ranks = [rankings(run, rule) for run in runs]
            hits = hits or [0] * len(runs)
            for t, a in enumerate(runs[0]["assessments"]):
                is_scored, tgroup = scored(runs[0], a)
                if not is_scored or not any(rk[t] for rk in ranks):
                    continue
                n += 1
                for i, rk in enumerate(ranks):
                    hits[i] += right(rk[t], tgroup)
        out[rule] = {"scored_ticks": n, "group_top1": [round(h / n, 4) for h in hits] if n else None}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("folders", nargs="+", help="saved benchmark folders, one per arm")
    ap.add_argument("--rules", default="published,model,hybrid,belief_only")
    ap.add_argument("--recorded-rule", required=True,
                    help="the merge rule the arms ran under (their test.json)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    rules = args.rules.split(",")
    arms = load_arms(args.folders)
    if any(r != "published" for r in rules):
        bad = check_recorded_rule(arms, args.recorded_rule)
        if bad:
            raise SystemExit(f"replaying {args.recorded_rule!r} differs from the published "
                             f"ranking on {bad} tick-runs: the replay is not faithful, stopping")
    rows = tick_table(arms, rules)
    doc = {"arms": [os.path.basename(os.path.normpath(f)) for f in args.folders],
           "recorded_rule": args.recorded_rule, "rules": rules,
           "summary": summarise(rows, len(args.folders), rules),
           "group_top1_per_arm": per_arm_group_top1(arms, rules), "ticks": rows}
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(doc, f, indent=1)
    print(json.dumps({k: doc[k] for k in ("arms", "recorded_rule", "summary",
                                          "group_top1_per_arm")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

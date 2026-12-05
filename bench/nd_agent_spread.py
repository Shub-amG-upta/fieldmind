"""Does a changed model answer spread to later agent ticks? (POST HOC; task A1, 27 Nov. No board.)

Input: a tick file written by bench.nd_decisions (--out ticks_<a>_<b>.json) for two arms of the same dev episodes.
Per episode, ticks in order. A tick "carries" a difference when the agent's inputs (model prompts, belief ranking or
facts: nd_decisions' "aligned" test) or its published decision (top cause, top 3, actions, state, escalation) differ
between the arms although no model reply differed at that tick. Reported per chip pair:
  - reply-difference ticks; input-difference ticks and their lag after the last reply difference;
  - decision-difference ticks, split into "same tick as a reply difference" and "carried", with lag;
  - the longest carried run (consecutive ticks) and whether any difference is still present at the episode's last tick;
  - the same decision counts under each replayed merge rule (nd_decisions' replay; inputs are not replayed).

    python -m bench.nd_agent_spread results/nd/m9_agent_sm8650/ticks_D_a_D_b.json [...]
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

DECISION = ("state", "escalate", "actions")


def decision_differs(t: dict, rule: str = "published") -> bool:
    """Top cause / top 3 under `rule`; state, escalation and actions only for the published run (nd_decisions reads them
    from the published run and does not replay them, so they are not counted under a replayed rule)."""
    r = t["rules"][rule]
    return bool(r["top1"] or r["top3"] or (rule == "published" and any(t.get(k) for k in DECISION)))


def spread(ticks: list[dict], rule: str = "published") -> dict:
    eps: dict = defaultdict(list)
    for t in ticks:
        eps[t["episode"]].append(t)
    out = {"episodes": len(eps), "ticks": len(ticks), "reply_ticks": 0, "input_ticks": 0, "input_lags": [],
           "decision_ticks": 0, "decision_same_tick": 0, "decision_carried": 0, "carried_lags": [],
           "longest_carried_run": 0, "different_at_episode_end": []}
    for ep, ts in eps.items():
        ts.sort(key=lambda t: t["tick"])
        last_reply, run = None, 0
        for t in ts:
            if t["reply"]:
                out["reply_ticks"] += 1
            if not t["aligned"]:
                out["input_ticks"] += 1
                out["input_lags"].append(None if last_reply is None else t["tick"] - last_reply)
            dec = decision_differs(t, rule)
            if dec:
                out["decision_ticks"] += 1
                if t["reply"]:
                    out["decision_same_tick"] += 1
                else:
                    out["decision_carried"] += 1
                    out["carried_lags"].append(None if last_reply is None else t["tick"] - last_reply)
            run = run + 1 if (dec and not t["reply"]) else 0
            out["longest_carried_run"] = max(out["longest_carried_run"], run)
            if t["reply"]:
                last_reply = t["tick"]
        if ts and (not ts[-1]["aligned"] or decision_differs(ts[-1], rule)):
            out["different_at_episode_end"].append(ep)
    return out


def report(path: Path) -> dict:
    d = json.load(open(path))
    rules = list(d["ticks"][0]["rules"]) if d["ticks"] else []
    return {"file": str(path), "arms": d["arms"], "post_hoc": True,
            "by_rule": {r: spread(d["ticks"], r) for r in rules}}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)
    print(json.dumps([report(Path(p)) for p in sys.argv[1:]], indent=1))

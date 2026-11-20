#!/usr/bin/env python3
"""
Request sets for 7.5 / M9-S94 (workload shapes), built deterministically from files already in the repo. Host-side, stdlib.

    .venv/bin/python -m bench.nd_make_75

* reports/data/nd_long27.json: FaultExplainer's 27 TEP prompts (9 requests x forms eval / eval_noleak / app, from
  reports/data/ext_faultexplainer_requests.json, branch fe-baseline), each ~2.5k tokens, answer cap 60, no grammar.
* reports/data/nd_multiturn20.json: the 20 agent prompts of nd_m9_first20.json as a two-turn chat: turn 1 the prompt,
  the assistant's turn the reply saved for that request in run bevideas_A1 (fixed text, so every call sends the same
  messages), turn 2 FOLLOW_UP; answer cap 60, the request's own grammar.
"""
from __future__ import annotations

import ast
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# DESIGN (7.5): a neutral second turn that asks for the same answer again in the same format; the grammar constrains it.
FOLLOW_UP = "Check your answer once more against the facts above and give it again in the same format."
SAVED_RUN = "bevideas_A1"   # DESIGN: the first saved run listed for every request in nd_m9_first20.json
CAP = 60                    # the agent's diagnostician answer cap (CLAUDE.md), as every nd agent-prompt run


def long27(src: dict) -> dict:
    reqs = []
    for r in src["requests"]:
        prompts = ast.literal_eval(r["prompts"]) if isinstance(r["prompts"], str) else r["prompts"]
        for form in ("eval", "eval_noleak", "app"):
            reqs.append({"id": f"{r['id']}_{form}", "prompt": prompts[form], "max_tokens": CAP, "grammar": None})
    return {"source": "reports/data/ext_faultexplainer_requests.json (fe-baseline)", "requests": reqs}


def multiturn20(src: dict) -> dict:
    reqs = []
    for r in src["requests"]:
        saved = ast.literal_eval(r["saved_replies"]) if isinstance(r["saved_replies"], str) else r["saved_replies"]
        reqs.append({"id": r["id"], "prompt": r["prompt"], "max_tokens": int(r["max_tokens"]), "grammar": r["grammar"],
                     "messages": [{"role": "user", "content": r["prompt"]},
                                  {"role": "assistant", "content": saved[SAVED_RUN]},
                                  {"role": "user", "content": FOLLOW_UP}]})
    return {"source": f"reports/data/nd_m9_first20.json, assistant turn = saved reply of {SAVED_RUN}", "requests": reqs}


def main() -> int:
    d = os.path.join(ROOT, "reports", "data")
    with open(os.path.join(d, "ext_faultexplainer_requests.json")) as f:
        lo = long27(json.load(f))
    with open(os.path.join(d, "nd_m9_first20.json")) as f:
        mt = multiturn20(json.load(f))
    for name, doc in (("nd_long27.json", lo), ("nd_multiturn20.json", mt)):
        with open(os.path.join(d, name), "w") as f:
            json.dump(doc, f, indent=1)
        print(name, len(doc["requests"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

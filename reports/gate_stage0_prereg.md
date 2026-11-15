# Gate stage 0: does the model's input help where the code is unsure? Pre-registration

**Fixed by commit BEFORE the scorer reads any saved run.** Shubham ("lets start then", 2026-11-15 ~18:40). Plan:
`reports/gate_plan.md`. Dev runs only; synthetic plants; the model ran on the board.

## Changed from the plan, before any outcome was read
- **The split is the agent's own regime, not a median gap.** The merge rule (`fieldmind/multi/merge_rules.regime`,
  `BAND` 0.35, `WEAK` 0.0, validated on dev) already classifies every tick:
  - **weak:** belief's best log-odds < 0;
  - **tie:** best − second < 0.35;
  - **clear:** otherwise.

  Under the deployed `hybrid` rule the model leads only on weak and tie ticks. **Unsure = tie or weak**, as recorded by
  the agent at that tick.
- **The data is the deployed agent's own saved board dev runs, not the echo replay.** Each tick records the published
  ranking (with the model's input), the code-only `belief_ranking`, and the regime. This measures the agent as it runs
  on the board (Llama 3.2 3B on the NPU) on every scored tick. The echo replay compared prompt line 1, which is belief's
  top case on only 191 of the 450 requests (checked without reading any answer).

## Data
- **Runs:** the three dev folders the echo replay was drawn from:
  - `results/benchmarks/bevideas_A1` (boiler, the A1 baseline);
  - `cranfield_dev_v3`;
  - `af_tep_v3_board`.

  All `*_multi.run.json.gz` in them.
- **Scored ticks:** the evaluator's rule (fault onset onward, published hypotheses present; no-fault and unmapped
  episodes give none).

## Per tick
- **Agent:** 1 if the published rank-1 case is in the true case's look-alike group (`bench.evaluator`'s groups).
- **Code:** the code-only tie-fair group credit: the share of belief's tied top set in the true group, the evaluator's
  `belief_group_tiefair`. Tie-fair because under a tie belief's rank 1 is insertion order (project rule: tie-fair is the
  headline).
- **Regime:** the merge rule's record for that tick. Ticks with no record are reported apart.

## Primary
Agent − code, mean over ticks, separately on **unsure** and **clear** ticks, pooled over the three plants. 95% interval
from 2,000 resamples of episodes, seed 20261111.

| reading | rule |
|---|---|
| **the model helps on clear ticks too: no gate** | clear ≥ +0.05 with the interval above 0 |
| **gate worth building** | unsure ≥ +0.05 with the interval above 0, **and** clear's interval at or below +0.02 |
| **the model helps nowhere** | unsure's interval at or below +0.02 |
| **undetermined** | anything else |

The rows are checked in this order.

**Also reported:** each plant's differences, the counts per regime, and the ticks with no rule record.

## Tool
`bench/gate_stage0.py` (tests `tests/test_gate_stage0.py`: 4 pass; mutations caught 6 of 6: weak dropped from
unsure, margin lowered, pre-onset ticks scored, credit not tie-fair, regime not read, no resampling).

## Seen before (declared)
- `reports/multi_llm_impact_design.md` (4 episodes):
  - on tie ticks, model 0.43 against belief 0.42;
  - on weak ticks, 0.91 against 0.04.

  That finding led to the hybrid rule.
- The per-episode RESULTS tables of these runs (overall group top-1 against belief group top-1). bevideas_A1's was
  seen today. **Not seen: any split by regime on these runs.**
- The echo replay: pooled, the model copies line 1 and does not help beyond it.

## Expected (a guess)
"Gate worth building" or "undetermined". The design report suggests the gain sits on weak ticks, and weak ticks are rare
here (10 of the 450 echo requests).

## Limits, stated now
- **Published accuracy on clear ticks** includes capped nudges from earlier ticks' answers, so "clear" mixes in effects
  of earlier calls. Stage 1 (re-running with calls skipped) measures the real effect.
- **One board model** (Llama 3.2 3B Q4_0) and one agent configuration per plant.
- **Group top-1 only.** Exact top-1 is not the headline for held-out cases.

## Result (scored 2026-11-15 ~18:25 by the rule above; nothing re-run or re-thresholded)
`results/gate/stage0.json`. Data: 38 saved run files; 34 fault episodes with scored ticks; 3,902 scored ticks
(tie 2,199, weak 80, clear 1,623; every scored tick had a rule record).

| ticks | agent (published) | code (tie-fair) | agent − code [95% CI] |
|---|---|---|---|
| **unsure** (tie or weak), 2,279 | 0.499 | 0.308 | **+0.191 [+0.021, +0.349]** |
| **clear**, 1,623 | 0.605 | 0.592 | +0.013 [+0.002, +0.032] |

Per plant, agent − code: boiler unsure +0.217 / clear +0.029; Cranfield +0.114 / +0.008; TEP +0.198 / +0.006.

**Reading: "undetermined".**
- The unsure condition holds (+0.191, interval above 0).
- Clear's interval reaches +0.032, above the +0.02 bound for "nothing", so the rule cannot call skipping the clear-tick
  calls free.
- In plain words: where the code is unsure, the deployed agent's published answer is right about 19 points more often
  than the code alone, in all three plants. On clear ticks the difference is small (+1.3 points) but not shown to be
  nothing.

**Post hoc, not in the rule (comparisons chosen after the result):**

| code-only baseline on unsure ticks | agent − code |
|---|---|
| plain insertion-order tie-break (`belief_ranking[0]`) | +0.200 [+0.033, +0.373] |
| the agent's own code-only answer (`multi.deterministic.rank1`) | +0.197 [+0.029, +0.368] |
| ticks where the model actually led (2,171 of 2,279) | +0.206 [+0.031, +0.385] |

So the unsure-tick gain is not an artefact of the tie-fair credit.

**Open, not tested:** the echo replay found the model mostly picks the first listed case. If the gain on tie ticks comes
from that, a code-only rule ("on a tie, publish the first non-flat shown case") might match it with no model call.
Stage 1 should include that arm.

**Limit (stated before):** clear-tick published accuracy includes nudges carried from earlier calls. Stage 1 measures
skipping directly.

# nd module 5 / decision impact on saved runs — report

## Status
PARTIAL — `bench/nd_decisions.py` built, tested and run on the 5 saved dev runs (no board). This replaces the stage 1 scratch script for every tick-level number. Figure 2 isn't drawn yet. The question of whether the merge rule matters is left open until module 6: the counts are 3 or 4 incidents per rule, too few to rank the rules. All plant data is synthetic. The saved runs are uncontrolled repeats, not the module 1 test: their dates, chip temperature and code commits differ.

## What the tool does
For two or more saved runs of the same dev episodes, it compares every tick across runs. The levels are: NPU reply text, the reply's rank-1 case, published top cause, top 3, right vs wrong look-alike group (scored ticks), and state, escalation, triage, actions and facts. Rankings come from the published run, or from `bench/replay_multi.replay` under another merge rule applied to the same saved answers. A tick counts only when every run had the same inputs ("aligned": same prompts sent, same belief ranking, same facts). Before any replayed rule is used, the recorded rule must replay to the published ranking on every tick, or the tool stops.

## Results (saved runs `bevideas_A1, A2, A3, A_meas, A_soak`; `results/nd/m5_decisions/ticks.json.gz`)
Inputs: 1,380 ticks per run, **all 1,380 aligned** (same prompts, belief and facts in all 5 runs). 809 are scored ticks (evaluator definition). The NPU reply text differed on 117 ticks; the reply's rank-1 case differed on 9.

| level, published run (rule `hybrid`) | ticks | incidents |
|---|---|---|
| NPU reply text differs | 117 / 1,380 | – |
| reply's rank-1 case differs | 9 / 1,380 | – |
| published top cause differs | 6 / 1,380 | 3 |
| published top 3 differs | 31 / 1,380 | 7 |
| actions differ | 6 / 1,380 (the same 6 ticks) | 3 |
| right vs wrong group differs (scored) | 4 / 809 | – |
| state, escalation, triage, facts | 0 / 1,380 | – |

The 6 top-cause ticks are the incidents A01 t108–109, C01 t76–78 and C01 t157. C01 is the held-out RCA-06 episode. In 3 of the 6, the reply didn't differ on that tick but did on the tick before. Whether that carry-over comes from the reuse cache or from accumulated hybrid offsets wasn't separated.

Under each merge rule, the same saved answers were replayed:

| rule | top cause ticks / incidents | top 3 ticks / incidents | run pairs differing on top cause | right vs wrong (scored) | group top-1 across the 5 runs |
|---|---|---|---|---|---|
| model | 7 / 4 | 68 / 31 | 28 / 13,800 | 5 / 809 | 0.7318–0.7330 |
| hybrid (recorded) | 6 / 3 | 31 / 7 | 26 / 13,800 | 4 / 809 | 0.7726–0.7763 |
| nudge | 1 / 1 | 27 / 7 | 4 / 13,800 | 1 / 809 | 0.7478–0.7491 |
| tiebreak | 1 / 1 | 6 / 2 | 4 / 13,800 | 1 / 809 | 0.7132–0.7145 |
| belief_only | 0 / 0 | 0 / 0 | 0 / 13,800 | 0 / 809 | 0.7132 (all 5) |

Reading, without crediting the design: belief-only can't vary, because it takes no model input. That makes it a direction check, not a finding. Among the rules that use the model, model and hybrid show the same top-cause count (3 vs 4 incidents). Top 3 separates them more (31 vs 7 incidents), but a single dev set of 10 episodes can't establish that. The span in group top-1 across 5 repeats is at most 0.0037 under every rule. That is smaller than the gaps between rules (0.71 to 0.78), so on these runs the choice of rule moves accuracy far more than nondeterminism does. Whether this holds on new episodes is module 6.

## Verification
| step | result |
|---|---|
| ran the module | output above; `results/nd/m5_decisions/summary.txt` |
| self-tests | `tests/test_nd_decisions.py`: 12 passed; `tests/test_nd_repeat.py`: 12 passed |
| independent re-derivation | (1) scored ticks and group top-1 per run through `bench/evaluator.t2_root_cause`, summed over episodes: 809 and 0.7726 / 0.7763 / 0.7738 / 0.7738 / 0.7726; tool: identical (relative difference 0). (2) reply rank-1 case read straight from the raw answer's first line into the record's `case_ids`, without the gate's expand: 2,030 / 2,030 agree. (3) replaying `hybrid` gives the published order on 6,900 / 6,900 tick-runs. (4) request level, `bench/nd_repeat.summarise` on all 406 saved requests: 595 / 4,060 pairs, 118 requests, 36 pairs with a rank-1 change, same as stage 1 |
| mutation check | 14 mutations, all caught: aligned always true (misaligned test); onset `>=`→`>` and tick period ignored (pre-onset and right-flip tests); right reads the last rank (right-flip, evaluator test); pair count inverted (right-flip); reply read from the verifier (reply-text test); reply rank-1 takes the last line (raw-answer test); recorded-rule check off (unfaithful-replay test); dev check off (refusal test); actions read state (actions test); per-run scoring includes unscored ticks (evaluator test); right-differ counted on all ticks (pre-onset test); incident gap ignored and incidents = ticks (incident test). `__pycache__` cleared before every mutated run; file restored and compared byte for byte |

## Direction checks
| claim | expected | measured | OK/FAIL |
|---|---|---|---|
| state, escalation, triage, facts take no model input | 0 differences | 0 / 1,380 | OK |
| belief-only ranking takes no model input | 0 differences | 0 / 1,380 | OK |
| the inputs are identical across runs (natural experiment) | all ticks aligned | 1,380 / 1,380 | OK |
| the verifier never reorders a ranking on these answers | — (measured, not predicted) | 0 order or rank-1 changes under hybrid, model and belief_only with verdicts on vs off (6,900 tick-runs each); 205 tick-runs where only confidence or flags changed | observed |
| actions follow the top cause | — (seen in the data, not stated before) | actions differ on exactly the 6 top-cause ticks | observed |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| tick period | per episode `ground_truth.tick_period_s` (30 s) | CITED: episode ground truth; `bench/evaluator.py` uses 30.0 | fixed | which ticks are scored |
| incident | a run of consecutive differing ticks in one episode | DESIGN | — | the incident counts only |

## Numbers that changed (against `reports/nd/m0_repeat_tool.md`)
| quantity | stage 1 (scratch script) | now (tested tool) | note |
|---|---|---|---|
| scored ticks | 1,062 | 809 | the tool uses the evaluator's definition, and the evaluator agrees |
| right vs wrong group changed | 0 / 1,062 | 4 / 809 | see Disagreements |
| actions differ | not measured | 6 / 1,380 | new |
| top cause / top 3 / state | 6, 31, 0 | 6, 31, 0 | unchanged |

## Disagreements recorded, not resolved
1. **Stage 1's "0 right vs wrong changes on 1,062 scored ticks" is wrong as stated.** The evaluator's own hits differ across the 5 runs (625, 628, 626, 626, 625 of 809), so at least 3 scored ticks must change between right and wrong. The tool finds 4. The scratch script isn't in the repo, so the cause of its 1,062 and its 0 is **unexplained**. The tool's figure is used.

## Blocked / needs a decision
None blocking. For module 6: pre-register, before running, which comparison decides whether a merge rule reduces propagation (for example incidents of top cause or top 3, under model vs hybrid), and what count would be enough. Without that, the rule comparison is reported descriptively only.

## What I could not verify
- **Verifier under other rules.** The verifier's prompt holds the published claims, and its trigger reads the top confidence. Under a replayed rule it might have run on other claims or not at all. Its saved verdicts were applied as `replay_multi` applies them. Measured: on these answers it never changes the order. Diagnostician calls don't depend on the rule: acceptance and the reuse cache in `fieldmind/multi/agents/gate.py` are keyed on evidence fingerprints, not the merge rule (read, not tested).
- **The carry-over mechanism** on the 3 top-cause ticks with no same-tick reply difference.
- **The saved runs' llama.cpp build and GGUF sha256** aren't recorded in the files. Module 1's READMEs record them.
- **The saved runs aren't controlled repeats.** They span 2 days and two repo commits (no change under `fieldmind/`), and A_soak ran hotter. The bev decider's model was resident on HTP0 in all of them. These are module 2 factors.
- Request-level and tick-level numbers come from the same saved files, so they aren't independent samples.

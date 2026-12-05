# nd module 6 / how far NPU variation reaches the agent's decisions, on new episodes: report

## Status
DONE.
- **Runs:** 3 runs × 18 new dev episodes on the QIDK SM8650, 12 Nov 14:23–18:01 laptop time, under
  `reports/nd/m6_decisions_prereg.md` with amendment M1 (the board break).
- **Analysis:** `bench/nd_decisions.py`, unchanged since m5, on 2026-11-13.

All plant data is synthetic. The agent ran on the laptop; only model calls ran on the board. No energy figures.
Data: `results/benchmarks/m6_new_r1..r3/`. Analysis: `results/nd/m6_decisions/` (`summary_*.txt`, `ticks_*.json`,
`command.txt`).

**Comparisons:**
- **Primary (pre-registered, same boot):** r1 against r2.
- **Cross-boot (amendment M1, never pooled):** r1 against r3 and r2 against r3.
  - In r3, A03–A06 ran on the original boot and the rest on the new boot.
  - B03's first r3 run is contaminated (board unplugged; 241/241 calls unusable). The tool uses its rerun, because the
    rerun file sorts later.

## Results
Both runs used the hybrid merge rule, and the tool replays it faithfully. The other rules are replays of the same
recorded model answers.

| level | r1 vs r2 (primary) | r1 vs r3 | r2 vs r3 | m5 (5 saved arms, for reference) |
|---|---|---|---|---|
| aligned ticks (same prompts, belief, facts) | 3,559 of 3,560 | 3,560 | 3,559 | 1,380 |
| ticks whose diagnostician replies differ | **87 (2.4%)** | 82 | 92 | 117 (any of 10 pairs) |
| ticks whose reply rank-1 differs | 6 | 5 | 8 | 9 |
| **published top cause differs** (hybrid) | **7 ticks, 2 incidents** | 6, 2 | 5, 2 | 6, 3 |
| published top 3 differs | 9 | 25 | 23 | 31 |
| right vs wrong differs (790 scored ticks) | **0** | 0 | 0 | 4 of 809 |
| published actions differ | 4 | 9 | 5 | 6 |
| state, escalation, triage, facts | **0** | 0 | 0 | 0 |

**Replay under other merge rules** (top-1 differs, ticks / incidents; right vs wrong):

| rule | r1 vs r2 | r1 vs r3 | r2 vs r3 |
|---|---|---|---|
| model (model's rank-1 wins) | 13 / 5; **4 right-wrong** | 8 / 5; 1 | 16 / 7; 5 |
| hybrid (recorded) | 7 / 2; 0 | 6 / 2; 0 | 5 / 2; 0 |
| nudge | 0; 0 (top 3: 14) | 0; 0 | 0; 0 |
| tiebreak | 0; 0 (top 3: 4) | 1 / 1; 0 | 1 / 1; 0 |
| **belief_only** | **0** | **0** | **0** |

**Group top-1 accuracy over 791 scored ticks:**

| rule | r1 | r2 | r3 |
|---|---|---|---|
| hybrid | 0.546 | 0.546 | 0.546 |
| model | 0.496 | 0.491 | 0.497 |
| belief_only | 0.446 | 0.446 | 0.446 |

Mock-free numbers: this is the LLM system, not the mock backend.

## Against the pre-registered expectations
| # | expected | measured | |
|---|---|---|---|
| 1 | reply text differs on a share of aligned ticks similar to m5's 8.5% | 2.4% (r1 vs r2) | **not met as stated**; see Disagreements |
| 2 | published top cause differs on few ticks, right vs wrong on fewer | 7 of 3,559 (0.2%); right vs wrong 0 | OK |
| 3 | belief_only never differs | 0 in all three comparisons | OK |
| 4 | state and escalation never differ | 0 in all three comparisons | OK |
| M1 | cross-boot reply differences at least the same-boot ones | 82 and 92 against 87 | **mixed**: one lower, one higher; within the same range |

## What it means, in plain words
1. **On new episodes, the agent again absorbs almost all of the NPU's variation.**
   - The NPU's reply changed on 87 of 3,559 ticks between two identical runs.
   - The engineer's top cause changed on only 7 ticks (2 short episodes of disagreement).
   - Right vs wrong never changed, and the plant state and escalation never changed.
2. **The merge rule decides how much reaches the engineer.**
   - Letting the model's answer win (the "model" rule) changes the top cause on 13 ticks, and right vs wrong on 4.
   - The recorded hybrid rule halves that and removes every right-wrong change.
   - The belief-only, nudge and tiebreak rules never change the top cause between same-boot runs.
3. **Accuracy is unchanged between runs under hybrid** (0.546 in all three). Under the model rule it moves by up to
   0.006 (r2 0.491, r3 0.497). That is the agent-level version of the benchmark swing seen on GSM8K.
4. **A reboot did not add anything visible at this level.** Cross-boot comparisons fall in the same range as same-boot
   ones. The CPU lane (gemma) ran on the new boot for most of r3, and published actions differed a little more (9 and 5,
   against 4).

## Verification
| step | result |
|---|---|
| ran the module | three comparisons, rc 0; the recorded rule (hybrid) replays faithfully, or the tool would stop |
| self-tests | `tests/test_nd_decisions.py` (unchanged tool; 12 passed in m5) |
| independent re-derivation | ticks with the same diagnostician prompts but different replies, counted from the raw `.run.json.gz` files with plain `json`: **88**, against the tool's 87. The difference is the one tick the tool leaves out as misaligned (`dev_C05_low_cv_coal` tick 158, whose replies do differ). So the counts agree exactly over aligned ticks. |
| mutation check | no new code (the tool was mutation-checked in m5) |

## Direction checks
Not applicable: no physical sign claims.

## Constants introduced
None.

## Numbers that changed
None. This is new data next to m5, not a replacement.

## Disagreements recorded, not resolved
- **Expectation 1 was badly posed.** m5's 8.5% counts a tick when any of 5 arms differ (10 pairs). m6's 2.4% is a single
  pair. They are not comparable, so this cannot say whether the NPU varied less in m6. A per-pair rate for m5 was not
  computed before the pre-registration. Recorded; the m6 number is reported as measured.
- **Fewer right-wrong changes than m5** (0 against 4 under the published rule). The episodes differ: new dev episodes,
  including E01–E03, N03 and N04. Not explained further.

## Blocked / needs a decision
None.

## What I could not verify
- **Board timings:** the agent ran on the laptop, so per-tick latencies are not board numbers.
- **Generality beyond 18 synthetic dev episodes and one model pair** (NPU Llama 3B, CPU gemma-1b).
- **Whether the m6 NPU varied less than in m5:** the comparison above is not like-for-like.

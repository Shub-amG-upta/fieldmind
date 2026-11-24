# 6 How far a changed answer travels in an agent (DRAFT v1, S, 2026-11-22: §6.5–6.6 added; §6.1–6.4 unchanged from v0, 13 Nov)

## 6.1 The agent
- **What it is:** a multi-agent monitoring agent for an industrial boiler (synthetic plant data).
- **Layers:**
  - deterministic layers turn sensor readings into facts;
  - a retriever ranks candidate causes;
  - a belief agent keeps log-odds per cause;
  - an NPU language model (Llama 3.2 3B) re-ranks the candidates as a "diagnostician";
  - a gate validates every model answer against the facts;
  - a merge rule decides how much the model's ranking may move the published top cause.
- **What the engineer sees:** the published top cause, the top 3, the actions, the plant state and escalation.

## 6.2 Method
- **Runs:** the same episodes twice, back to back, on one board boot (m6: 18 new dev episodes, 3,559 aligned ticks). Also
  five older saved runs (m5).
- **Ticks compared:** only those where both runs saw identical inputs (same prompts, belief and facts).
- **Rules replayed:** the recorded model answers are replayed under five merge rules:

  | rule | what decides the top cause |
  |---|---|
  | model | the model's rank-1 wins |
  | hybrid | recorded |
  | nudge | the model nudges belief |
  | tiebreak | the model only breaks ties |
  | belief only | no model input |

## 6.3 Results (m6, primary pair)
| level | ticks that differ between two identical runs |
|---|---|
| diagnostician reply text | 87 (2.4%) |
| reply's rank-1 case | 6 |
| published top cause, recorded hybrid rule | **7** (2 short episodes) |
| right vs wrong (790 scored ticks) | **0** |
| plant state, escalation, triage, facts | **0** |
| top cause, model-wins rule | 13, with **4** right-vs-wrong changes |
| top cause, nudge / tiebreak / belief-only | **0** |

**Accuracy (group top-1) between runs:**
- 0.546 and 0.546 under hybrid;
- 0.496 and 0.491 under model-wins;
- 0.446 for belief-only, as expected.

**Across a board reboot:** comparisons fall in the same range as within a boot.

## 6.4 What it means
- **Layering absorbs most of the hardware variation.** The model's answer changes on about 1 tick in 40. The engineer's top
  cause changes on about 1 in 500. Right-vs-wrong and the safety-relevant outputs never change.
- **The merge rule is the dial:**
  - letting the model win doubles the changes and lets them flip correctness;
  - rules where the model only nudges or breaks ties remove them;
  - so does a deterministic-only rule, at a lower accuracy (0.446 against 0.546).
- **Design advice:** let deterministic, checked layers own the final decision, and let the model's answer move it by a
  bounded amount.

**Limits:**
- 18 synthetic episodes and one model pair;
- the agent ran on a laptop, with only model calls on the board;
- the m5 saved runs are uncontrolled, and their reply rate is not comparable per pair (Section 8).

## 6.5 The registered agent runs: default vs fixed, both chips (date pinned)
| run | replies differ | published top cause | top 3 | actions | plant state / escalation | source |
|---|---|---|---|---|---|---|
| v75 default (4 threads), 18 episodes × 2, 3,560 ticks | 86 | **4** | – | 4 | 0 | M9-S93 |
| v75 fixed (1 thread) | **0** | **0** | 0 | 0 | 0 | M9-S93 |
| v79 default (6 threads), 3,555 ticks | 73 | 0 | 5 | – | 0 | M9-S95 |
| v79 fixed (3 threads) | **0** | **0** | 0 | 0 | 0 | M9-S95 |

With the fix the agent repeats every decision at every level. At the default the gate, belief and merge rule absorb most reply
changes (top cause 4 / 3,560 on v75, 0 on v79), but the hardware still reaches the engineer's screen.

## 6.6 Safeguards do not catch changed answers
On 200 held-out boiler prompts × 3 (v79, M9-S68): the kernel fix alone (3 threads) gives 0 changed decisions and 0 failed calls
(accuracy 0.6405, 1.08–1.12× time) and the same 598 / 598 decisions as 1 thread at 58 % of its time. Re-ask policies on top of the
default (retry, cross-check, abstain) still change 1–6 decisions: checks catch failed calls, not answers that are well formed but
different. **Under stress the agent does not change more** (v75, registered M9-S128: after 120 long-prompt warm-up calls, two
18-episode runs back to back with no cooling): the published top cause differs on 1 / 3,560 ticks against M9-S93's 4 (one-sided
Fisher p = 0.97); replies 81, actions 1, plant state 0. Heat raises the model's variation, and the gate and the bounded merge rule
still absorb almost all of it.

### Design lesson (11.28, 23 Nov)
- Three properties kept the NPU's variation away from the engineer: (1) the model sees facts, not raw numbers, and answers with fact
  IDs that the gate checks, so a changed answer can rank causes differently but cannot cite evidence that does not exist; (2) the
  model moves belief by a bounded amount instead of replacing it; (3) plant state and escalation come from facts alone and did not
  change on a single tick in any run (both chips, cool or hot).
- **No accuracy cost:** over 791 scored ticks (m6, three runs), group top-1 accuracy 0.546 under the deployed hybrid rule in all three
  runs, 0.491–0.497 when the model's answer wins, 0.446 with no model. The model adds accuracy; letting it decide alone adds error and
  variation. Agents on phone NPUs should treat a model answer as evidence to weigh, not as the decision.

## 6.7 What it costs a user, in one place (weakness #4; S, 2026-11-24)
| consequence | number | source |
|---|---|---|
| a benchmark score depends on the run | 8 Elite default GSM8K 0.13–0.63 across identical passes; the fix 0.72 every pass | M9-41 |
| one pass ranks two settings wrongly | 8 Elite: a 10-point gap reversed in 37 % of single-pass comparisons (26 passes per side to rank them); 8 Gen 3: 1–2-point gaps reversed 6–32 %; with the fix 0 % | `leaderboard_flips_2026-11-23.md` |
| right answers turn wrong, silently | 2–3 of 100 GSM8K questions per data set have a fluent right and a fluent wrong reply across identical runs, both chips | `silent_examples_2026-11-23.md` |
| most changes are invisible | v75: 20 of 54 differing GSM8K replies change the final answer, none flagged; v79's garbage is visible, its other changes are not | `weakness_fixes_analysis_2026-11-22.md` |
| it costs more, not only accuracy | 8 Elite default: ×1.43 time and ×1.53 energy per correct GSM8K answer vs the fix | M9-S149 |
| it reaches an agent's decisions | default: top cause changed on 4 / 3,560 ticks (v75); a model-wins merge rule: 13, 4 of them right ↔ wrong; with the fix 0 | M9-S93, m6 |
| short tests miss it | a fresh cool session is 75–100 % race-free for ~20 calls, then the race switches on | §4.8 |
| what you get instead | not noise: one of a few alternatives that recur across days (42 distinct for 363 changes, v75), several shared with the other chip; which one depends on the chip's temperature | §5.7 (post hoc) |

**In one sentence:** on a phone NPU, the same prompt can give a different answer after the first minute of use, enough to reorder
benchmark results, turn right answers wrong without a sign, and cost more per correct answer, while a checked agent design and a
5–8 % thread cap remove it.


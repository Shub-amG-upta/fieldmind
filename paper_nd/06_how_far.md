# 6. How far a changed answer travels in an agent (DRAFT v0, 2026-11-13; numbers trace to `reports/nd/`)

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

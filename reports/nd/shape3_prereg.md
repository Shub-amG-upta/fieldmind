# Task #3 part 2: does the shape predictor predict which prompt lengths vary? Pre-registration

**Fixed by commit BEFORE any call at these lengths.** Shubham's side, `paper_nd/TASKS.md` #3. Shubham's decision
(2026-11-15 ~15:45): write up part 1 and add a prospective test on the SM8750. Agent prompts only; no energy.

## Why
Part 1 (`reports/nd/shape3_report.md`) built a lead predictor from the pinned code. "Lead" is the copy work before the
thread holding the last-stored HMX tile reads that tile; smaller lead means riskier. Its comparison with the four known
thread curves was after the fact: roughly consistent on the SM8750, inconsistent on the SM8650. This part tests the
predictor on outcomes nobody has seen.

## Seen before
- Part 1 and its lead table for the 20 agent prompts.
- The four thread curves.
- The predicted lead at every length 33–512 at 4, 5 and 6 threads (predictor only).
- **No call has been made with a prompt cut to any of these lengths.**

## Design
- **Board:** SM8750 (v79) `1d9c8f40`, pinned build 99b95488c, NPU lane started by `bench.board`.
  - Settings: `-c 4096 -np 1 --cache-ram 0`, `-lv 4`, `-fit off`.
  - `GGML_HEXAGON_NHVX=5`. Validity: the lane log must read `hwinfo: threads 5`.
- **Why the SM8750 and 5 threads:**
  - On v79 the multiply copy carries the variation (C4).
  - At 5 threads Llama varied partly on the agent prompts (67% / 57% bit-identical), so a length can move either way.
  - All 14 lengths below keep the same predicted lead within ±3 tokens at 5 threads (at 6 threads only 7 of 14 do).
- **Model:** `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`.
- **Prompts:**
  - The first 4 agent prompts of `reports/data/nd_m9_first20.json`, each wrapped by the server's chat template
    (`/apply-template`) and tokenized by the server (`/tokenize`, `add_special`).
  - `prepare` stops unless the counts equal the chat endpoint's own (722, 733, 726, 737; lane logs of
    `m9_threads_sm8750`).
  - Each prompt is cut to its first T tokens.
- **Lengths:** 14 values from 75 to 215 tokens, all inside one 512-token batch, so the number of batches does not
  change.
- **Call:** `/completion` with the token ids; temperature 0, seed 0, `cache_prompt` false, 16 answer tokens, top-20
  log-probabilities.
- **Passes:**
  - **SA:** lengths in the order below; **SB:** the reverse. Each pass has its own server start.
  - 5 reps × 14 lengths × 4 sources = **280 calls per pass**.
  - Cooling 36.0 °C and ≥ 10 min before each pass (the SM8750 rule).
- **Tools:** `bench/nd_shape_run.py` (tests `tests/test_nd_shape_run.py`: 7 pass; mutations caught 10 of 10).
  Driver: `results/nd/run_shape3_sm8750.sh`.

## Predictions (fixed now; `bench.nd_shape` at 4521d53, Llama 3B, 5 threads)
| order | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| length T | 155 | 196 | 85 | 175 | 115 | 135 | 205 | 75 | 145 | 185 | 124 | 215 | 105 | 165 |
| predicted lead | 3 | 50 | 23 | 26 | 3 | 35 | 38 | 3 | 19 | 14 | 39 | 26 | 19 | 38 |

- **Direction, from the mechanism:** a larger lead means **more** bit-identical.
- Kendall tau-b between length and lead over these 14 is +0.28, so length alone is only weakly tied to the
  prediction.

## Measure
Per pass and length: `bench.nd_probs`'s bit-identical share, the share of identical-prefix positions whose
log-probability spread across that length's calls is 0, pooled over the 4 sources. The session's first 2 calls are set
aside, as M9-17.

## Rule
Per pass: tau-b between the predicted lead and the bit-identical share over the 14 lengths.

| reading | rule |
|---|---|
| **uninformative** | fewer than 3 lengths below 0.99 in either pass (nothing to predict) |
| **supported** | tau-b ≥ +0.40 in both passes |
| **contradicted** | tau-b ≤ 0 in both passes |
| **undetermined** | anything else |

- The rows above are checked in this order.
- Also reported: tau-b between **length** and share in each pass, and failed calls.
- If length correlates with the share more strongly than the lead does, the report says so. It does not change the
  reading.

## Expected (a guess)
"Supported" or "undetermined". Low confidence:
- part 1 matched the SM8750 only roughly;
- short prompts may hardly vary at all (variation grows with prompt length), which would make the run uninformative.

## Limits, stated now
- One model, one chip, one thread count.
- Prompts cut from 4 agent prompts. Cut prompts end mid-text, which does not matter for repeatability.
- 14 lengths: tau-b ≥ 0.40 on 14 points is about p = 0.03 one-sided per pass. Two passes are required.
- **The predictor ignores timing.** A "contradicted" reading is evidence that geometry alone does not order the risk.

## Board time (estimate)
2 × (280 short calls, about 5 min) + cooling ≈ **45–60 min** on the SM8750. **Needs Gagan's OK** (the SM8750 is his).

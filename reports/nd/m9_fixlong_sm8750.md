# nd module 9, amendment M9-S53 (#36) / the 3-thread fix on long prompts for the six sweep models, SM8750: report

## Status
DONE. Amendment M9-S53 (`reports/nd/m9_cause_prereg.md`, fixed `caf6f83` before any run). Driver `results/nd/run_m9_s53.sh`
(S), run by G's session unchanged; scored by S.
- **When:** 2026-11-17, 06:36–09:48 laptop time (G's). **Board:** SM8750 `1d9c8f40`, pinned 99b95488c, 3 HVX threads.
- **Reading (registered): 6 of 6 models "the safe thread count holds on long prompts"**: 0 varying cells of 72 in both
  passes for every model. **Expected (a guess): "holds" for all 6. Met.**

M9-S38's length sweep (6 FaultExplainer TEP sources, 12 lengths 50–2,500 tokens, 5 reps, 16 answer tokens) per model, each
model's own chat template and tokenizer. Data: `results/nd/m9_fixlong_sm8750/`.

## Validity
| check | result |
|---|---|
| model files | pushed one at a time, sha256 equal to the build record, deleted after their two passes (6 / 6) |
| lane logs | every pass `hwinfo: threads 3`, all layers offloaded (29, 17, 29, 25, 27, 37) |
| prepare | every model's 6 sources at least 2,500 tokens with its own tokenizer (2,631 to 2,854), so every length ran |
| calls | 12 passes × 360 = 4,320, all ok; 0 failed |
| cooling | ≤ 36.0 °C and ≥ 10 min before each pass; start readings 33.8–38.0 °C (read just after the check passed); 77.6–81.9 °C at pass end |

## Results
| model | LA: varying cells (of 72) | LA: long cells (of 30) | LB: varying | LB: long | reading |
|---|---|---|---|---|---|
| Qwen3-0.6B | 0 | 0 | 0 | 0 | holds |
| Llama-3.2-1B | 0 | 0 | 0 | 0 | holds |
| Qwen2.5-1.5B | 0 | 0 | 0 | 0 | holds |
| SmolLM2-1.7B | 0 | 0 | 0 | 0 | holds |
| gemma-2-2b | 0 | 0 | 0 | 0 | holds |
| Qwen2.5-3B | 0 | 0 | 0 | 0 | holds |

## Reading (as registered)
Every model reads **"the safe thread count holds on long prompts"**: **6 of 6**.

## What it means, in plain words
1. **On the SM8750, 3 threads gives identical answers for all six models on prompts up to 2,500 tokens**, not only on
   the ~700-token agent prompts (M9-S46). Together with M9-S45a (Llama 3.2 3B) that is seven models.
2. **The fix carries across prompt length as well as across models** on this chip, at +2–15% time (M9-S46).

## Limits restated
- One prompt family: at 50–1,900 tokens each length is one prompt per model (the six sources share their first ~2,200
  tokens; recorded in the registration); only the 2,500-token cells are six different prompts. M9-46 (G, queued) tests
  distinct prompts at 6 threads.

## Verification
| step | result |
|---|---|
| ran it | 12 passes × 360 calls, 0 failed (G's session) |
| self-tests | `tests/test_nd_length_sweep.py` (15 pass on the merged code; `fixlong` tests caught 4 / 4 mutations, caf6f83) |
| independent re-derivation | varying cells recounted per pass by comparing each call's full token record as a sorted JSON string per (length, source), first 2 calls set aside: 0 in all 12 passes (864 cells), equal to `fixlong`'s (relative difference 0) |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| the chip heats during a pass | rises | 33.8–38.0 → 77.6–81.9 °C | OK |

## Disagreements recorded, not resolved
- None.

## Blocked / needs a decision
- None.

## What I could not verify
- Prompts that differ from their first token (M9-46 covers this at 6 threads, not at 3).

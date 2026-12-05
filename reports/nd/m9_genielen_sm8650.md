# nd module 9, amendment M9-S52 (#26, length part) / Qualcomm Genie on prompts up to 1,900 tokens, SM8650: report

## Status
DONE (SM8650 part). Amendment M9-S52 (`reports/nd/m9_cause_prereg.md`, fixed `5d127ee` before any run; order changed before
any run, recorded). Driver `results/nd/run_m9_s52.sh`, runner `bench/nd_genie.py` (length mode).
- **When:** 2026-11-17, 10:33–11:39 laptop time. **Board:** SM8650 `ab8f6592`, the M9-S8 Genie bundle (Llama 3.2 3B
  Instruct, AI Hub v75 export), config `genie_config_nd_cap60.json` (sha256 `351760d6…`, checked).
- **Reading (registered): "Genie is repeatable up to 1,900 tokens"**: 0 varying cells of 66 in both passes.
  **Expected (a guess): the same. Met.**

## Validity
| check | result |
|---|---|
| request file | sha256 `99b3e144…` checked; 66 prompts, every one a token-exact round trip of M9-S38's ids |
| Genie's own prompt-token count | equal to the cell's length for **every** call (gap 0 in all 660): Genie tokenized the text into exactly the token counts llama.cpp's runs used |
| config | sha256 `351760d6…` on every row |
| calls | 330 + 330, all ok; 0 failed |
| cooling | ≤ 35.1 °C and ≥ 10 min before each pass; 76–78 °C at the end (`after` files) |
| no other board process | the driver waited for llama-server and test-backend-ops to be absent |

## Results
| pass | cells (length × source) | varying cells | long cells (≥ 700) varying | failed |
|---|---|---|---|---|
| GA (order A) | 66 | **0** | 0 of 24 | 0 |
| GB (order B) | 66 | **0** | 0 of 24 | 0 |

Median call by length (GA / GB): 50 tokens 4.1 / 4.0 s … 700 tokens 4.5 / 4.5 s … 1,900 tokens 5.5 / 5.5 s (every call
reloads the model; Genie's own design).

**Against llama.cpp on the same chip, the same prompts (one prompt per length up to 1,900 tokens):**
| runtime and setting | long cells varying (≥ 700 tokens, of 24 per pass up to 1,900) |
|---|---|
| **Genie** (M9-S52) | **0 / 0** |
| llama.cpp, 2 threads (M9-S45b) | 22 / 20 (of the 24 cells at 700–1,900) |
| llama.cpp, 3 threads (M9-S38) | 24 / 24 |
| llama.cpp, default 4 threads with the 100 µs wait / without | M9-S50, running |

## Reading (as registered)
0 varying cells (all lengths) in both passes: **"Genie is repeatable up to 1,900 tokens"**.

## What it means, in plain words
1. **Qualcomm's own runtime gives identical answers on the long prompts where llama.cpp's NPU backend varies most** on
   the same chip, with the same model (Llama 3.2 3B Instruct, Qualcomm's own export) and token-identical inputs. Together with M9-S8 (0 of 396 reply
   pairs on ~700-token agent prompts), Genie has not varied in any test on this chip.
2. **This points at llama.cpp's Hexagon backend, not the NPU itself.** It does not say which part: Genie uses its own
   export of the model, its own kernels, and a fresh process per call.

## Limits restated
- Reply text only (Genie gives no log-probabilities), 60-token answers; one prompt family (11 distinct prompts up to
  1,900 tokens); the SM8650 only (G's SM8750 bundle is a 1B model).

## Verification
| step | result |
|---|---|
| ran it | 2 passes × 330 calls, 0 failed |
| self-tests | `tests/test_nd_genie.py` 9 pass (the 5 length tests caught 7 / 7 mutations, 5d127ee) |
| independent re-derivation | varying cells recounted from the rows by grouping reply texts per (length, id) without `analyse_lengths`: 0 of 66 in both passes; Genie's prompt-token counts equal the lengths in all 660 calls |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| longer prompts take longer | rises | 4.0–4.4 s (≤ 480) → 5.5 s (1,900) | OK |

## Disagreements recorded, not resolved
- None.

## Blocked / needs a decision
- None.

## What I could not verify
- The 75-token cells' median call is 1.7 s against ~4 s for the others (post hoc; shorter replies there, not checked).
- Genie on the SM8750 (G's bundle is Llama 3.2 1B, context 4,096; the comparison proposed by G awaits Shubham).

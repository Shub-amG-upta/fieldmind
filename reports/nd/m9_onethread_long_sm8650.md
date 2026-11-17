# nd module 9, amendment M9-S57 (#39) / 1 thread on long prompts on the SM8650: report

## Status
DONE. Amendment M9-S57 (`reports/nd/m9_cause_prereg.md`, fixed `1f0d750` before any run). Driver `results/nd/run_m9_s57.sh`.
- **When:** 2026-11-17, 14:04–15:01 laptop time. **Board:** SM8650 `ab8f6592`, pinned 99b95488c, 1 HVX thread.
- **Reading (registered): "the safe thread count holds on long prompts"**: 0 of 72 cells varying in both passes, every
  length from 50 to 2,500 tokens. **Secondary:** 0 first-occurrence-only cells in both passes (nothing to report first).
  **Expected (a guess): "holds", or "partial" through first-occurrence cells only. Met ("holds").**

M9-S38's length sweep (the 6 shared-prefix TEP sources, 12 lengths, 5 reps, 16 answer tokens), as M9-S45b and M9-S50.
Data: `results/nd/m9_onethread_long_sm8650/` (`result.json`, `summary.json`).

## Validity
| check | result |
|---|---|
| lane logs | `hwinfo: threads 1`, 29/29 layers offloaded, both passes |
| calls | 2 × 360, all ok; 0 failed |
| cooling | ≤ 35.1 °C and ≥ 10 min before each server start (35.1 and 31.4 °C before; 55–57 °C after) |

## Results
| pass | varying cells (of 72) | long cells varying (of 30) | first-occurrence only | failed | median call |
|---|---|---|---|---|---|
| LA | **0** | 0 | 0 | 0 | 2.86 s |
| LB | **0** | 0 | 0 | 0 | 2.86 s |

**The SM8650 on the same prompts, long cells varying (≥ 700 tokens, of 30, pass A / pass B):**
| setting | long cells varying | reading |
|---|---|---|
| default, 4 threads (M9-S50) | 30 / 30 | – |
| 80 µs wait (M9-S50) | 26 / 29 | does not hold |
| 100 µs wait (M9-S50) | 4 / 1 | partial |
| 2 threads (M9-S45b) | 28 / 26 | (less repeatable) |
| **1 thread (M9-S57)** | **0 / 0** | **holds** |

**Cost: median call by length, mean of the two passes (default and 100 µs from M9-S50):**
| tokens | 50 | 160 | 480 | 700 | 1,000 | 1,400 | 1,900 | 2,500 |
|---|---|---|---|---|---|---|---|---|
| default | 1.09 s | 1.15 | 1.64 | 1.98 | 2.49 | 3.10 | 3.95 | 4.95 |
| 100 µs wait | 1.14× | 1.14× | 1.07× | 1.17× | 1.12× | 1.16× | 1.16× | 1.17× |
| 1 thread | 2.12× | 2.10× | 1.81× | 1.79× | 1.64× | 1.69× | 1.67× | 1.73× |

## Reading (as registered)
0 varying cells (all 72) in both passes: **"the safe thread count holds on long prompts"**.

## What it means, in plain words
1. **On the SM8650, 1 thread gives identical answers at every prompt length up to 2,500 tokens**, where the default varies
   at every length from 110 tokens and the 100 µs wait lets a little through at 1,900–2,500.
2. **The SM8650's recommendation is now complete:** the 100 µs wait for prompts up to ~1,400 tokens (+7–17 % per call) and
   1 thread for anything longer (+64–112 %; the relative cost falls as prompts get longer, about 1.7× from 1,000 tokens).
3. **No first-call difference appeared here** (unlike call 14 on the agent prompts), so the call-14 effect did not affect
   this result.

## Limits
- One prompt family: up to 1,900 tokens each length is one prompt (M9-S58, #45, repeats this with distinct prompts).

## Verification
| step | result |
|---|---|
| ran it | 2 passes × 360 calls, 0 failed |
| self-tests | `tests/test_nd_length_sweep.py` 19 pass (`fixlong` 4 / 4 mutations, `first_only` 3 / 3, 1f0d750) |
| independent re-derivation | varying cells recounted per pass by comparing full token records as sorted JSON strings per (length, source), first 2 calls set aside, without `varying_cells`: 0 of 72 in both passes (relative difference 0) |
| mutation check | not applicable (no new code in this run) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| 1 thread is slower than 4 | slower | 1.64–2.12× at every length | OK |
| longer prompts take longer | rises | 2.3 s (50 tokens) → 8.5 s (2,500) | OK |

## Disagreements recorded, not resolved
- None.

## Blocked / needs a decision
- None.

## What I could not verify
- Distinct prompts (M9-S58, queued).

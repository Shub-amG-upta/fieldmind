# nd module 9, amendment M9-S44 (#29) / `-ub 4` as a fix, SM8750 part: report

## Status
DONE (SM8750 part). Amendment M9-S44 (`reports/nd/m9_cause_prereg.md`, fixed `32f74d6` before any run). Driver
`results/nd/run_m9_s44.sh sm8750`, run by G on his board unchanged; scored by S. The SM8650 part is running.
- **When:** 2026-11-16, about 20:29 (after M9-43) to 22:46 laptop time. **Board:** SM8750 `1d9c8f40`, pinned 99b95488c (W: `pin-swait` f7a381369).
- **Reading (registered): 2, "`-ub 4` fixes it, at a higher cost".** U4 is repeatable in both passes (0 of 20 prompts
  varying, 0 failed), but its median call (16.9 s) is about 7× the thread fix's and 6× the wait's.

Llama 3.2 3B Q4_0, NPU lane, `reports/data/nd_m9_first20.json` × 3 = 60 calls per arm, M9-S34's fuel-gauge method.
Text prompts only. Data: `results/nd/m9_ub4fix_sm8750/` (`result.json` = energy analysis).

## Validity
| check | result |
|---|---|
| lane logs | D, W: threads 6, `n_ubatch = 512`; U4: threads 6, **`n_ubatch = 4`**; T: threads 3 (8 / 8 as registered) |
| W build | `--version` commit f7a381369, checked by the driver before any arm |
| calls | 8 × 60, 0 failed |
| cooling | the driver waited for ≤ 36.0 °C and ≥ 10 min before every arm; the separate "before" readings are 33.0–36.1 °C (D_a's 36.1 was read just after the check passed) |

## Results
| arm | setting | share (primary) | prompts varying (of 20) | median call | gross J per call (fuel gauge) | chip °C |
|---|---|---|---|---|---|---|
| D_a | default, 6 threads | 0.300 | 15 | 2.27 s | 0.054 | 36.1 → 56.1 |
| U4_a | `-ub 4` | **1.000** | **0** | **16.95 s** | 0.324 | 33.8 → 62.3 |
| T_a | 3 threads | **1.000** | 0 | 2.46 s | 0.061 | 34.9 → 55.3 |
| W_a | 100 µs wait | **1.000** | 0 | 2.75 s | 0.052 | 35.3 → 55.7 |
| W_b | 100 µs wait | **1.000** | 0 | 2.75 s | 0.062 | 33.8 → 54.6 |
| T_b | 3 threads | **1.000** | 0 | 2.42 s | 0.047 | 33.0 → 54.2 |
| U4_b | `-ub 4` | **1.000** | **0** | **16.93 s** | 0.268 | 34.9 → 62.6 |
| D_b | default, 6 threads | 0.108 | 18 | 2.27 s | 0.051 | 35.7 → 56.1 |

Energy per call is the gauge's gross reading (magnitude, as read; TA's method). Ratios of gross J per call: U4 / T 5.3 (a) and
5.7 (b), U4 / W 6.3 (a) and 4.3 (b), U4 / D 6.0 (a) and 5.3 (b).

## Reading (as registered)
- U4: share ≥ 0.99 with 0 failed in both passes (repeatable).
- U4's median call (16.95 / 16.93 s) is **not** below T's (2.46 / 2.42 s) or W's (2.75 / 2.75 s): not reading 1.
- **Reading 2, "`-ub 4` fixes it, at a higher cost".** **Expected:** 2 on both chips. Met on the SM8750.

## What it means, in plain words
1. **Batches of 4 rows make every answer identical on the SM8750,** as M9-37 found, now in two more passes.
2. **But they are slow:** about 17 s per call against 2.4 s at 3 threads and 2.75 s with the wait, because prompts are read
   4 tokens at a time without the HMX unit. The gauge's energy per call follows the time (about 5–6× the other fixes).
3. **On this chip the cheapest repeatable setting stays 3 threads** (+8% time against the default here); the wait is next
   (+21%), `-ub 4` last (+650%).

## Post hoc, labelled
- **The 100 µs wait was fully repeatable in both W arms here** (0 / 20 prompts varying), while M9-42's pass B found 3
  prompts varying at 100 µs on this board. With 60 calls per arm here against 100 in M9-42, the two are not in conflict.

## Verification
| step | result |
|---|---|
| ran it | 8 arms × 60 calls, 0 failed (G); scored by S from the pushed rows |
| self-tests | `analysis.py --selftest` and `tests/test_nd_tune.py` unchanged since their last mutation checks |
| independent re-derivation | prompts varying recounted by comparing the token records as JSON strings (not `record_hash`): 15, 0, 0, 0, 0, 0, 0, 18, the same as the driver's counts for all 8 arms |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| `-ub 4` is slower than the default | slower | 16.9 s vs 2.27 s | OK |
| 3 threads is slower than 6 | slower | 2.42–2.46 s vs 2.27 s | OK |

## Disagreements recorded, not resolved
- **W100 here: 0 / 20 prompts varying in both passes; M9-42 pass B: 3 / 20.** Different session lengths (60 vs 100
  calls). Not explained.

## Blocked / needs a decision
- None.

## What I could not verify
- Whether `-ub 4` is as slow on the SM8650 (that part is running now).
- Energy below the time scale: the gauge's per-call figures follow call duration.

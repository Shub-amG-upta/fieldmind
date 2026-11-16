# nd module 9, amendment M9-S44 (#29) / `-ub 4` as a fix, SM8650 part: report

## Status
DONE (SM8650 part). Amendment M9-S44 (`reports/nd/m9_cause_prereg.md`, fixed `32f74d6` before any run). Driver
`results/nd/run_m9_s44.sh sm8650`. The SM8750 part is in `reports/nd/m9_ub4fix_sm8750.md` (reading 2).
- **When:** 2026-11-16 22:51 to 2026-11-17 01:32 laptop time (the driver was stopped while still waiting, before any
  call, for the 21:20–22:00 laptop shutdown, and restarted at 22:51). **Board:** SM8650 `ab8f6592`, pinned 99b95488c
  (W: `pin-swait` f7a381369, `--version` checked by the driver before any arm).
- **Reading (registered): 2, "`-ub 4` fixes it, at a higher cost".** U4 is repeatable in both passes (0 of 20 prompts
  varying, 0 failed), but its median call (23.3 s) is about 4× the thread fix's and 6.6× the wait's.

Llama 3.2 3B Q4_0, NPU lane, `reports/data/nd_m9_first20.json` × 3 = 60 calls per arm, M9-S34's fuel-gauge method.
Text prompts only. Data: `results/nd/m9_ub4fix_sm8650/` (`result.json` = energy analysis).

## Validity
| check | result |
|---|---|
| lane logs | D, W: threads 4, `n_ubatch = 512`; U4: threads 4, **`n_ubatch = 4`**; T: threads 1 (8 / 8 as registered) |
| calls | 8 × 60, 0 failed |
| cooling | the driver waited for ≤ 35.1 °C and ≥ 10 min before every arm; "before" readings 29.3–31.4 °C |

## Results
| arm | setting | share (primary) | prompts varying (of 20) | median call | gross J per call (fuel gauge) | chip °C |
|---|---|---|---|---|---|---|
| D_a | default, 4 threads | 0.165 | 18 | 2.98 s | 0.171 | 29.3 → 45.5 |
| U4_a | `-ub 4` | **1.000** | **0** | **23.32 s** | 1.277 | 31.2 → 47.5 |
| T_a | 1 thread | 0.964 | 1 | 5.90 s | 0.317 | 30.8 → 43.0 |
| W_a | 100 µs wait | **1.000** | 0 | **3.51 s** | 0.198 | 31.2 → 45.1 |
| W_b | 100 µs wait | **1.000** | 0 | **3.52 s** | 0.194 | 30.1 → 45.1 |
| T_b | 1 thread | 0.964 | 1 | 5.95 s | 0.324 | 29.8 → 43.2 |
| U4_b | `-ub 4` | **1.000** | **0** | **23.33 s** | 1.292 | 31.4 → 49.2 |
| D_b | default, 4 threads | 0.132 | 18 | 2.97 s | 0.175 | 31.0 → 45.7 |

Energy is the gauge's gross reading per call (magnitude, as read; TA's method). Ratios of gross J per call, pass a / b:
U4 / D 7.46 / 7.36; U4 / T 4.03 / 3.98; U4 / W 6.44 / 6.66; T / D 1.85 / 1.85; **W / D 1.16 / 1.11**.

## Reading (as registered)
- U4: share ≥ 0.99 with 0 failed in both passes (repeatable).
- U4's median call (23.32 / 23.33 s) is not below T's (5.90 / 5.95 s) or W's (3.51 / 3.52 s): not reading 1.
- **Reading 2, "`-ub 4` fixes it, at a higher cost".** **Expected:** 2 on both chips. **Met on both.**

## What it means, in plain words
1. **`-ub 4` makes every answer identical on the SM8650 too,** in both passes, but each call takes about 7.8× the
   default's time and energy. It confirms that the fault needs the HMX path; it is not a practical fix.
2. **On the SM8650 the cheapest repeatable setting is the wait:** +18% time and +11–16% energy per call against the
   default, where 1 thread costs about 2× in both. (On the SM8750 it is 3 threads, +8%.)

## Post hoc, labelled (not in the rule)
- **Both 1-thread arms had one odd call, the same one:** call 14, the first time prompt 14 is asked in the session; its
  probabilities differ from that prompt's two later calls (identical to each other), while the reply text is the same.
  It repeated exactly in T_a and T_b, so it is a deterministic first-occurrence effect in this setup, not run-to-run
  variation. It was not seen in M9-S39's 500-call validation at 1 thread (same prompts, no 3-prompt warm-up before the
  calls). Cause not tested; recorded only.

## Verification
| step | result |
|---|---|
| ran it | 8 arms × 60 calls, 0 failed |
| self-tests | `analysis.py --selftest`, `tests/test_nd_tune.py` unchanged since their last mutation checks |
| independent re-derivation | prompts varying recounted by comparing token records as JSON strings (not `record_hash`): 18, 0, 1, 0, 0, 1, 0, 18, the same as the driver's for all 8 arms; the odd call located by `odd_calls` (a third route) |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| `-ub 4` is slower than the default | slower | 23.3 s vs 2.97 s | OK |
| 1 thread is slower than 4 | slower | 5.9 s vs 2.97 s | OK |
| the wait is slower than the default | slower | 3.5 s vs 2.97 s | OK |

## Disagreements recorded, not resolved
- **The 1-thread arms' odd call (call 14, both passes)** against M9-S39's 500 / 500 at 1 thread. Not explained.

## Blocked / needs a decision
- None.

## What I could not verify
- Why prompt 14's first call differs at 1 thread in this session layout (the warm-up prompts are one difference).

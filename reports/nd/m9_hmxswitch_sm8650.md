# nd module 9, amendment M9-S48 (#28) / the HMX switch on the SM8650: micro-batch 4 against 5, twin of M9-37: report

## Status
DONE. Amendment M9-S48 (`reports/nd/m9_cause_prereg.md`, fixed before any run). Driver `results/nd/run_m9_s48.sh`
(G's `run_m9_37.sh` with the SM8650's serial, cooling and wait list).
- **When:** 2026-11-17, 05:24–08:14 laptop time. **Board:** SM8650 `ab8f6592`, pinned 99b95488c, default 4 HVX threads.
- **Reading (registered): 1, "the HMX switch"**: both `-ub 4` arms 1.000 (≥ 0.99), both `-ub 5` arms 0.000 (< 0.95).
  **Expected (a guess): 1. Met.** Same reading as M9-37 on the SM8750.

Llama 3.2 3B Q4_0, NPU lane, `reports/data/nd_m9_first20.json` × 5 = 100 calls per arm, first 2 calls set aside.
Data: `results/nd/m9_hmxswitch_sm8650/`.

## Validity
| check | result |
|---|---|
| lane logs | every arm `hwinfo: threads 4, hvx 4, hmx 1`, build 99b95488c; `n_ubatch = 4, 5, 5, 4` as registered (4 / 4) |
| calls | 4 × 100, all ok; 0 failed; 0 "@" replies |
| cooling | ≤ 35.1 °C and ≥ 10 min before each arm (30.5–31.4 °C at the start; 62–68 °C after) |

## Results
| arm | micro-batch | share (primary) | prompts varying (of 20) | prompts whose reply text varies | median call |
|---|---|---|---|---|---|
| UB4_a | 4 | **1.000** | 0 | 0 | 23.35 s |
| UB5_a | 5 | **0.000** | 20 | 10 | 14.76 s |
| UB5_b | 5 | **0.000** | 20 | 11 | 14.67 s |
| UB4_b | 4 | **1.000** | 0 | 0 | 23.64 s |

**Both chips (M9-37 on the SM8750, 6 threads; M9-S48 here, 4 threads):**
| | `-ub 4` (a / b) | `-ub 5` (a / b) | reading |
|---|---|---|---|
| SM8750 (M9-37) | 1.000 / 1.000 | 0.004 / 0.000 | 1, "the HMX switch" |
| SM8650 (M9-S48) | 1.000 / 1.000 | 0.000 / 0.000 | 1, "the HMX switch" |

## Reading (as registered)
Both UB4 ≥ 0.99 and both UB5 < 0.95: **reading 1, "the HMX switch"**, on both chips.

## What it means, in plain words
1. **On the SM8650 too, the variation switches on exactly where llama.cpp starts using the HMX unit:** with prompts fed
   4 tokens at a time (HVX only) every answer is identical; with 5 at a time (HMX used) every prompt varies, and for
   half of them the reply text itself changes.
2. **The mechanism is the same on both chips**: the fault needs the HMX path. That is what makes it one llama.cpp
   backend issue across two NPU generations, not two separate problems.
3. **`-ub 4` is not a practical fix here either:** 23.5 s per call against 14.7 s at `-ub 5` (and 2.97 s at the default
   micro-batch, M9-S44).

## Post hoc, labelled
- At 5 rows the reply text changes for 10–11 of 20 prompts in this session, more than at the default micro-batch on
  this chip (M9-S44 D: reply text not counted there); not compared further.

## Verification
| step | result |
|---|---|
| ran it | 4 arms × 100 calls, 0 failed |
| self-tests | `bench.nd_probs` / `bench.nd_tune` tests unchanged since their mutation checks |
| independent re-derivation | prompts varying recounted by comparing each call's full token record as a sorted JSON string: 0, 20, 20, 0, consistent with shares 1.000 / 0.000 / 0.000 / 1.000 (share 1.0 ⇔ 0 varying; share 0.0 ⇔ every prompt varying) |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| `-ub 4` (no HMX) is slower than `-ub 5` | slower | 23.5 vs 14.7 s | OK |

## Disagreements recorded, not resolved
- None.

## Blocked / needs a decision
- None.

## What I could not verify
- Why the HMX path varies (the mechanism; M9-43 / M9-S47 probe it).

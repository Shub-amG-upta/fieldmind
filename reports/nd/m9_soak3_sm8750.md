# nd module 9, amendment M9-S54 (#37) / a 2,000-call session with the 3-thread fix, SM8750: report

## Status
DONE. Amendment M9-S54 (`reports/nd/m9_cause_prereg.md`, fixed `caf6f83` before any run). Driver
`results/nd/run_m9_s54.sh` (S), run by G's session unchanged; scored by S.
- **When:** 2026-11-17, 04:44–06:27 laptop time (G's). **Board:** SM8750 `1d9c8f40`, pinned 99b95488c, 3 HVX threads.
- **Reading (registered): 1, "no odd call in 1,998"**: 0 odd calls, so the rate is below 0.15 % (95 %, rule of three:
  3 / 1,998). **Expected (a guess): 1. Met.**

Llama 3.2 3B Q4_0, NPU lane, `reports/data/nd_m9_first20.json` × 100 = 2,000 calls in one session, first 2 set aside.
Data: `results/nd/m9_soak3_sm8750/` (`result.json`).

## Validity
| check | result |
|---|---|
| lane log | `hwinfo: threads 3`, 29/29 layers offloaded, build 99b95488c |
| calls | 2,000, all ok; 0 failed |
| cooling | ≤ 36.0 °C and ≥ 10 min before (31.1 °C at the start) |

## Results
| measure | value |
|---|---|
| odd calls (primary) | **0 of 1,998** (calls 1–1,000: 0; 1,001–2,000: 0) |
| prompts varying (of 20) | 0 |
| "@" replies | 0 |
| median call | 2.87 s |
| chip °C | 31.1 at the start → 85.3 at the end |

## Reading (as registered)
**Reading 1, "no odd call in 1,998":** 0 odd calls.

## What it means, in plain words
1. **The SM8750's fix holds over a long session:** 2,000 calls at 3 threads, every answer identical for its prompt, with
   the chip going from 31 °C to 85 °C. The odd-call rate is below 0.15 % (95 %).
2. **It is the clean contrast to M9-44:** on the same chip, the 100 µs wait at 6 threads gave 71 odd calls of 596, all
   after call 100, while the chip heated the same way. So a long, hot session alone does not produce odd calls at
   3 threads.
3. **For the paper:** on the SM8750, recommend 3 threads; it is now tested on 2,000 calls in one session, on six more
   models (M9-S46) and on GSM8K (M9-41).

## Post hoc, labelled
- The chip reached 85.3 °C here, about as hot as M9-44's wait arms (84–87 °C), with no odd call; heat at this level is
  not enough by itself at 3 threads. M9-45 (G, queued) tests heat against the CPU clock with the wait.

## Verification
| step | result |
|---|---|
| ran it | 2,000 calls, 0 failed (G's session) |
| self-tests | `tests/test_nd_tune.py` (11) unchanged since its mutation check |
| independent re-derivation | odd calls recounted by comparing each call's full token record as a sorted JSON string against its prompt's most common record (not `record_hash`, not `odd_calls`): 0 of 1,998, 0 prompts varying; equal to the driver's (relative difference 0) |
| mutation check | not applicable (no new code; the scoring snippet was run on M9-44's W100_a rows before the run and gave its known 30 odd calls) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| the chip heats over a long session | rises | 31.1 → 85.3 °C | OK |

## Disagreements recorded, not resolved
- None.

## Blocked / needs a decision
- None.

## What I could not verify
- The rate for other models over long sessions (M9-S46's 3-thread arms were 100 calls each; M9-S53 adds long prompts).

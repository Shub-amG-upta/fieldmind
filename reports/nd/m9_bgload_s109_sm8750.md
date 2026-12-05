# nd module 9, M9-S109 / does the cheap fix (pin-hmxcap, HMX matmuls on 1 HVX thread) hold under background CPU load on the SM8750: report

## Status
DONE. Filler M9-S109 (`reports/nd/m9_cause_prereg.md`, "Fillers M9-S109 / S110 / S111", fixed 2026-11-21 04:39, before any call;
note 1 at 16:49 moved it to its own folder).
- **When:** 2026-11-21, 21:46–23:28 laptop time.
- **Board:** SM8750, Llama 3.2 3B Q4_0 (5aa3ece5…), NPU lane on `pin-hmxcap` (29fde96d6) with `ND_HMX_NHVX=1` (6 threads otherwise).
- **Arms:** palindromic Q_a (quiet), L_a (load), L_b (load), Q_b (quiet); 300 calls each (20 agent prompts × 15).
- **Load:** a second llama-server on the CPU lane (stock package, same model) answering a continuous request loop for the whole arm.

Synthetic plant data. Data: `results/nd/m9_bgload_s109_sm8750/`.

## Results
First 2 calls of each arm set aside (`bench.nd_tune.odd_calls`).

| arm | counted calls | odd | failed | median call | load calls during the arm |
|---|---|---|---|---|---|
| Q_a (quiet) | 298 | **0** | 0 | 2.65 s | 0 |
| L_a (load) | 298 | **0** | 0 | 3.84 s | 60 |
| L_b (load) | 298 | **0** | 0 | 3.85 s | 56 |
| Q_b (quiet) | 298 | **0** | 0 | 2.65 s | 0 |

**Pooled under load: 0 odd in 596 calls.** One-sided 95 % upper bound 0.50 % (rule of three).

## Validity (as registered)
- "nd hmxcap: HMX matmuls use 1" appears in every NPU lane log (4 of 4).
- ≥ 10 load calls in each L arm: 60 and 56.

## Pre-registered reading
**1, "the fix holds under load":** 0 pooled odd calls in L.
- **Expected:** 1. **Held.**

## What it means, in plain words
The cheap fix (only the HMX matrix step on one thread) keeps the v79 NPU repeatable while the CPU is busy serving a second model.
- The load costs about 45 % in speed (3.85 s vs 2.65 s per call) but no repeatability.
- This matches M9-49 (3-thread fix under load on this board) and S's M9-S87 (the same question on the SM8650).

## Verification
| step | result |
|---|---|
| ran it | 4 arms, 1,200 calls, 0 failed; lane logs checked for the hmxcap line; load-client counts logged |
| self-tests | driver unchanged from S's M9-S87 design; `bench.nd_tune` tests as before |
| independent re-derivation | a separate hash (sha1 over `repr` of id, log-probability and sorted top list per token): 0 of 20 prompts have more than one record in every arm, agreeing with `odd_calls` (0 / 0 / 0 / 0) |
| mutation check | not applicable (no new code) |

## Disagreements recorded, not resolved
None.

## Blocked / needs a decision
None.

## What I could not verify
- **Whether a heavier or different load (memory, GPU) would break it:** one load type only, as registered.
- **A stray duplicate start at 20:53** (another chat replaying an old command) was stopped before any call. It made no rows, and
  its two lines are kept at the top of `m9.log`.

# nd module 9, amendment M9-5 / does temperature decide the jitter? (SM8750): report

## Status
DONE. Amendment M9-5 (`reports/nd/m9_cause_prereg.md`, committed `9ec6cdb` before these runs; run under M9-6), 2026-11-13
06:51–08:05 laptop time.
- **Board:** `1d9c8f40` (SM8750, v79), the same boot.
- **Model and requests:** Llama 3.2 3B, the 20 agent prompts.
- **Restarts:** stopped once during the first cooling wait, before any call (logged).

Synthetic plant data; only model calls on the board; no energy figures. Data: `results/nd/m9_temp_sm8750/`.

## Why
On the SM8750, every m9 arm that removed the jitter ended cooler (62–77 °C) than every arm that did not (81–95 °C), for
Llama and Qwen3. So the thread and HMX settings were confounded with chip temperature.

## Results
| arm | setting | chip °C | ok | prompts with varying probabilities | bit-identical | reply pairs differing |
|---|---|---|---|---|---|---|
| H-cool | 6 HVX threads (default), 5 single-pass jobs, cooled to ≤ 36 °C before each | 33 → 66.8–68.3 per pass | 100 | **7 / 20** | **67.8%** of 648 | 8 / 200 |
| H-hot warm-up | 6 threads, 20 × 5, cooled start | 33.0 → 83.0 | 100 | **19 / 20** | – | – |
| **H-hot** | **`NHVX=2`, started 2 s after the warm-up, no cooling** | **75.7 → 79.6** | 100 | **0 / 20** | **100%** of 680 | 0 / 200 |

For reference, the M9-1 baselines (6 threads, hot, ending at 83–84 °C) were 0.2% and 11.9% bit-identical, with 20 and 18 of
20 prompts varying. Counting only their first 3 calls per prompt, 16 and 17 of 20 vary, against H-cool's 5 of 20 over its
first 3 passes.

**No "@" failures in any of the 200 scored calls,** cool or hot.

## Against the pre-registered reading
- H-cool varies (67.8% < 95%), **and** H-hot is 100% (≥ 95%).
- So: **"temperature does not decide it; the thread configuration does."**

**Deviation:** H-hot started at 75.7 °C, not above 80 °C as expected. The chip cools quickly while the next server
starts. It ended at 79.6 °C, near where the 6-thread baselines varied.

## What it means, in plain words
1. **The thread setting is the switch.** With 2 threads, calls stayed bit-identical with the chip at about 80 °C.
2. **Heat makes the default setting vary more.**
   - With 6 threads and a cool chip, about two thirds of positions were bit-identical.
   - Hot, almost none were: 0.2–12%, with nearly every prompt varying.
3. **So the m9 thread result stands, with a refinement:** temperature changes how much the default multithreaded path
   varies, not whether the thread switch removes it.

## Verification
| step | result |
|---|---|
| ran the module | 7 jobs, 300 calls, all `ok` |
| self-tests | board knobs 17 passed (06:25); `nd_queue.sh` REPS/ALLOW_ERRORS change syntax-checked and exercised (H-cool ran with REPS = 1) |
| independent re-derivation | H-hot: tool `share_bit_identical` 1.0 over 680 positions; a raw-row count gives 0 of 20 prompts with varying sequences. H-cool: the tool gives 67.75% over 648 positions; a raw-row count gives 7 of 20 prompts varying. |
| mutation check | none (no new analysis code) |

## Disagreements recorded, not resolved
- **H-cool restarts the server for each pass,** while the baselines use one server for all 5 passes. On the SM8650 a
  restart adds nothing (m1); on the SM8750 that is not tested. Part of H-cool's lower variation could come from fresh
  sessions, not temperature.
- **The H-hot start temperature** was 75.7 °C instead of above 80 °C (above).

## What I could not verify
- **How heat changes the default path:** clock changes, timing between threads, or something else. Not measured.
- **The "@" bursts:** none appeared in this test (both cool and hot), so this test does not say whether they depend on
  temperature.

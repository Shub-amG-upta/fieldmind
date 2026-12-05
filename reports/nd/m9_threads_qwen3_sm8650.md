# nd module 9, amendment M9-12 / HVX thread sweep with Qwen3-1.7B on the SM8650 (v75): report

## Status
DONE. Amendment M9-12 (`reports/nd/m9_cause_prereg.md`, committed `88d3c14` before any run).
- **When:** 2026-11-13, 19:46–21:43 laptop time.
- **Board:** QIDK SM8650 `ab8f6592`, the same boot as M9-11. The driver check passed (SM8650, commit 99b95488c, v75
  library).

Synthetic plant data; only model calls run on the board; no energy figures. Data: `results/nd/m9_threads_qwen3_sm8650/`.

## Results
Qwen3-1.7B Q4_0, NPU lane, 20 agent prompts × 5 calls per arm. Every lane log confirms N. 800 calls, all `ok`.

| N | arm | bit-identical (pre-registered measure) | reply pairs differing | median call |
|---|---|---|---|---|
| 1 | TA1 / TB1 | 96.6% / 96.6% | 0 / 0 of 200 | 4.08 s (2.0×) |
| 2 | TA2 / TB2 | 100% / 100% | 0 / 0 | 2.56 s (1.3×) |
| 3 | TA3 / TB3 | 100% / 100% | 0 / 0 | 2.19 s (1.1×) |
| 4 (default) | TA4 / TB4 | **88.9% / 77.0%** | 0 / 0 | 2.00 s |

## Pre-registered reading
**"None" (no consistent relation):** tau-b −0.18 overall and −0.18 in each pass.
- **Why it is not a threshold:** N = 1 is below 0.99 in both passes. The 1-thread arms are the cause, not the higher
  ones.
- **This reading stands as the registered result.**

## Post hoc, labelled: the first call after each server start
**What the 1-thread arms show:** in both 1-thread arms, all of the variation is one call, the session's first (prompt
0, repeat 0).
- It differs from that prompt's other four calls at 23 positions, by up to 0.71 nats, with the same reply.
- **The outlying first call is bit-identical across the two sessions,** and so are the other four calls. So it is a
  **deterministic cold-start effect**, not run-to-run noise.

**With each session's first call set aside** (computed after seeing the data): N = 1, 2, 3 are all 100% in both passes,
and N = 4 is 88.9% / 77.0%. That reads as **threshold at k = 3**.

**The same effect in earlier data (a scan of every m9 arm for a lone outlying first call):** found in 2 of 29 arms whose
first prompt was otherwise stable. Both are on the SM8650:
- this sweep's 1-thread arms;
- M9 B2 (`NHMX=0`, 12 Nov), whose single residual varying prompt ("B2: prompt 0" in `m9_cause.md`) is this effect.

Not seen on the SM8750, nor in the Llama arms of M9-11.

## What it means, in plain words
1. **Qwen3 on the SM8650 is repeatable up to 3 threads and varies at 4** (the default), in both passes.
   - Llama on the same chip already varies at 2 threads (M9-11).
   - **So the safe thread count depends on the model as well as the chip.** Across the three curves measured:

     | model, chip | safe up to |
     |---|---|
     | Llama, SM8650 | 1 |
     | Qwen3, SM8650 | 3 |
     | Llama, SM8750 | 3 (pass A only) |

   - **The direction never reverses:** adding threads never made repeatability better.
2. **A second, separate effect: the first call after a server start can be different but fixed.**
   - Seen for Qwen3 at 1 thread, and once at `NHMX=0`.
   - **Practical rule:** discard one warm-up call per server start before measuring repeatability or accuracy.
   - **Cause:** not tested. One-time initialisation on the first call is a guess.
3. **Qwen3's replies never changed on these 20 prompts, at any setting.** On the 100 prompts of m1b, they changed in 10.7%
   of pairs. So these 20 prompts have few near-ties for Qwen3, and the probabilities carry the signal here.

## Verification
| step | result |
|---|---|
| ran it | 8 arms, 800 calls, all `ok`; N confirmed by the lane logs |
| self-tests | `analysis.py --selftest` 9 pass (unchanged since 17:30) |
| independent re-derivation | the shares were recomputed by a separate implementation (identical-prefix positions, bit-identity across all calls), written for the post hoc check: 0.9661, 1.0000, 1.0000, 0.8894 / 0.9661, 1.0000, 1.0000, 0.7699. **Equal to the analyser (relative difference 0)** |
| mutation check | not applicable to the run; the analysis mutation check is in M9-11 |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| more threads → not more repeatable | s(4) ≤ s(3) | 0.889 / 0.770 ≤ 1.0 | OK |
| 1 thread repeatable (stated before) | s(1) ≥ 0.99 | 0.966 in both | **FAIL as registered**; explained post hoc by the first-call effect |

## Disagreements recorded, not resolved
- **The expectation "N = 1 at 100%" failed as registered:** the cause is the session's first call (post hoc). The
  registered reading is "none"; the post hoc reading is "threshold at 3". Both are reported; the registered one leads.
- **Thresholds differ by model on one chip:** Llama k = 1, Qwen3 k = 3. Not explained.

## Blocked / needs a decision
- **For the next pre-registration:** whether every later sweep should discard the first call per session. That would
  change a measure, so it is decided before the next run, never applied to these runs as their primary result.

## What I could not verify
- **The first-call effect's cause,** and why it appears for Qwen3 at 1 thread and not for Llama.
- **Whether 20 prompts are enough for Qwen3:** replies never changed here, but did on 100 prompts in m1b.

# nd module 9, amendment M9-S31 / op fusion and op batching on the SM8650 (v75), the twin of M9-31: report

## Status
DONE. Amendment M9-S31 (`reports/nd/m9_cause_prereg.md`, fixed `0172321` at 14:33, before any run and before M9-31's
result was pushed at 14:45).
- **When:** 2026-11-15, 14:34–16:12 laptop time.
- **Board:** SM8650 `ab8f6592`, pinned build 99b95488c, Llama 3.2 3B Q4_0, NPU lane at the default 4 HVX threads.
- **Run:** 20 agent prompts × 5 per arm; 600 calls, 0 failed.
- **Driver:** `results/nd/run_m9_s31.sh`; data `results/nd/m9_fusion_sm8650/`.

Synthetic plant data only in the prompts. No energy figures. Hard-path timings are laptop timings.

## Results
| arm | setting | validity | bit-identical (primary, first 2 calls aside) | reply pairs differing | median call |
|---|---|---|---|---|---|
| FU0_a | `GGML_HEXAGON_OPFUSION=0` | set in `start.txt` (no log line exists for it) | **0.0** | 39 / 192 | 3.11 s |
| OB1_a | `GGML_HEXAGON_OPBATCH=1` | lane log `n-ops 1` | **0.0** | 37 / 192 | 3.41 s |
| B0_a | pinned | `n-ops 1280` | **0.0** | 33 / 192 | 3.09 s |
| B0_b | pinned | `n-ops 1280` | **0.002** | 43 / 192 | 3.05 s |
| OB1_b | `GGML_HEXAGON_OPBATCH=1` | lane log `n-ops 1` | **0.0023** | 56 / 192 | 3.46 s |
| FU0_b | `GGML_HEXAGON_OPFUSION=0` | set in `start.txt` | **0.0** | 41 / 192 | 3.17 s |

Every lane log: `hwinfo: threads 4, hvx 4, hmx 1`, build 11371 (99b95488c).

## Pre-registered reading (M9-31's rule, in its words)
- **Op fusion off: "No effect"** (both arms < 0.95: 0.0, 0.0).
- **Op batch 1: "No effect"** (both arms < 0.95: 0.0, 0.0023).
- **B0 < 0.95 in both arms** (0.0, 0.002), so the run is informative.
- **Expected (stated before): "no effect" for both. Held.**

## What it means, in plain words
1. **Neither switch removes the variation on the SM8650.** Not fusing operations and not batching them leave every
   call varying, as on the SM8750 (M9-31: both "no effect").
2. **So on both chips the variation does not need op fusion or op batching.** That rules out two of the ingredients
   M9-30 proposed for "single operations do not vary, the model does".
3. **Batch 1 costs about 11% per call** (3.41 / 3.46 s against 3.05 / 3.09 s). It is not a fix.

## Verification
| step | result |
|---|---|
| ran it | 6 arms, 600 calls, 0 failed; settings confirmed per arm (above) |
| self-tests | no new code. The driver is M9-31's with the SM8650 serial, cooling and deadline (diff in the commit) |
| independent re-derivation | the bit-identical share recomputed from the raw rows by a separate walk (not `bench.nd_probs`): B0_b 1 / 510 = 0.002, OB1_b 1 / 430 = 0.0023. Equal to the analyser's; relative difference 0 |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| fusion off makes calls repeatable | ≥ 0.99 if fusion carries it | 0.0 / 0.0 | not supported |
| batch 1 makes calls repeatable | ≥ 0.99 if batching carries it | 0.0 / 0.0023 | not supported |

## Disagreements recorded, not resolved
- **Model against single operation (M9-30, and M9-S6c2 pending on this chip).** Every model call varies; on the SM8750
  no single operation does. Fusion and batching are now excluded on both chips; the cause stays open.

## Blocked / needs a decision
None.

## What I could not verify
- **That `GGML_HEXAGON_OPFUSION=0` reached the backend.** No log line prints it, as M9-31 states. The environment is in
  each `start.txt`.
- **v75's fused attention** (the main carrier on this chip, m9) is untouched by both switches. This run does not
  separate it.

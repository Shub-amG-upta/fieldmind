# nd module 9, amendment M9-9 / which HMX matrix-multiply loop carries the v79 variation: report

## Status
DONE. Amendment M9-9 (`reports/nd/m9_cause_prereg.md`, committed `12a00f3` before any run; timing moved by M9-10).
- **When:** 2026-11-14, 01:30–03:30 laptop time.
- **Board:** SM8750 `1d9c8f40`, the boot of 23:59.

Synthetic plant data; only model calls run on the board; no energy figures. Latency was measured under laptop load (M9-10).
Data: `results/nd/m9_loop_sm8750/`.

## Results
Llama 3.2 3B Q4_0, NPU lane, 6 HVX threads (default), 20 agent prompts × 5 calls. Every lane log confirms the change
(`n_ubatch`, `flash_attn`, `hvx 6, hmx 1`).

| arm | setting | prompt matrix multiply | bit-identical | prompts with varying probabilities | reply pairs differing | failed | median call |
|---|---|---|---|---|---|---|---|
| U0 | default (`-ub 512`) | HMX pipelined | 6.6% | 19 / 20 | 33 / 196 | 1 | 2.32 s |
| U32F | `-ub 32 -fa off` | HMX **synchronous** | **8.3%** | 19 / 20 | 23 / 196 | 1 | 4.63 s |
| U32 | `-ub 32` | HMX synchronous | 0.19% | 20 / 20 | 42 / 200 | 0 | 3.46 s |
| U64F | `-ub 64 -fa off` | HMX pipelined | **0.18%** | 20 / 20 | 35 / 200 | 0 | 3.85 s |
| U4F | `-ub 4 -fa off` | **HVX (control)** | **94.5%** | 2 / 20 | 8 / 200 | 0 | 18.5 s |
| U0b | default | HMX pipelined | 0.33% | 20 / 20 | 22 / 200 | 0 | 2.30 s |

Failed calls are the "@" token (M9-3).

## Pre-registered reading
- **Point 4 first:** "U4F must be repeatable (≥ 0.99). If it varies, the `MM_SELECT=1` result does not transfer to this
  route, and points 1–3 are not read."
- **U4F is 0.945, which is < 0.95, so it counts as varying. Points 1–3 are not read.** This is the registered result.

## Post hoc, labelled (M9-9 predates the first-call measure)
**Where the control's residual comes from:** all of U4F's variation is in **the first two calls of the session**
(prompts 0 and 1, repeat 0).
- Each differs from its prompt's other four calls, which agree with each other.
- Here **the reply text also changes** (8 reply pairs).
- With the first two calls set aside, U4F is **100%**. In every other arm, setting them aside changes nothing.

**So the control behaves as expected apart from the cold-start effect,** now also seen on the SM8750 (M9-12 found it on the
SM8650, at the first call only).

**With that caveat, descriptively:**
- the variation is present with the **synchronous** HMX loop (8.3%, 0.19%) as much as with the **pipelined** one
  (0.18–6.6%);
- it disappears when the matrix multiply is not on the HMX (U4F apart from cold start; `MM_SELECT=1`, 100%, in M9-1);
- fused attention on or off makes no consistent difference (U32 vs U32F).

**The overlap of HVX threads with HMX work in the pipelined loop is not needed.** The search moves to what both loops
share: the HMX kernel (`core_dot_chunk_fp16`) and its multithreaded input preparation (weight dequantisation and
activation staging into VTCM).

## What it means, in plain words
1. **My leading guess was wrong:** the variation is not caused by the pipelined loop's overlap. It happens even when HVX
   threads and the HMX unit take turns.
2. **The HMX matrix-multiply path itself carries it:** moving the multiply to HVX removes it, apart from a cold start.
3. **Cold start is a separate and practical finding:** on the SM8750, the first two calls after a server start can differ
   from all later calls, **including the reply**. Benchmarks should discard at least two warm-up calls per server start.

## Verification
| step | result |
|---|---|
| ran it | 6 arms, 600 calls, 2 failed ("@"); lane logs confirm every setting |
| self-tests | `bench.nd_probs` unchanged; no new code |
| independent re-derivation | the shares were recomputed by a separate implementation: all 6 equal the analyser's (relative difference 0); the first-two-calls-aside shares come from the same implementation |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| matrix multiply off HMX → repeatable | U4F ≫ U0 | 94.5% (100% without cold start) vs 6.6% | OK |
| smaller batch → slower prompt reading | latency up as `-ub` falls | 2.3 s (512) → 3.5–3.9 s (32–64) → 18.5 s (4) | OK |

## Disagreements recorded, not resolved
- **The registered control test failed** (94.5% < 99%), entirely because of the cold-start calls. The registered reading
  ("points 1–3 not read") leads; the post hoc reading is labelled.
- **U32F (8.3%) vs U32 (0.19%):** fused attention on looks worse, but the baselines also spread from 0.33% to 6.6%, so
  this difference is inside the noise.

## Blocked / needs a decision
None.
- **For the next pre-registration:** discard two warm-up calls per server start as the primary measure. That changes a
  measure, so it is decided before the next run.

## What I could not verify
- **Why the cold start reaches two calls here and one on the SM8650,** and why only some arms show it.
- **Which part of the shared HMX path varies:** the kernel, the dequantisation or the staging. That needs patched builds.

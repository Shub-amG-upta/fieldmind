# nd module 9, amendment M9-23 / the read-back fix (F1): report

## Status
DONE. Amendment M9-23 (`reports/nd/m9_cause_prereg.md`, committed `b9f889d` before any run).
- **When:** 2026-11-14, 22:16–23:14 laptop time.
- **Board:** SM8750 `1d9c8f40`.

Synthetic plant data; only model calls run on the board; no energy figures. Latency was measured under laptop load. Data:
`results/nd/m9_readback_sm8750/`.

## Build
**F1** (cf06b19cf): 99b95488c plus 9 lines in `hmx_matmul_worker_fn`. After `core_dot_chunk_fp16`, a volatile load of the
last 32-bit word of every output tile, before the job returns.
- **Pushed:** 26 files equal by sha256; `--version` printed cf06b19cf.
- **Every lane log** shows the arm's build and `hvx 6`.

## Results
Llama 3.2 3B Q4_0, 6 HVX threads, 20 prompts × 5.

| arm | bit-identical, primary | prompts varying | reply pairs differing | failed ("@") | median call |
|---|---|---|---|---|---|
| F1_a | 12.8% | 18 / 20 | 17 / 180 | 3 | 2.35 s |
| B0_a | 0.51% | 20 / 20 | 18 / 180 | 3 | 2.35 s |
| F1_b | 6.5% | 19 / 20 | 7 / 173 | 5 | 2.34 s |
| B0_b | 0.34% | 20 / 20 | 20 / 192 | 0 | 2.32 s |

## Pre-registered reading
**2, "no effect":** both F1 arms < 0.95.
- **Expected (a guess):** "no effect". **Held.**

## What it means, in plain words
1. **Reading back HMX's output on the HMX thread does not make the copy wait for HMX.** The variation and the "@" calls
   are unchanged, and the read-back costs nothing.
2. **This fits the M9-21 hypothesis:** the job is marked done when its HMX instructions have been *issued*, and a scalar
   load of VTCM returns whatever is there at that moment, instead of stalling until HMX has written it.
3. **Next:** the poll fix (M9-24) waits until HMX has actually overwritten a marker in every output vector.

## Verification
| step | result |
|---|---|
| ran it | 4 arms, 400 calls, 11 failed ("@"); build and `hvx 6` checked per lane log |
| self-tests | `bench.nd_probs` unchanged; no new analysis code |
| independent re-derivation | prompts varying, by pooled hashes of token, log-probability and top alternatives: 18–20 / 20 in every arm. This agrees with the shares |
| mutation check | not applicable (a one-function patch; presence checked by build hash) |

## Direction checks
| claim | expected if F1 worked | measured | |
|---|---|---|---|
| a read-back makes the default repeatable | F1 ≥ 0.99 | 0.128, 0.065 | hypothesis rejected |

## Disagreements recorded, not resolved
None.

## Blocked / needs a decision
None.

## What I could not verify
- **Whether the loads returned stale data** (no observation of VTCM contents).

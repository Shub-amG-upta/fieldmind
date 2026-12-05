# nd module 9, amendment M9-31 / do op fusion or op batching carry the variation? report

## Status
DONE. Amendment M9-31 (`reports/nd/m9_cause_prereg.md`, fixed `a87fe02` before any run; clock time corrected `7d01a19`).
- **When:** 2026-11-15, 11:33–13:01 laptop time, after M9-30.
- **Board:** SM8750 `1d9c8f40`. Pinned build 99b95488c in every arm; the arms differ only in one environment variable.

Synthetic plant data; only model calls run on the board; no energy figures. Data: `results/nd/m9_fusion_sm8750/`.

## Results
Llama 3.2 3B Q4_0, 6 HVX threads, 20 prompts × 5 (prompts of 630–815 tokens); primary measure with the first 2 calls set
aside. Every lane log shows build 99b95488c and `hvx 6`.

| arm | setting | bit-identical, primary | prompts varying | reply pairs differing | failed ("@") | median call | chip °C before → after |
|---|---|---|---|---|---|---|---|
| FU0_a | `GGML_HEXAGON_OPFUSION=0` | 6.3% | 19 / 20 | 32 / 192 | 0 | 2.40 s | 34.6 → 84.6 |
| OB1_a | `GGML_HEXAGON_OPBATCH=1` | 0.16% | 20 / 20 | 23 / 192 | 0 | 2.92 s | 34.6 → 92.2 |
| B0_a | default | 0.85% | 20 / 20 | 25 / 192 | 0 | 2.30 s | 33.8 → 82.6 |
| B0_b | default | 5.6% | 19 / 20 | 28 / 192 | 0 | 2.30 s | 33.0 → 83.4 |
| OB1_b | `GGML_HEXAGON_OPBATCH=1` | 0.19% | 20 / 20 | 38 / 188 | 1 | 2.86 s | 32.6 → 90.7 |
| FU0_b | `GGML_HEXAGON_OPFUSION=0` | 5.6% | 20 / 20 | 21 / 192 | 0 | 2.37 s | 33.8 → 82.6 |

**Validity:** both OB1 lane logs print `n-ops 1` (the default arms print `n-ops 1280`). FU0 has no log line for the
setting; each arm's `start.txt` records `GGML_HEXAGON_OPFUSION=0` in the server's environment.

## Pre-registered reading
- **Fusion off: 2, "no effect"** (both arms < 0.95: 0.063, 0.056). Both B0 < 0.95.
- **Batch 1: 2, "no effect"** (both arms < 0.95: 0.0016, 0.0019).
- **Expected (a guess):** both "no effect" or "partial". **Held.**

## What it means, in plain words
1. **The variation does not need fused operations.** With fusion off, the model varies as much as the default.
2. **It does not need operations to share a batch.** With one operation per batch, it varies at least as much.
3. **With M9-30,** two of the four candidate ingredients are now ruled out. What is left: the model's own matrix shapes
   and row counts, and real activations in place of random inputs. (With batch 1 the operations still follow each other
   closely, so "the NPU's state left by the previous operation" is not ruled out either.)
4. **Costs, for the record:** batch 1 is about 25% slower (2.86–2.92 s against 2.30 s) and runs hotter; fusion off about
   3–4% slower.

## Verification
| step | result |
|---|---|
| ran it | 6 arms, 600 calls, 1 failed ("@"); build, `hvx 6` and `n-ops` checked in every lane log |
| self-tests | `bench.nd_probs` unchanged; no new analysis code |
| independent re-derivation | prompts varying, by sha256 of each call's whole token, log-probability and top-alternative record (not the per-position share): 19–20 of 20 in every arm. Agrees with the shares |
| mutation check | not applicable (environment switches only; their effect is checked in the lane log or `start.txt`) |

## Direction checks
| claim | expected if it held | measured | |
|---|---|---|---|
| fusion carries the variation | FU0 ≥ 0.99 | 0.063, 0.056 | rejected |
| batching carries the variation | OB1 ≥ 0.99 | 0.0016, 0.0019 | rejected |

## Disagreements recorded, not resolved
- **Batch 1 looks lower than the default** (0.2% against 0.9% and 5.6%). Post hoc; the default's own two arms differ by
  more than that, so nothing is read from it.

## Blocked / needs a decision
None.

## What I could not verify
- **That `GGML_HEXAGON_OPFUSION=0` took effect inside the backend.** The variable is in the server's environment and the
  call time moved by 3–4%, but this build prints no line for it.

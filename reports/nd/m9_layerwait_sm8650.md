# M9-S80 (#66): #64's per-layer callback with the copy and hash replaced by a plain wait, SM8650 — report

## Status
DONE (SM8650 twin; the SM8750 half is `m9_layerwait_sm8750.md`, reading 2). **Registered reading on the SM8650: 2,
"a plain wait does not remove it"**: W share 0.000 / 0.004, **20 / 20 prompts varying in both passes**, the same as the
pinned build (D 0.002 / 0.002, 20 / 20). On this chip the wait had **no visible effect**. Same caveat as the SM8750, but
stronger: the wait was far shorter than the hash it was meant to copy (below). Run 18 Nov 23:36 – 19 Nov 00:41 (laptop
time), palindromic D_a W_a W_b D_b.

## Results (Llama 3.2 3B Q4_0, NPU lane, default 4 HVX threads, 20 agent prompts × 5, first 2 calls set aside)
| arm | build | wait rate (start-up calibration) | share bit-identical | prompts varying | odd calls | failed | median call s | cpu °C before / after |
|---|---|---|---|---|---|---|---|---|
| D_a | pinned 99b95488c | – | 0.002 | 20 | 71 | 0 | 3.052 | 34.9 / 64.7 |
| W_a | pin-layerwait 3bb3dc71b | 0.944 ns / byte | 0.000 | 20 | 74 | 0 | 3.402 | 31.6 / 74.4 |
| W_b | pin-layerwait | 0.943 ns / byte | 0.0039 | 20 | 76 | 0 | 3.298 | 32.0 / 74.8 |
| D_b | pinned | – | 0.0017 | 20 | 66 | 0 | 3.025 | 30.6 / 65.9 |

**The wait's length against the hash's (laptop-measured median calls, mean of the a / b passes):**
| run | added per call vs its own pinned arms |
|---|---|
| M9-S75 hash (copy + FNV-1a), SM8650 | 5.062 − 3.034 = **2.03 s** |
| M9-S80 plain wait, SM8650 | 3.350 − 3.039 = **0.31 s** (≈ 15 % of the hash) |

On the SM8650 the start-up calibration (host memcpy + hash) gave ~0.94 ns / byte, but the real per-layer hash in M9-S75
cost about **6.5×** that (SM8750: ~2.1×). So this run tested a much shorter delay than the hash, and cannot separate
"timing" from "reading the bytes". **M9-S82's 2.139 scale (derived on the SM8750) would not match the hash on this chip;
an SM8650 twin would need its own scale, ≈ 6.5 by the same derivation (2.03 / 0.31).**

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s80.sh sm8650` to "M9-S80 done"; driver's share / varying / odd per arm (table) |
| self-tests | scorers unchanged since their suites ran this session |
| independent re-derivation | prompts varying recounted from token ids + IEEE-754 bytes (`struct.pack('<d')`) of each token's top log-probs: 20 / 20 / 20 / 20 = driver 20 / 20 / 20 / 20 (0 % difference) |
| mutation check | not repeated (scorer code unchanged) |

## Validity (registered)
Default threads (`hwinfo: threads 4`) in every arm; "nd layerwait" printed once in each W lane log and absent from D;
D varies (0.002 / 0.0017 < 0.95). Valid.

## Disagreements recorded, not resolved
SM8750 halved the variation (10 / 20) with a wait ~half the hash; SM8650 shows nothing with a wait ~15 % of the hash. Both
fit "the delay was too short", but that is not tested; it is M9-S82's question.

## What I could not verify
Why the in-server tensor read costs 2–6.5× the start-up memcpy calibration (G's guess: `ggml_backend_tensor_get` from the
backend buffer is slower than host memcpy; not tested); per-layer timing on the board.

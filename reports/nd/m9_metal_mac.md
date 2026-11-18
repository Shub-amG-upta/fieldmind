# M9-S70 (#61): llama.cpp on the Apple M5 GPU (Metal), G's Mac — report

## Status
DONE. Reading **"repeatable"** in both passes: bit-identical share **1.000 / 1.000**, **0 / 0** of 20 prompts varying,
0 odd calls, 0 failed. Same pinned build (99b95488c), same model file and same prompts as the NPU runs. The Mac is not a
phone; this is a breadth point for "the runtime itself is repeatable on a GPU that is used one request at a time".
Run 18 Nov 10:09–10:11 and 10:51–10:53 (laptop time), each arm inside an SM8750 cooling gap.

## Results (Llama 3.2 3B Q4_0, sha256 5aa3ece5…, 20 agent prompts × 5 = 100 calls per arm, first 2 set aside)

| arm | layers on MTL0 | share bit-identical | identical-prefix positions | prompts varying | odd calls | failed | "@" | median call s |
|---|---|---|---|---|---|---|---|---|
| M_a | 29 / 29 | **1.000** | 680 | 0 | 0 / 98 | 0 | 0 | 1.152 |
| M_b | 29 / 29 | **1.000** | 680 | 0 | 0 / 98 | 0 | 0 | 1.141 |

- **The two passes agree with each other too:** every prompt's full token record (ids, logprobs, top alternatives) is
  identical in M_a and M_b (20 / 20), across a server restart 40 minutes apart.
- Zero-count bound: 0 odd of 196 calls gives a 95 % upper bound of 1.5 % per call (Clopper-Pearson, 1 − 0.05^(1/196)).

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s70.sh` ran to "M9-S70 done"; `bench.nd_probs analyse` and `bench.nd_stats one` per arm |
| self-tests | `tests/test_nd_probs.py` 8 passed |
| independent re-derivation | share recomputed from IEEE-754 byte patterns of the logprobs (`struct.pack`), not `jitter`'s max − min: 1.0 / 1.0 over 680 / 680 positions, the same; relative difference 0. Cross-pass record hashes: 20 / 20 equal |
| mutation check | `nd_probs.jitter`: `x == 0` → `x <= 1e-3`; `test_jitter_and_far_off_calls` failed; restored, 8 passed |

## Validity (registered)
| check | result |
|---|---|
| build | `llama-server --version`: commit 99b95488c (driver check) |
| model sha256 equals `bench.board.CANDIDATES` | yes (5aa3ece5…) |
| every layer on MTL0 | "offloaded 29/29 layers", device MTL0 Apple M5 in both lane logs |
| board runs always win | M_a started 10:09:36, 11 s after M9-S68's S1_b ended (10:09:25), ended 10:11:37; M_b started 10:51:53, 12 s after L_b ended (10:51:41), ended 10:53:54; the next board arms started 10:19:32 and 11:01:48. No overlap |

## Direction checks
| claim | expected (a guess, registered) | measured | OK/FAIL |
|---|---|---|---|
| Metal lane repeatable | share ≥ 0.99, ≤ 1 prompt varying, both passes | 1.000 / 1.000, 0 / 0 | OK |

## Constants introduced
None.

## Numbers that changed
None downstream. Adds a fourth repeatable non-NPU setting to the breadth table (llama.cpp CPU and Adreno GPU lanes
M9-S64, Apple Neural Engine M9-52, Metal here).

## Disagreements recorded, not resolved
None found. Note for the paper: repeatable here does not mean equal to the NPU or the board CPU; cross-device equality
was not measured and is not expected (different kernels).

## Blocked / needs a decision
None.

## What I could not verify
- The first two calls of each arm are set aside by rule and were not inspected for warm-up effects.
- Only one request in flight (`-np 1`); batched serving on Metal was not tested.

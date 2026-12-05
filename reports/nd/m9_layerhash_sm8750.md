# M9-S75 (#64): the #49 tool's exact callback inside llama-server (sync + host copy + FNV-1a hash per layer), SM8750 — report

## Status
DONE (SM8750 half; the SM8650 twin is S's, running). Reading **1, "the tool's callback removes it in the server"**: with
`pin-layerhash` the server is fully repeatable on v79 at the default 6 HVX threads (share 1.000 / 1.000, 0 / 0 of 20
prompts varying, 0 odd and 0 failed of 196), while the pinned build in the same run varies (0.118 / 0.005, 18 / 20).
Run 18 Nov 19:41–20:34 (laptop time), palindromic D_a H_a H_b D_b.

## Results (Llama 3.2 3B Q4_0, NPU lane, default threads, 20 agent prompts × 5, first 2 calls set aside)

| arm | build | share bit-identical | identical-prefix positions | prompts varying | odd calls | failed | median call s | cpu °C before / after |
|---|---|---|---|---|---|---|---|---|
| D_a | pinned 99b95488c | 0.1177 | 637 | 18 | 53 | 0 | 2.313 | 36.1 / 84.1 |
| H_a | pin-layerhash 5887f3c45 | **1.0000** | 673 | **0** | **0** | 0 | 3.733 | 34.2 / 73.8 |
| H_b | pin-layerhash | **1.0000** | 673 | **0** | **0** | 0 | 3.746 | 33.0 / 73.4 |
| D_b | pinned | 0.0053 | 564 | 20 | 60 | 0 | 2.327 | 33.8 / 82.6 |

- Cost: median call H / D = 3.740 / 2.320 = **1.61×** (the hash runs on the CPU over every layer output each step).
- The H arms end ~10 °C cooler than D: the chip spends more of each call waiting on the CPU-side hash.

**The step that matters (same chip, same prompts, same default threads):**

| run | what the server does after each layer | share (pass a / b) | prompts varying |
|---|---|---|---|
| M9-S67 | sync | 0.006 / 0.115 | 20 / 18 |
| M9-S69 | sync + full host copy | 0.270 / 0.094 | 15 / 18 |
| **M9-S75** | **sync + full host copy + FNV-1a hash** | **1.000 / 1.000** | **0 / 0** |
| M9-S61 (tool) | sync + copy + hash + log | — (reading 1) | 0 / 0 of 10 |

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s75.sh sm8750` ran to "M9-S75 done"; `bench.nd_probs analyse`, `bench.nd_stats one` per arm |
| self-tests | `tests/test_nd_probs.py` 8 passed |
| independent re-derivation | share recomputed from IEEE-754 byte patterns (`struct.pack('<d')`), prefix ending at the first token-id disagreement: D_a 0.1177 / 0.1177 (637 positions), H_a 1.0 / 1.0 (673), H_b 1.0 / 1.0 (673), D_b 0.0053 / 0.0053 (564); relative difference 0 |
| mutation check | `nd_probs.jitter` `x == 0` → `x <= 1e-3` fails `test_jitter_and_far_off_calls` (run this session for M9-S74 / M9-S72; same code, unchanged) |

## Validity (registered)
`hwinfo` default threads (6) in every arm; "nd layerhash" printed once in each H lane log and absent from both D logs;
D varies (0.118 / 0.005 < 0.95); `pin-layerhash` pushed with 26 files equal by sha256 and `--version` commit 5887f3c45.
The build is S's patch (`paper_nd/patches/s74_layerhash/`) applied by G on 99b95488c (tree f0b83a0a…).

## Direction checks
| claim | expected | measured | OK/FAIL |
|---|---|---|---|
| pinned varies | D share < 0.95 | 0.118 / 0.005 | OK |
| the tool's callback in the server | (no guess registered) | repeatable | reading 1 |

## Constants introduced
None.

## Numbers that changed
The cause section: the tool-vs-server puzzle (M9-S61 vs M9-S67 / M9-S69) is resolved on v79 at the level of "what
in the callback matters": the hash step, not the sync or the copy.

## Disagreements recorded, not resolved
- **Why the hash fixes it is not proven.** The registered meaning of reading 1: "a per-layer delay of the hash's size
  hides the race", consistent with the 100 µs wait results (a fixed delay before the output copy works on the SM8650,
  not fully on the SM8750). An alternative not excluded: the hash reads every byte of the copied output, which could
  also change memory ordering or cache state on the host side. A test that separates them: the same callback with a
  busy-wait of the hash's measured duration instead of the hash.
- **1.6× cost** makes this a mechanism pointer, not a fix: 3 threads repeats at 1.08–1.12× (M9-S68).

## Blocked / needs a decision
- Whether to register the "delay of equal duration instead of the hash" test (above). S's call.

## What I could not verify
- The SM8650 twin (S's, running). Board clock wrong; laptop times.

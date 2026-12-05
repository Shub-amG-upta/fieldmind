# M9-S69 (#57 lead): per-layer sync plus a host copy of each layer output, inside llama-server, SM8750 — report

## Status
DONE. Reading **2, "does not"**: on v79 the `pin-layercopy` server (sync after every `l_out-*` tensor **and** a full
`ggml_backend_tensor_get` of it to a host buffer) still varies: bit-identical share 0.2696 / 0.0943 (registered bar for
"removes": ≥ 0.99; for "does not": < 0.95 in both). Run on the SM8750 18 Nov 04:23–05:11 (laptop time). The last
cause-hunting run (Shubham's framing note, 03:40).

## Results (Llama 3.2 3B Q4_0, NPU lane, default 6 HVX threads, 20 agent prompts × 5, first 2 calls set aside)

| arm | build | share bit-identical | identical-prefix positions | prompts varying | odd calls (of ok) | failed (HTTP 500) | of which "@" rejected by the grammar (lane log) | median call s | cpu °C before / after |
|---|---|---|---|---|---|---|---|---|---|
| D_a | pinned 99b95488c | 0.0034 | 581 | 20 | 56 | 4 | 4 | 2.373 | 36.5 / 83.8 |
| LC_a | pin-layercopy 9bdb81d3c | 0.2696 | 612 | 15 | 34 / 76 | 22 | 22 | 2.685 | 35.3 / 89.2 |
| LC_b | pin-layercopy | 0.0943 | 636 | 18 | 46 | 2 | 2 | 2.773 | 34.6 / 81.4 |
| D_b | pinned | 0.0448 | 625 | 19 | 53 | 4 | 4 | 2.314 | 34.6 / 84.2 |

Every failed call is the known "@" garbage: the lane log shows `Unexpected empty grammar stack after accepting piece: @` for each (the driver's "at 0" counts "@" in returned replies, which the grammar never lets through). Median call LC / D = 2.729 / 2.344 = **1.16×** (reported only). Prompt-clustered interval of LC_a's odd rate
0.32–0.56 (Wilson 0.34–0.56).

Next to the earlier steps on the same chip and prompts:

| run | what the server does at each layer | share (pass a / b) | prompts varying |
|---|---|---|---|
| M9-S61 (eval-callback tool) | sync + copy + hash + log | — (reading 1) | 0 / 0 of 10 |
| M9-S67 (pin-layersync) | sync only | 0.006 / 0.115 | 20 / 18 |
| **M9-S69 (pin-layercopy)** | **sync + full copy to host** | **0.2696 / 0.0943** | **15 / 18** |
| M9-S69 D (pinned) | nothing | 0.0034 / 0.0448 | 20 / 19 |

## Verification
| step | result |
|---|---|
| ran the module | driver `results/nd/run_m9_s69.sh sm8750` ran to "M9-S69 done"; 4 × 100 rows, rc 0 each; `bench.nd_probs analyse` and `bench.nd_stats one` per arm (numbers above, from `*.analysis.json` and the driver log) |
| self-tests | `tests/test_nd_probs.py` 8 passed |
| independent re-derivation | bit-identical share recomputed from the raw rows by a different test: identical prefix ends at the first token-id disagreement, a position counts when the IEEE-754 **byte patterns** (`struct.pack('<d')`) of the logprobs are all equal, instead of `nd_probs.jitter`'s max − min spread = 0. D_a 0.0034 / 0.0034, LC_a 0.2696 / 0.2696, LC_b 0.0943 / 0.0943, D_b 0.0448 / 0.0448 (positions 581 / 612 / 636 / 625 both ways); relative difference 0. Also unchanged with the first 2 calls kept |
| mutation check | `nd_probs.jitter`: `x == 0` → `x <= 1e-3`; `test_jitter_and_far_off_calls` failed (0.3334); restored, 8 passed |

## Validity (registered)
| check | result |
|---|---|
| `hwinfo` default threads | 6 in all four lane logs: OK |
| LC lane logs contain "nd layercopy" | 1 line each in LC_a and LC_b, 0 in D_a and D_b: OK |
| D must vary (share < 0.95 in both) | 0.0034 / 0.0448: OK |
| build pushed by sha256 | 26 files equal by sha256, commit 9bdb81d3c (driver log 04:21:43) |

## Direction checks
| claim | expected | measured | OK/FAIL |
|---|---|---|---|
| the copy-out removes the variation (reading 1) | LC share ≥ 0.99, ≤ 1 prompt varying, both passes | 0.2696 / 0.0943; 15 / 18 varying | not met → reading 2 |
| the copy-out adds time | LC median > D median | 1.16× | OK (reported only) |

## Constants introduced
None. Bars from the registration (0.99, 0.95, ≤ 1 prompt).

## Numbers that changed
None downstream. The cause status in the paper stays "located (HMX with several HVX threads), not pinned to one
line"; the per-layer fix that works in `llama-eval-callback` (M9-S61) is still not reproduced inside the server, with
either the sync alone (M9-S67) or sync + copy (M9-S69).

## Disagreements recorded, not resolved
- **M9-S61 vs M9-S67/S69.** The tool is repeatable with a per-layer callback; the server with the same sync, and now
  with the same full copy, is not. What remains different (not tested): the tool **hashes** each tensor and **logs**
  it (more time per layer), runs a single prompt per process rather than a long-lived server, and has no HTTP / sampling
  path. Reading 2's stated meaning: "M9-S61's result came from something else in the tool (e.g. its extra work per
  layer)". Which part is **unexplained**; Shubham's framing note ends cause-hunting here, so it stays open.
- **LC shares sit above D (0.27 / 0.09 vs 0.003 / 0.045)**, and 5 of LC_a's 20 prompts did not vary. Whether the copy
  partly helps or the gap is run-to-run spread is **not established**: D itself moved 13× between passes, and LC_a had
  22 failed calls (fewer prompts complete enough to compare, 76 ok calls). Not claimed as "partly"; the registered
  reading is 2.

## Blocked / needs a decision
- **LC_a's 22 failed calls** (against 4 / 2 / 4): all are "@" garbage rejected by the grammar (lane log), the same
  failure as the default runs, more often in this arm. Whether the copy makes "@" more likely is not established (one
  arm; LC_b had 2). Follow it, or leave it recorded? S's call.
- **SM8650 twin** of M9-S69 is in S's queue (after M9-S67); its reading is S's.

## What I could not verify
- That the full copy actually read every `l_out-*` tensor on every call: only the start-up "nd layercopy" line is
  logged (no per-tensor logging, by design, to keep the time cost down).
- D_a started at 36.5 °C, above the SM8750's 36.0 °C rule: the reading is taken from the temperature probe after the
  cooling check passed; the rise is between the check and the `before` sample. Not repeated.
- The board clock is wrong; all times are laptop times.

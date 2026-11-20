# M9-S74 (#30): Cai et al.'s failing model, Phi-3.5-mini-instruct, on the NPU, SM8750 — report

## Status
DONE (SM8750 half; the SM8650 twin is S's). Reading **1, "the fix removes it for Phi"**: at the default 6 HVX threads
Phi-3.5-mini **varies** (share 0.0965 / 0.1023, 20 / 20 of 20 prompts varying) and **fails 23 / 9 calls** with garbage the
grammar rejects; at 3 threads it is fully repeatable with no failures (share 1.000 / 1.000, 0 / 0 varying, 0 odd of 196).
Run 18 Nov 15:36–16:41 (laptop time), palindromic D_a T_a T_b D_b. This ties our finding to the model in Cai et al.'s
published "numerical failures"; whether their failures had this cause is not something this run can show (different
tasks, different stack).

## Results (Phi-3.5-mini-instruct-Q4_0-pure-embq8.gguf, sha256 952d95c2…, S's pinned recipe; 20 agent prompts × 5)

| arm | HVX threads | layers | share bit-identical | identical-prefix positions | prompts varying | odd calls | failed (grammar rejects a garbage piece) | median call s | cpu °C before / after |
|---|---|---|---|---|---|---|---|---|---|
| D_a | 6 | 33 / 33 | 0.0965 | 684 | 20 | 51 / 75 ok | **23** | 3.856 | 36.5 / 86.1 |
| T_a | 3 | 33 / 33 | **1.0000** | 855 | **0** | **0 / 98** | **0** | 4.263 | 34.9 / 82.2 |
| T_b | 3 | 33 / 33 | **1.0000** | 855 | **0** | **0 / 98** | **0** | 4.282 | 34.6 / 82.6 |
| D_b | 6 | 33 / 33 | 0.1023 | 733 | 20 | 61 / 89 ok | **9** | 3.875 | 35.3 / 86.1 |

- **Failures:** every failed call is `Unexpected empty grammar stack after accepting piece` (lane log), the same failure
  as Llama's "@" calls but with a different garbage piece (not "@"). 32 of 196 default calls (16 %) fail, against 0 at
  3 threads: a far higher failure rate than Llama 3B Q4_0's (~2–7 %).
- Cost: median T / D = 4.273 / 3.866 = **1.11×** (G's Mac ran a 4-CPU Docker build during part of the run; laptop-measured
  times only).
- Pooled 3-thread bound: 0 odd of 196 calls, 95 % upper bound 1.5 % per call.

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s74.sh sm8750` ran to "M9-S74 done (sm8750)"; `bench.nd_probs analyse`, `bench.nd_stats one` per arm |
| self-tests | `tests/test_nd_probs.py` 8 passed (this session) |
| independent re-derivation | share recomputed from IEEE-754 byte patterns (`struct.pack('<d')`), prefix ending at the first token-id disagreement: D_a 0.0965 / 0.0965 (684 positions), T_a 1.0 / 1.0 (855), T_b 1.0 / 1.0 (855), D_b 0.1023 / 0.1023 (733); relative difference 0 |
| mutation check | `nd_probs.jitter`: `x == 0` → `x <= 1e-3`; `test_jitter_and_far_off_calls` failed; restored, 8 passed (same session, 16:03) |

## Validity (registered)
`hwinfo: threads 6, hvx 6` / `threads 3, hvx 3` as set; 33 / 33 layers offloaded in every arm; model in
`bench.board.CANDIDATES` and checked by sha256 at each start (pushed after Gagan's yes freed space; board and laptop
copies equal by sha256, `results/nd/m9_phi_sm8750/board_space.log`).

## Direction checks
| claim | expected (registered guess) | measured | OK/FAIL |
|---|---|---|---|
| Phi varies at the default | varies | 0.0965 / 0.1023, 20 / 20 | OK |
| 3 threads removes it | repeatable | 1.000 / 1.000, 0 / 0 | OK |

## Constants introduced
None.

## Numbers that changed
None downstream. Adds a seventh model (and the largest, 3.8B, 32 layers) to "the default varies, the thread count
fixes it" on the SM8750.

## Disagreements recorded, not resolved
- **Link to Cai et al.:** same model family and quantization class; their tasks and runtime differ. The paper may say
  "the model they report failing also varies here, and the thread count removes it", not "we explain their failures".
- **Failure rate with Phi (16 % of default calls) is much higher than with Llama 3B** (2–7 %). Whether that is the
  model's depth, its vocabulary, or chance is **not established** (one model, 196 default calls).
- D_a started at 36.5 °C, just above the 36.0 °C rule (probe read after the cooling check passed), as in earlier runs.

## Blocked / needs a decision
- SM8650 twin (D / 1 thread / 100 µs wait) is S's to start after #57: `run_m9_s74.sh sm8650`.

## What I could not verify
- Cai et al.'s exact failure cases (not reproduced here). Board clock wrong; laptop times.

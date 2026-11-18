# M9-S83 (#67): HMX-only HVX thread cap (`pin-hmxcap`, cap 3), SM8750 — report

## Status
DONE. Registered reading **3, "does not fix it"**: with HMX matmuls (and their output copy) capped at 3 HVX threads and
everything else at the default 6, **18 / 20 prompts vary in both C passes** (share 0.130 / 0.165, both < 0.95), against
20 / 20 at the default (0.0034 / 0.0035) and **0 / 0 at 3 threads everywhere** (share 1.000 / 1.000). So the race is not
confined to the HMX matmul phase: the threads used by the other multi-row ops matter too. Run 19 Nov 02:52–04:08 (laptop
time), palindromic D_a C_a T_a T_b C_b D_b, 20 agent prompts × 5.

## Results (Llama 3.2 3B Q4_0, NPU lane, 20 prompts × 5, first 2 calls set aside for varying / odd)

| arm | build | HVX threads (HMX / rest) | share bit-identical | prompts varying | odd calls | failed ("@" grammar rejections) | prompt pass ms / token (median) | generation tok / s (median) | median call s | cpu °C before / after |
|---|---|---|---|---|---|---|---|---|---|---|
| D_a | pinned 99b95488c | 6 / 6 | 0.0034 | 20 | 52 | 1 | 0.970 | 18.48 | 2.313 | 34.6 / 84.6 |
| C_a | pin-hmxcap 29fde96d6 | **3** / 6 | 0.1301 | **18** | 34 | **16** | 0.945 | 18.61 | 2.251 | 34.2 / 83.0 |
| T_a | pinned | 3 / 3 | **1.0000** | **0** | 0 | 0 | 0.970 | 16.87 | 2.506 | 34.2 / 81.5 |
| T_b | pinned | 3 / 3 | **1.0000** | **0** | 0 | 0 | 0.980 | 16.85 | 2.518 | 33.8 / 81.4 |
| C_b | pin-hmxcap | **3** / 6 | 0.1645 | **18** | 51 | 0 | 0.990 | 18.42 | 2.340 | 34.2 / 84.5 |
| D_b | pinned | 6 / 6 | 0.0035 | 20 | 56 | 0 | 0.985 | 18.43 | 2.307 | 34.9 / 84.1 |

- **Timings (S's ask 1, from the lane logs' `print_timing`, one line per successful call):** the prompt pass costs the same
  in every arm (0.945–0.990 ms / token), so on v79 the prompt pass is not slowed by 3 threads (S's lead 3). Generation:
  D and C ≈ 18.4–18.6 tok / s, T 16.9 (−9 %): the cap keeps generation at full speed, as designed, but does not remove the
  race. Median call T / D = 2.512 / 2.310 = 1.09×.
- **"@" (S's ask 1 and 2):** no successful call has a null log-prob in any arm. Failed calls are grammar rejections of a
  garbage piece (`Unexpected empty grammar stack`, 2 log lines per failure: D_a 2, C_a 32, others 0). **"@" is not removed
  by the cap:** C_a had 16 (in a burst), C_b 0; D 1 / 0. By S's test (2.3), "@" stays with the HMX matmul and its output
  copy at 3 threads, so both "@" and the small differences come from **outside** the HMX phase (or from its interaction
  with the other ops' threads); only 2 C passes, and "@" comes in sticky bursts, so the count per arm is noisy.

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s83.sh sm8750` ran all six arms to "M9-S83 done" (04:08:22); `bench.nd_probs analyse`, `bench.nd_stats` per arm |
| self-tests | `tests/test_board_env.py` + `tests/test_nd_probs.py`: 21 passed (this session, 04:10) |
| independent re-derivation | prompts varying recounted from (token id, IEEE-754 bytes of the log-prob) tuples of the successful calls, first 2 calls set aside: D_a 20, C_a 18, T_a 0, T_b 0, C_b 18, D_b 20 = the driver's figures, relative difference 0 |
| mutation check | `bench/board.py` `ND_HMX_NHVX` whitelist widened to any value: `test_hmx_cap_env_allowed_only_as_a_small_integer` failed, restored (at registration, 02:34); `nd_probs.jitter` mutation fails `test_jitter_and_far_off_calls` (earlier this session; code unchanged) |

## Validity (registered)
Both C lane logs print "nd hmxcap: HMX matmuls use 3 HVX threads (session 6, ND_HMX_NHVX=3)" once; D and T print none;
`hwinfo` threads 6 / 6 / 3 / 3 / 6 / 6 as set; D varies (0.0034 / 0.0035 < 0.95). All arms after the board's midnight
(same date). S notes the cap reaches the NPU job (`kparams->n_threads` → `htp_ops_context_set_n_threads`), so the HMX
matmul and its output copy did run at 3 in C.

## Direction checks
| claim | expected (registered guess "1 or 2") | measured | OK/FAIL |
|---|---|---|---|
| HMX-only cap removes the race | repeatable | 18 / 18 varying | FAIL against the guess (reading 3) |
| cap keeps generation speed | ≈ D | 18.61 / 18.42 vs 18.48 / 18.43 tok / s | OK |
| 3 threads everywhere repeatable | repeatable | 0 / 0 | OK |

## Constants introduced
None (the cap value 3 is the known safe v79 thread count from M9-S46 / M9-S76).

## Numbers that changed
None. Rules out "cap only the HMX phase" as a faster fix on v79; the fix stays 3 threads for every op (1.09× here).
The C share (0.13–0.16) is higher than D's (0.003): the cap reduces the race somewhat but far from the 0.95 line.

## Disagreements recorded, not resolved
- **The guess was wrong** (expected 1 or 2): S's lead 3 ("the race needs HMX; generation does not use it") holds for
  generation, but capping only the HMX matmuls is not enough; the other multi-row ops' threads matter. S's `pin-readcap`
  (M9-S87, every op of a ≥ 5-row batch capped) tests that next.
- **"@" counts:** C_a 16 against D_a 1 looks like more garbage with the cap, but C_b had 0; with bursts this is not a
  difference that two passes can establish.

## Blocked / needs a decision
None. M9-S87 (`pin-readcap`, S's build and registration) is slotted on the SM8750 after M9-S86.

## What I could not verify
- Whether the HMX output copy itself ran at 3 threads (taken from S's code reading of `htp_ops_context_set_n_threads`;
  not instrumented here).
- Board clock wrong; laptop times. One model, 20 prompts.

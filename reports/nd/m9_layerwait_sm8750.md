# M9-S80 (#66): #64's per-layer callback with the copy and hash replaced by a plain wait, SM8750 — report

## Status
DONE (SM8750 half; S runs the SM8650 twin). Registered reading **2, "a plain wait does not remove it"**: W share
0.534 / 0.463 (both < 0.95), **10 / 10 of 20 prompts varying** against the pinned build's 20 / 20 (share 0.004 / 0.027).
The wait **halves** the variation but does not remove it. **Caveat that limits the reading:** the self-calibrated wait
added only ~0.66 s per call against the hash's ~1.42 s in M9-S75, i.e. **about half the hash's length**, so this run
cannot separate "reading the bytes matters" from "the wait was too short". Run 18 Nov 23:36 – 19 Nov 00:41 (laptop
time), palindromic D_a W_a W_b D_b.

## Results (Llama 3.2 3B Q4_0, NPU lane, default 6 threads, 20 agent prompts × 5, first 2 calls set aside)

| arm | build | wait rate (start-up calibration) | share bit-identical | identical-prefix positions | prompts varying | odd calls | failed | median call s | cpu °C before / after |
|---|---|---|---|---|---|---|---|---|---|
| D_a | pinned 99b95488c | – | 0.0040 | 506 | 20 | 60 | 0 | 2.325 | 38.8 / 85.3 |
| W_a | pin-layerwait 3bb3dc71b | 1.170 ns / byte | 0.5335 | 626 | **10** | 19 | 3 | 2.979 | 36.1 / 86.9 |
| W_b | pin-layerwait | 1.175 ns / byte | 0.4630 | 663 | **10** | 19 | 1 | 2.967 | 34.2 / 79.9 |
| D_b | pinned | – | 0.0269 | 557 | 20 | 52 | 4 | 2.292 | 33.4 / 83.4 |

**The wait's length against the hash's (laptop-measured median calls):**

| run | added per call vs its own pinned arms | ratio to pinned |
|---|---|---|
| M9-S75 hash (copy + FNV-1a) | 3.740 − 2.320 = **1.42 s** | 1.61× |
| M9-S80 plain wait | 2.973 − 2.309 = **0.66 s** | 1.29× |

The start-up calibration (host memcpy + FNV-1a over 16 MiB) measured ~1.17 ns per byte; the real per-layer cost in
M9-S75 was about twice that, most likely because \`ggml_backend_tensor_get\` from the backend's buffer is slower than a
host-to-host memcpy (not tested).

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s80.sh sm8750` ran to "M9-S80 done"; `bench.nd_probs analyse`, `bench.nd_stats one` per arm |
| self-tests | `tests/test_nd_probs.py` 8 passed (this session) |
| independent re-derivation | share recomputed from IEEE-754 byte patterns: D_a 0.0040 / 0.0040 (506 positions), W_a 0.5335 / 0.5335 (626), W_b 0.4630 / 0.4630 (663), D_b 0.0269 / 0.0269 (557); relative difference 0 |
| mutation check | `nd_probs.jitter` `x == 0` → `x <= 1e-3` fails `test_jitter_and_far_off_calls` (this session; code unchanged) |

## Validity (registered)
Default threads (6) in every arm; "nd layerwait" with the calibrated rate printed in both W lane logs, absent from D's;
D varies (0.004 / 0.027 < 0.95). Build pushed with 26 files equal by sha256, `--version` 3bb3dc71b. D_a started at
38.8 °C, above the 36.0 °C rule (probe read after the cooling check passed, as in earlier runs). The board's date was
the same in every arm (its midnight fell at ~20:27 laptop time on 18 Nov, before this run).

## Direction checks
| claim | expected | measured | OK/FAIL |
|---|---|---|---|
| a plain wait of the hash's length removes it | (none registered) | does not, at about half the hash's length | reading 2, with the caveat |

## Constants introduced
None by hand: the wait rate is measured at start-up (1.17 ns / byte); recorded here.

## Numbers that changed
With M9-S78 (the hash itself was repeatable in only one of two passes on 100 prompts), the per-layer delay story is
"delays reduce the race (here by half) but do not reliably remove it"; the paper's fix stays the thread count.

## Disagreements recorded, not resolved
- **Timing vs reading the bytes is not separated.** A wait of the hash's real length (~1.4 s per call, ~2.4 ns / byte) was
  not run. Given M9-S78 (hash unreliable in long sessions) and S's full review (delay fixes fragile), a longer wait is
  likely to look better in short arms only; whether to register it is S's call.
- **The calibration's assumption** (host memcpy cost ≈ backend read cost) was wrong by about 2×; recorded, not tuned.

## Blocked / needs a decision
- Whether to run a wait of the measured hash length (≈ 2.4 ns / byte) as a follow-up. S's call.

## What I could not verify
- Why the backend read costs about twice a host memcpy (not measured per layer).
- Board clock wrong; laptop times.

# M9-S82 (#66b): the per-layer wait scaled to the hash's measured cost (`pin-layerwait2`), SM8750 — report

## Status
DONE. Registered reading **3, "partly"**: the scaled wait was repeatable in one pass and not in the other: **W2_a 0 / 20
prompts varying (share 1.000), W2_b 18 / 20 (share 0.115)**; the pinned build varied in both (19 / 20, 20 / 20). This is the
same one-pass-yes, one-pass-no pattern as the hash on 100 prompts (M9-S78: 83 then 0): per-layer delays are fragile, as
S's full review said; S's forecast (≈ 0 / 20) held for one pass only. Run 19 Nov ~01:40–02:40 (laptop time), palindromic
D_a W2_a W2_b D_b, 20 agent prompts × 5.

## Results (Llama 3.2 3B Q4_0, NPU lane, default 6 threads, first 2 calls set aside)

| arm | build | wait rate (start-up calibration × 2.139) | share bit-identical | prompts varying | odd calls | failed ("@" grammar rejections) | median call s | cpu °C before / after |
|---|---|---|---|---|---|---|---|---|
| D_a | pinned 99b95488c | – | 0.0655 | 19 | 56 | 3 | 2.301 | 36.5 / 83.4 |
| W2_a | pin-layerwait2 41ec52f22 | 2.501 ns / byte | **1.0000** | **0** | 0 | 0 | 3.313 | 34.2 / 74.6 |
| W2_b | pin-layerwait2 | 2.502 ns / byte | 0.1151 | **18** | 38 | 0 | 3.162 | 33.4 / 90.7 |
| D_b | pinned | – | 0.0051 | 20 | 61 | 0 | 2.299 | 33.4 / 83.8 |

- **Wait length:** W2 adds (3.313 + 3.162) / 2 − (2.301 + 2.299) / 2 = **0.94 s per call**, against the hash's 1.42 s
  (M9-S75) and M9-S80's plain wait 0.66 s: the 2.139 scale brought the wait to about two thirds of the hash, not all of it.
- **Heat:** W2_a ended at 74.6 °C, W2_b at 90.7 °C. As in M9-S78 (clean pass cooler at the end), but one pair; not a test.

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s82.sh` ran to "M9-S82 done" (02:40:11); `bench.nd_probs analyse`, `bench.nd_stats` per arm |
| self-tests | `tests/test_board_env.py` + `tests/test_nd_probs.py`: 21 passed (this session, 04:10) |
| independent re-derivation | prompts varying recounted from (token id, IEEE-754 bytes of the log-prob) tuples of successful calls, first 2 set aside: 19 / 0 / 18 / 20 = the driver's figures, relative difference 0; failures recounted from `Unexpected empty grammar stack` lines (2 per failure): D_a 6 = 3 failures |
| mutation check | `nd_probs.jitter` `x == 0` → `x <= 1e-3` fails `test_jitter_and_far_off_calls` (this session; code unchanged) |

## Validity (registered)
Both W2 lane logs print "nd layerwait2 … (x2.139) of 2.50 ns per byte"; D logs print none; default threads in every arm;
D varies (0.0655 / 0.0051 < 0.95). All arms after the board's midnight (same date). D_a started at 36.5 °C, just above the
36.0 °C rule (probe read after the check passed, as in earlier runs).

## Direction checks
| claim | expected (S's forecast ≈ 0 / 20) | measured | OK/FAIL |
|---|---|---|---|
| a wait near the hash's length removes it | repeatable | 0 / 20 then 18 / 20 | partly (reading 3) |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| wait scale | 2.139 | derived: (3.740 − 2.320) / (2.973 − 2.309), M9-S75 hash cost over M9-S80 wait cost (registered) | – | W2 wait length only |

## Numbers that changed
None. With M9-S78 and M9-S80: per-layer delays (hash, plain wait, scaled wait) each work in some passes only; none is a fix.
The paper's fix stays the thread count.

## Disagreements recorded, not resolved
- **The scale undershot:** 0.94 s added against the hash's 1.42 s; the registered scale was derived from whole-call medians,
  which include the unscaled sync. Recorded, not re-tuned (a longer wait would likely look better in short arms only).
- **S's forecast (≈ 0 / 20)** held in W2_a, not in W2_b.

## Blocked / needs a decision
None. No v75 version (2.139 is v79-specific).

## What I could not verify
- Whether session position or heat decides which pass is clean (M9-S86 tests heat vs session age on the 100 µs build).
- Board clock wrong; laptop times.

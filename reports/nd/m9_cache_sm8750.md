# M9-S104 (7.4: prompt cache on vs off, SM8750 / v79) — report

## Status
DONE. **Registered outcome: "no reading: cache did not act"** — the validity rule needs each cache-on fix arm's median prompt-eval
token count below 0.9 × the cache-off arms' (722 → < 649.8); both measured **655** (ratio 0.907). The cache reused only the short shared
chat header. Reported anyway: **with the fix, cache on and off are both race-free** (F_n_a, F_c_a, F_c_b, F_n_b: 0 / 20 prompts varying,
0 failed); at the default with the cache, 18 / 20 vary (7 failed). Run 21 Nov 03:44–04:45 (after G's driver restart, TASKS 03:4x).

## Results (Llama 3.2 3B, 20 agent prompts × 5, date pinned)
| arm | build / setting | cache | prompts varying | failed | prompt-eval tokens (median) |
|---|---|---|---|---|---|
| F_n_a | pin-hmxcap, ND_HMX_NHVX=1 | off | 0 | 0 | 722 |
| F_c_a | pin-hmxcap, ND_HMX_NHVX=1 | on | 0 | 0 | 655 |
| D_c | stock, 6 threads | on | 18 | 7 | 679 |
| F_c_b | pin-hmxcap, ND_HMX_NHVX=1 | on | 0 | 0 | 655 |
| F_n_b | pin-hmxcap, ND_HMX_NHVX=1 | off | 0 | 0 | 722 |

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s104.sh` to the end (F_n_b 04:45:08) |
| self-tests | `tests/test_nd_probs.py` + `tests/test_board_env.py` 31 passed (04:4x) |
| independent re-derivation | the 0.907 ratio recomputed from the lane logs' `print_timing` medians (655 / 722); prompts varying from the driver's `record_hash` count |
| mutation check | `ND_CACHE_PROMPT` mutation fails `test_prompt_cache_is_off_by_default_and_on_only_for_1` (20 Nov 20:2x) |

## Direction checks
| claim | expected | measured | OK/FAIL |
|---|---|---|---|
| fix holds with the cache | 1 | 0 / 0 varying, but validity failed | no reading |

## Constants introduced
None.

## Numbers that changed
None registered.

## Disagreements recorded, not resolved
- The prompt set shares only a ~67-token prefix; a cache test needs prompts with a long shared prefix (e.g. a fixed system prompt).
  Not re-run (low importance; Gagan's queue by importance).
- The driver started 16 min late (its wait loop did not end after M9-S103; G restarted it; TASKS 03:4x).

## Blocked / needs a decision
None.

## What I could not verify
- Whether a long shared prefix (the realistic case) changes the result. Board clock wrong; laptop times.

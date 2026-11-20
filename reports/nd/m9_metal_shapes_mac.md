# M9-S107 (Mac Metal across the boards' prompt sets) — report

## Status
DONE. **Registered reading 1, "Metal holds on every set"**: 0 prompts varying in all six (pass, set) cells, 0 null, 0 failed; the two
passes (fresh servers) give the same modal reply on 20 / 20, 27 / 27, 20 / 20 prompts. Run 20 Nov 22:07–22:39 (laptop time).

## Results (Llama 3.2 3B Q4_0 5aa3ece5…, host build of 99b95488c, Metal `-ngl 99`, `-c 4096 -np 1 --cache-ram 0`, date pinned)

| pass | set | calls | prompts varying | null | failed | median call s |
|---|---|---|---|---|---|---|
| a | agent (A) | 100 | 0 / 20 | 0 | 0 | 1.048 |
| a | long (L) | 135 | 0 / 27 | 0 | 0 | 3.021 |
| a | multi-turn (M) | 100 | 0 / 20 | 0 | 0 | 1.064 |
| b | A | 100 | 0 / 20 | 0 | 0 | 1.157 |
| b | L | 135 | 0 / 27 | 0 | 0 | 3.082 |
| b | M | 100 | 0 / 20 | 0 | 0 | 1.067 |

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s107_mac.sh` to "M9-S107 done (Mac)" (22:39:12) |
| self-tests | `tests/test_nd_probs.py` + `tests/test_board_env.py`: 28 passed (20:2x) |
| independent re-derivation | prompts varying recounted from (token id, IEEE-754 bytes) tuples: 0 in all six cells = the driver; cross-pass modal reply equality computed separately (20 / 27 / 20) |
| mutation check | `nd_probs` cache switch mutation fails `test_prompt_cache_is_off_by_default_and_on_only_for_1` (20:2x); client body otherwise unchanged |

## Direction checks
| claim | expected | measured | OK/FAIL |
|---|---|---|---|
| Metal holds on every set | 1 | 1 | OK |

## Constants introduced
None.

## Numbers that changed
None. With ST-1 G6 / G7: **Metal and Mac CPU hold for the 3B and the 8B, on token-id and chat prompts, short, long and multi-turn.**

## Disagreements recorded, not resolved
None.

## Blocked / needs a decision
None.

## What I could not verify
- Mac temperature (no sensor access). One Mac.

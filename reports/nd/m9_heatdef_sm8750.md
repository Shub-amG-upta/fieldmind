# M9-S103 (heat vs session age at the plain default, SM8750 / v79) — report

## Status
DONE. **Registered reading 5, "mixed"**: pooled odd calls **b = 420** (back to back), **p = 147** (cooling pause to ≤ 36 °C before
every pass), **r = 398** (restart every 60 calls). p > b / 4 (105), so not 1; r > b / 4, so not 2; r > b / 2 (210), so not 3; p < b / 2,
so not 4. In words: **cooling cuts the odd calls by about two thirds at the shipped default; restarting the server does nothing**;
the race is still there when cool (P's first 100 calls: 21 / 29 odd). Matches the guess (5 or 3). Run 20 Nov 22:48 – 21 Nov 03:28.

## Results (Llama 3.2 3B Q4_0, stock build 99b95488c, 6 HVX threads, 20 agent prompts × 15 passes = 300 calls per arm, date pinned)

| arm | condition | odd (2 after each start set aside) | calls 1–100 / 101–300 | failed |
|---|---|---|---|---|
| B_a | back to back | 222 / 298 | 60 / 162 | 4 |
| P_a | cooling pause | 67 / 298 | 21 / 46 | 5 |
| R_a | restart / 60 calls | 188 / 290 | 58 / 130 | 27 |
| R_b | restart / 60 calls | 210 / 290 | 63 / 147 | 2 |
| P_b | cooling pause | 80 / 298 | 29 / 51 | 0 |
| B_b | back to back | 198 / 298 | 59 / 139 | 19 |

**Post hoc (not registered), all six arms, calls differing from the prompt's most common reply in that arm, by cpu °C at pass start:**
< 60 °C **153 / 661 (23 %)**; 60–75 64 / 96 (67 %); 75–80 102 / 154 (66 %); 80–85 223 / 290 (77 %); > 85 °C **423 / 514 (82 %)**.
(A different count from `odd_calls`: at the default the reference reply is itself often a minority; the gradient is the point.)

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s103.sh` to "M9-S103 done" (03:28:29) |
| self-tests | `tests/test_nd_probs.py` + `tests/test_board_env.py` 28 passed (20 Nov 20:2x) |
| independent re-derivation | the temperature table counts calls against each prompt's modal reply (`record_hash`), a different rule from the driver's `odd_calls`; both rise with heat and both put P far below B and R |
| mutation check | `nd_probs.jitter` mutation fails `test_jitter_and_far_off_calls` (19 Nov; code unchanged) |

## Validity
`hwinfo: threads 6` and 99b95488c in every lane log (R: 5 segments each); every row date-pinned; b = 420 ≥ 10.

## Direction checks
| claim | expected | measured | OK/FAIL |
|---|---|---|---|
| cooling lowers the race at the default | lower | 147 vs 420 | OK |
| restarts lower it | (session-age hypothesis) | 398 vs 420 | no effect |

## Constants introduced
None (cooling 36.0 °C as M9-S86).

## Numbers that changed
None registered. For the paper: **heat drives the race in the shipped configuration too**: the race is present when cool (23 % of
calls off the modal reply below 60 °C) and grows with temperature to 82 % above 85 °C; cooling pauses cut it by ~65 %; restarts do not
help. With M9-S86 (delay build: cooling removes it entirely) and S's M9-S84 (v75: cooling P 0 / 0, restarts 97 / 108).

## Disagreements recorded, not resolved
- P also idles the NPU between passes (registered limit); heat and rest not separated (the CPU-heater attempts M9-S98 / S98b / S98c failed).
- R_a had 27 failed calls, B_b 19 (garbage replies); not analysed by segment.

## Blocked / needs a decision
None.

## What I could not verify
- Whether the NPU's own temperature (vs the CPU zone used here) is the better predictor. Board clock wrong; laptop times.

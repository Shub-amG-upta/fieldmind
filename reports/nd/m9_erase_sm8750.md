# nd module 9, filler M9-S111 / is the "@" garbage carried in the slot's KV between calls?: report

## Status
DONE, **registered reading: no reading (validity)**. Filler M9-S111 (`reports/nd/m9_cause_prereg.md`, fillers block, fixed
2026-11-21 04:39 before any call).
- **When:** 2026-11-21, ending 14:49.
- **Board:** SM8750, stock 99b95488c, 6 threads, `--slot-save-path` set.
- **Arms:** N_a E_a E_b N_b, 300 calls each (20 × 15). E erases slot 0 after every call.

Data: `results/nd/m9_erase_sm8750/` (`result.json`).

## Results
| arm | calls | null-log-prob garbage (registered measure) | failed calls (all "@" grammar errors) | failure bursts (≥ 2 in a row) | slot erased | median call |
|---|---|---|---|---|---|---|
| N_a | 300 | 0 | 5 | 1 | – | 2.56 s |
| E_a | 300 | 0 | 5 | 1 | 300 / 300 | 2.55 s |
| E_b | 300 | 0 | **62** | 4 | 300 / 300 | 2.49 s |
| N_b | 300 | 0 | 2 | 1 | – | 2.60 s |

Every failed call is the server's "Unexpected empty grammar stack after accepting piece: @" error: 2 log lines per failure
(N_a 10 lines, E_b 124).

## Pre-registered reading
**No reading.** Validity needs n ≥ 10 garbage calls (any null log-probability) in the N arms; n = 0. With the grammar on, the
garbage shows up as a rejected "@" (an HTTP 500), not as a null log-probability. This was my design slip: the measure should
have counted "@" grammar errors.
- The erase validity held: 600 / 600 E rows erased.

## Post hoc, labelled
Counting the "@" grammar errors as the garbage instead:
- **n = 7** (N arms) against **e = 67** (E arms), so e ≥ n / 2: the registered rule's **"not the KV"** pattern.
- **Erasing the slot after every call does not reduce the garbage.** E_b had the largest burst of the run (62 errors).

Read with care: n < 10, and one arm (E_b) dominates. Consistent with M9-S104 and `cache_prompt` off: the KV is recomputed
every call, so it cannot be what carries the garbage between calls.

## Verification
| step | result |
|---|---|
| ran it | 4 arms, 1,200 calls; `slot_erased` true on 600 / 600 E rows |
| self-tests | the erase switch and the `--slot-save-path` whitelist were tested and mutation-checked before the run (fillers block) |
| independent re-derivation | the failures counted from the rows' status, against the grammar-error lines in the lane logs (2 per failure): equal |
| mutation check | not applicable (no new code) |

## Disagreements recorded, not resolved
- **The registered measure missed the garbage's actual form** (grammar errors, not null log-probabilities).

## Blocked / needs a decision
- **Whether to rerun with the measure corrected:** low value (expected and post hoc both "not the KV"). Not queued.

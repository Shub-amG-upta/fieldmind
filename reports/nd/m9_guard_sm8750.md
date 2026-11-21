# M9-S105 (1.4: garbage guard — restart + one retry per garbage call, SM8750 / v79) — report

## Status
DONE. **Registered outcome: "no reading: too little garbage"** — the guard triggers on a null log-prob, and **0 of 400 first tries**
had one (validity needs ≥ 10), so no retry ran. Failed calls (status ≠ ok) were 9 (G_a) and 1 (G_b). Run 21 Nov 10:11–10:38.
Same measure slip as M9-S111 (its report): on this build the "@" garbage now shows as failed calls (grammar / parse errors), not as
null log-probs, so a null-log-prob trigger never fires. Not re-run (low importance; a retry-on-failed-call guard would need a new registration).

## Results (Llama 3.2 3B, stock 99b95488c, 6 threads, 20 agent prompts × 10 passes, date pinned)
| arm | first tries | null log-prob (trigger) | retries | failed | 
|---|---|---|---|---|
| G_a | 200 | 0 | 0 | 9 |
| G_b | 200 | 0 | 0 | 1 |

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s105.sh` to "M9-S105 done" (10:38:45) |
| self-tests | `tests/test_nd_probs.py` + `tests/test_board_env.py` 31 passed (21 Nov 04:4x) |
| independent re-derivation | null-log-prob and failed counts recomputed from the rows: 0 / 9 and 0 / 1 = the driver's |
| mutation check | none new (driver-only logic; no `bench/` change for M9-S105) |

## Disagreements recorded, not resolved
- The registered trigger (null log-prob) does not match how garbage appears on this build (failed calls); recorded, not re-run.

## Blocked / needs a decision
None.

## What I could not verify
- Whether restarting clears garbage (the question 1.4 asked). Board clock wrong; laptop times.

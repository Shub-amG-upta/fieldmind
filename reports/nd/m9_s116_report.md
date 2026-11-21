# M9-S116 — does the answer-change law predict NEW prompts? (pre-registered prediction test, both chips) — report

## Status
DONE. Registered 21 Nov 18:36 (`m9_cause_prereg.md`, parameters frozen: `reports/data/nd_s116_params.json` e9b47962…, sources
`nd_s116_sources.json` b95796cf…: 16 sources of 6 joined boiler-agent prompts, never used in a fit). SM8650 run by S
(18:37–21:18), SM8750 by G (19:05–21:35; runner note 1: G wrote the D prediction by hand after a missing-scipy stop, checked
identical by S). Every prediction was written, with its sha256 and laptop time, before its arm's first test pass
(SM8650 D 18:45:44 / LA 18:56:20; T3 20:10:58 / 20:21:33; SM8750 D 19:13:08 / 19:23:44; T5 20:31:04 / 20:47:02).
Llama 3.2 3B Q4_0, pinned build 99b95488c; synthetic plant data.

## Results (registered readings, `bench/nd_hazard/s116.py score`)
| arm | pairs | predicted | observed (± SE) | P1 rate | P2 shape (lengths within) | P3 skill (Brier law / constant / lookup) |
|---|---|---|---|---|---|---|
| SM8650 D (4 threads, v75_t4) | 1,584 | 0.045 | 0.091 ± 0.020 | **fail** (tol 0.039) | pass (4 / 5) | **pass** (0.0648 / 0.0832 / 0.0876) |
| SM8650 T3 (3 threads, v75_t3) | 1,584 | 0.033 | 0.056 ± 0.016 | **pass** (tol 0.031) | pass (5 / 5) | **pass** (0.0456 / 0.0538 / 0.0632) |
| SM8750 D (6 threads, v79_t6) | 1,504 | 0.206 | 0.326 ± 0.022 | **fail** (tol 0.045) | fail (2 / 5) | **pass** (0.2312 / 0.2477 / 0.2332) |
| SM8750 T5 (5 threads, v79_t5) | 1,584 | 0.013 | 0.066 ± 0.013 | **fail** (tol 0.030) | pass (4 / 5) | **pass** (0.0625 / 0.0635 / 0.0668) |

**Headlines (registered):** SM8650 "partly: the rate is predicted in some arms only"; SM8750 "the law does not predict the new
prompts' change rate". **P4 order passes on both boards** (the arm predicted higher is observed higher).
Per length (pred / obs): SM8650 D 480 0.071 / 0.091, 1,000 0.091 / 0.169, 1,400 0.001 / 0.000, 1,900 0.024 / 0.069, 2,500
0.035 / 0.125; SM8750 D 480 0.167 / 0.319, 1,000 0.204 / 0.238, 1,400 0.188 / 0.400, 1,900 0.212 / 0.375, 2,500 0.261 / 0.309.

**Plain reading.** The law ranks settings and pairs correctly (P3 4 / 4, P4 2 / 2) but under-predicts how often new prompts change
by 1.6× (SM8650 D) to 5× (SM8750 T5); only SM8650 T3 is within tolerance.

## Why (post hoc analysis, `prediction_formulas_v2_2026-11-22.md` §1; each cause tested, not assumed)
- **Not heat:** the fit sweeps heated over the same range (v75 41.8 → 65.5 °C; v79 ~39 → 83 °C) as these sessions (v75 38 →
  64.7–67.8; v79 37 → 82.6–83.4).
- **Garbage, v79 only:** garbage runs 0.204 (6 threads) against the law's 0.096, and 0.023 at 5 threads where the law had none;
  garbage arrives in bursts (P(garbage | previous garbage) 0.89 and 0.83).
- **The clean part is low everywhere** (v75 4 thr 0.092 vs 0.045, 3 thr 0.057 vs 0.033; v79 6 thr 0.083 vs 0.029, 5 thr 0.023
  vs 0.013). Neither the reference-run choice nor the noise transfer explains it (both checked); **the fitting step does**: v1
  fitted the noise, dominated by comfortable-gap positions. Fitted to the flips (v2), the clean part becomes 0.067 / 0.040 /
  0.051 / 0.012, with which pairs change picked out at AUC 0.82–0.90 within a length; the rest is a prompt-family effect at
  0.01–0.1-nat near-ties. v2 is post hoc; **M9-S122** (registered 22 Nov 02:21) tests it forward on a third family.

## Verification
| step | result |
|---|---|
| ran the module | both drivers to "M9-S116 done"; `score.json` per board |
| self-tests | `tests/test_nd_s116.py` 7 pass (mutations SKIP and TOL_RATE caught at registration) |
| independent re-derivation | observed rates recomputed from the raw rows by a separate route (`bench/nd_hazard/v2/decomp.py`, all same-session pairs): 0.092 / 0.057 / 0.342 / 0.066 against the scorer's per-prompt means 0.091 / 0.056 / 0.326 / 0.066 (the scorer averages per prompt and drops prompts without a clean reference: 76 of 80 on SM8750 D) |
| mutation check | none new |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| more threads → more changes | D > T on both chips | 0.091 > 0.056; 0.326 > 0.066 | OK |
| law's order = observed order | P4 | pass on both | OK |

## Constants introduced
None (all frozen at registration).

## Numbers that changed
| claim | before | after |
|---|---|---|
| v1 law's out-of-sample rate error | 0.006–0.039 (leave-one-source-out, same family) | 1.6–5× low on a new family (registered) |
| "no garbage at 5 threads on v79" | v1 §3 | withdrawn: 18 of 800 runs |

## Disagreements recorded, not resolved
- Prompt-family effect at mid near-ties (v2 §2): cause unknown.

## Blocked / needs a decision
None.

## What I could not verify
- Per-call temperatures (start / end of session only).
- G's hand-written SM8750 D prediction was checked identical to the script's output (runner note 1); the other three were written by the driver.

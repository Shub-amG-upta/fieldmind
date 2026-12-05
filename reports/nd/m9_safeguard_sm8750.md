# M9-53 (#57, run as M9-S68): the combined safeguard on held-out boiler diagnoses, SM8750 — report

## Status
DONE. Reading **2, "the kernel fix alone is enough"**, in both passes. The safe thread count (K, 3 HVX threads) gives
0 changed decisions, 0 failed calls and the best accuracy at 1.08–1.12× the default's median time; it gives **exactly
the same 598 decisions as one thread (S1)** at 58 % of S1's time. No reactive policy (X, CF, A) reaches 0 changed
decisions: checks catch failed calls, not changed answers. Run 18 Nov 06:12–12:08 (laptop time), palindromic
O K L S1 S1 L K O. Synthetic plant data; advisory agent; Llama 3.2 3B Q4_0 on the NPU lane, pinned 99b95488c.

## Results (200 held-out boiler prompts × 3 per arm, first 2 calls set aside: 598 answers per policy and pass)

| policy | what it is | pass | accuracy (answered) | changed decisions (of 200) | failed | median s | p95 s |
|---|---|---|---|---|---|---|---|
| O | original, 6 threads | a / b | 0.6394 / 0.6227 | **3 / 5** | 35 / 52 | 2.724 / 2.645 | 3.51 / 3.44 |
| K | kernel fix: 3 threads | a / b | **0.6405 / 0.6405** | **0 / 0** | **0 / 0** | 2.931 / 2.974 | 3.81 / 3.85 |
| L | per-layer sync build, 6 threads | a / b | 0.6408 / 0.6396 | 2 / 1 | 19 / 32 | 3.160 / 3.204 | 4.07 / 4.14 |
| S1 | always 1 thread | a / b | 0.6405 / 0.6405 | 0 / 0 | 0 / 0 | 5.076 / 5.067 | 6.71 / 6.71 |
| X | O, re-asked on K if the call failed or did not parse | a / b | 0.6371 / 0.6355 | 3 / 6 | 0 / 0 | 2.761 / 2.703 | 3.63 / 4.09 |
| CF | O, re-asked on K on any check (incl. citations) | a / b | same as X | 3 / 6 | 0 / 0 | same as X | same as X |
| A | L, re-asked on K on any check; abstain if that fails too | a / b | 0.6388 / 0.6388 | 2 / 1 | 0 / 0 | 3.191 / 3.243 | 4.11 / 4.18 |

- **CF = X exactly:** the citation check (c3) never fired; all reactive help comes from re-asking failed calls.
- **Re-asking cannot fix a changed decision:** a changed answer passes every check, so X and A still change 3–6 and 1–2
  decisions. Only a setting that removes the variation (K, S1) reaches 0.
- **Silent wrong answers** (wrong and passing every check; reported, not used in the reading) are 203–218 per policy:
  ordinary model errors at ~0.64 accuracy, about equal across policies.
- Failed calls at the default are the "@" garbage (as in M9-S69, M9-S65); the per-layer sync roughly halves them in
  pass a (19 vs 35) and less in pass b (32 vs 52).

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s68.sh sm8750` ran to "M9-53 done (sm8750): {'a': 'the kernel fix alone is enough', 'b': 'the kernel fix alone is enough'}"; `python -m bench.nd_safeguard score` → `result.json` (table above) |
| self-tests | `tests/test_nd_safeguard.py` 4 passed |
| independent re-derivation | changed decisions recounted from the raw replies (first ranked line → the prompt's `case_ids`, failed calls excluded), not through `nd_diag.decision`: O 3 / 5, K 0 / 0, L 2 / 1, S1 0 / 0, equal to the scorer; relative difference 0. Also K against S1, call by call: 598 / 598 identical decisions in both passes |
| mutation check | `reading`: K's time condition `≤ A` → `≤ 99 × A`; `test_reading_outcomes` failed; restored, 4 passed |

## Direction checks
| claim | expected | measured | OK/FAIL |
|---|---|---|---|
| default varies | O changed > 0 | 3 / 5 | OK |
| kernel fix removes it | K changed 0, failed 0 | 0 / 0, 0 / 0 | OK |
| safe settings cost time | K, S1 median > O | K 1.08 / 1.12×, S1 1.86 / 1.92× | OK |

## Validity
`hwinfo` threads 6 / 3 / 6 / 1 as set in every arm; L arms log "nd layersync" (1 line each), others 0. Temperatures
before / after (°C): O_a 36.9 / 88.4, K_a 36.1 / 84.9, L_a 34.6 / 98.0, S1_a 35.3 / 69.1, S1_b 34.9 / 71.9, L_b 35.3 / 95.3,
K_b 35.7 / 86.1, O_b 35.3 / 88.4. O_a and K_a started just above the 36.0 °C rule (probe read after the check passed;
as in M9-S69); L arms reach 95–98 °C at the end, the highest of any arm.

## Constants introduced
None (ACC_TOL 0.01 was fixed in the registration).

## Numbers that changed
None downstream. This is the paper's mitigation result: on the SM8750 the thread-count fix alone is enough, and
reactive checks are not a substitute.

## Disagreements recorded, not resolved
- **The per-layer sync (L) is not a fix inside the server** (as M9-S67 / M9-S69 found on the 20 agent prompts): it
  changes 2 / 1 decisions and fails 19 / 32 calls, so A, built on L, inherits its changed decisions.
- **O's accuracy differs by pass (0.6394 / 0.6227)** while K and S1 are identical across passes: the default's
  accuracy depends on which calls fail; not a claim that the default is less accurate, since failed calls are excluded.

## Blocked / needs a decision
- SM8650 twin is S's (K there is the 100 µs wait build, per the amendment).

## What I could not verify
- That the replayed X / CF / A re-asks equal a live re-ask (registered limit: the K call of the same prompt and repeat
  stands in for it).
- Board clock wrong; laptop times. Agent code ran on the laptop; only model calls ran on the board.

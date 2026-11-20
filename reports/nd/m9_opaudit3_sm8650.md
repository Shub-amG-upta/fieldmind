# nd module 9, amendment M9-S6c3 / do the SM8650's single-multiply differences repeat? 500 runs per case: report

## Status
DONE. Amendment M9-S6c3 (`reports/nd/m9_cause_prereg.md`, fixed `aa4f294`, moved ahead of the gate before any run).
- **When:** 2026-11-16, 00:06–00:51 laptop time.
- **Board:** SM8650 `ab8f6592`. G's fixed #6a package (`pin-6afix`), three files checked by sha256 against the laptop
  copy.
- **Validity probe:** the `-p` filter returned exactly the 8 registered cases (exit 0).
- **Arms:** D_a, T1_a, T1_b, D_b, `-r 250` each, so 500 runs per case per thread setting.

Operator test shapes, random inputs. No plant data, no energy. Data: `results/nd/m9_opaudit3_sm8650/` (`rates.json` from
`bench.nd_opaudit rates`).

## Results: odd runs (min(k, runs − k)) of 500
| MUL_MAT 4096 × 14336 | default threads (D_a + D_b) | 1 thread (T1_a + T1_b) | one-sided p | reading |
|---|---|---|---|---|
| q2_K, 5 rows | 3 (1 + 2) | 0 | 0.125 | undetermined |
| q5_K, 8 rows | 3 (3 + 0) | 0 | 0.125 | undetermined |
| q5_K, 5 rows | 2 (0 + 2) | 0 | 0.250 | very rare |
| q4_K, 5 rows | 1 (1 + 0) | 0 | 0.500 | very rare |
| q4_K, 8 rows | 1 (1 + 0) | 0 | 0.500 | very rare |
| **Q4_0, 8 rows** | **1 (0 + 1)** | 0 | 0.500 | very rare |
| q2_K, 8 rows | 0 | 0 | 1.0 | very rare |
| Q4_0, 5 rows | 0 | 0 | 1.0 | very rare |

**Primary reading: no case is "reproducible at default threads".** None reaches 0 at 1 thread with p < 0.01 (7 or more of
500 at D). Every differing run differed by under 100 bytes.

## Post hoc, not in the rule
- **Pooled over the 8 cases:** 11 odd runs of 4,000 at default threads, against **0 of 4,000 at 1 thread**. One-sided
  Fisher p = 0.0005.
- **At the operation level the thread dependence is clear and repeats:** both default arms had differing runs (D_a 4,
  D_b 3 cases), both 1-thread arms had none.
- **Per case it is too rare to reproduce** (about 0.2–0.6% of runs).
- **Q4_0, the format our models use, differed once** (8 rows, D_b), the first Q4_0 single-op difference seen.

## What it means, in plain words
1. **A single matrix multiply on the SM8650 does vary on its own, only with more than one thread, but very rarely:**
   about 1 run in 400 overall. That is far below what the whole model shows (every call varies at default threads).
2. **It is not a test case anyone can rely on:** no case varies often enough to reproduce on demand.
3. **For the paper:** "single operations vary only rarely, and only at default threads; the model-level variation needs
   the model running." That is M9-30's and M9-S6c2's reading, now with a measured rate.

## Verification
| step | result |
|---|---|
| ran it | probe + 4 arms × 8 cases × 250 runs, every arm exit 0 |
| self-tests | `bench.nd_opaudit` tests: 7 passed (rates added for this amendment, 4/4 mutations caught) |
| independent re-derivation | a plain search for `NONDETERMINISTIC` in the raw files: D_a 4, T1_a 0, T1_b 0, D_b 3 cases, consistent with `rates.json`. The pooled p recomputed by hand from the binomial counts |
| mutation check | done for the rate scoring (above) |

## Disagreements recorded, not resolved
- **M9-S6c2 saw about 1 in 10 runs differ for three K-quant cases; here about 1 in 170 to 1 in 500.** Unexplained. A
  10-run window overstates a rare event, and the earlier counts were each a single differing run.

## What I could not verify
- **Whether back-to-back runs, as inside a model, raise the rate.** The harness pauses between runs.

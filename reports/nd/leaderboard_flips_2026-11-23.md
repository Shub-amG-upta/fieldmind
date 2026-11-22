# 11.26 leaderboard flips (post hoc, laptop only) — report

## Status
DONE (2026-11-23, laptop clock in the commit). Post hoc analysis of existing passes, no board calls: GSM8K (100 questions; m8b
NPU / CPU on the SM8650; M9-36 default vs fix on the SM8650; M9-41 default vs fix on the SM8750) and MMLU (300 questions; default vs
fix on both). Llama 3.2 3B Q4_0, temperature 0. Code `bench/nd_flips.py` (scoring reused from `bench.nd_gsm8k` / `bench.nd_mmlu`,
as m10). Synthetic plant data not involved; no energy figures.

## Question
How often does one benchmark pass rank two configurations the wrong way round?

## Results
**Spread between identical passes** (accuracy per pass):

| configuration | passes | range | sd |
|---|---|---|---|
| GSM8K, 8 Elite, default | 10 | **0.13 – 0.63** | 0.18 |
| GSM8K, 8 Elite, fix | 10 | 0.72 every pass | 0 |
| GSM8K, 8 Gen 3, default (M9-36) | 10 | 0.64 – 0.67 | 0.008 |
| GSM8K, 8 Gen 3, fix (M9-36) | 10 | 0.66 every pass | 0 |
| GSM8K, 8 Gen 3, NPU (m8b) | 10 | 0.69 – 0.73 | 0.014 |
| GSM8K, 8 Gen 3, CPU (m8b) | 10 | 0.69 – 0.71 | 0.006 |
| MMLU, 8 Elite, default | 6 | 0.514 – 0.529 | 0.006 |
| MMLU, 8 Gen 3, default / both fixes | 6 | one value each | 0 |

**What-if: two configurations d points apart, each with a measured configuration's pass-to-pass spread** (share of single-pass
comparisons in the wrong order, ties as half; passes per side for a 2-SE separation):

| spread taken from | 1 point | 2 points | 5 points | 10 points |
|---|---|---|---|---|
| GSM8K, 8 Elite, default | 0.47 (2,637 passes) | 0.45 (659) | 0.43 (106) | **0.37 (26)** |
| GSM8K, 8 Gen 3, NPU (m8b) | 0.32 (15) | 0.16 (4) | 0 | 0 |
| GSM8K, 8 Gen 3, default (M9-36) | 0.21 (5) | 0.06 (1.4) | 0 | 0 |
| MMLU, 8 Elite, default | 0.17 (3) | 0 | 0 | 0 |
| any configuration with the fix | 0 | 0 | 0 | 0 |

**Measured comparisons** (all pass pairings): NPU vs CPU on the 8 Gen 3 (means 0.704 vs 0.692): **6 of 100 reversed, 29 tied**
(m10's figure, reproduced). Default vs fix on the 8 Gen 3 GSM8K (0.657 vs 0.660): 10 reversed, 60 tied. On the 8 Elite the fix
(0.72) beats every default pass (≤ 0.63): 0 reversed.

## What it means, in plain words
1. **On the 8 Elite at llama.cpp's default, a single GSM8K pass is close to a coin toss** for comparing two settings or models up to
   10 points apart (37 % wrong at 10 points); ranking them reliably would take about 26 passes per side. The spread includes the
   garbage bursts that this board produces at the default (M9-41: 217–297 of 500 replies with "@").
2. **On the 8 Gen 3 the spread is small but still matters for close calls:** 1- to 2-point differences, the usual size of a
   leaderboard gap, come out in the wrong order 6–32 % of the time.
3. **MMLU barely moves** (one-letter answers, short replies), as m8 found: the effect grows with answer length.
4. **With the fix, passes are identical,** so single passes compare configurations without NPU noise (other noise sources remain).

## Verification
| step | result |
|---|---|
| ran it | `python -m bench.nd_flips`: tables above |
| self-tests | `tests/test_nd_flips.py` 3 passed |
| independent re-derivation | P(wrong) at 10 points from the 8 Elite default spread by Monte Carlo (200,000 random pass pairs, a different method from the exact enumeration): **0.366 vs 0.3667**, relative difference 0.2 %. m10's NPU-vs-CPU counts (6 / 29 of 100) reproduced exactly from the raw rows |
| mutation check | ties counted as fully wrong (0.5 → 1.0): `test_p_wrong_enumerates_ordered_pairs` **fails**; restored, 3 pass |

## Disagreements recorded, not resolved
- The two 8 Gen 3 GSM8K datasets disagree in level (m8b NPU 0.704, M9-36 default 0.657) on the same 100 questions; m8b and M9-36
  differ in session setup and date (template date not pinned in m8b). Not investigated; the what-if uses each set's own spread.

## What I could not verify
- Two different models were never run with repeated passes on one board, so no measured model-vs-model flip exists; the what-if
  assumes both configurations share the measured spread.
- 10 passes per configuration (6 for MMLU) give a coarse spread estimate, especially for the 8 Elite's tails.

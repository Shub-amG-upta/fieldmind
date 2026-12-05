# nd module 10 / how reliable is a single benchmark run on the NPU: report

## Status
DONE, **post hoc**. This is an analysis of the existing m8b GSM8K data (`results/nd/m8b_gsm8k/`); nothing was run. It was
not pre-registered, so its numbers describe these runs and set no rule.
- **Data:** Llama 3.2 3B Q4_0, pinned build, QIDK SM8650, 100 public GSM8K questions × 10 passes per lane, temperature 0.
- **Script:** `results/nd/m10_bench_reliability/analysis.py`, output in `result.json` there.
- No plant data and no energy figures.

A pass is right when the reply's `####` number equals the gold answer (`bench.nd_gsm8k.final_number`, as in m8b).

## Results
| | NPU | CPU |
|---|---|---|
| accuracy per pass (10 passes) | 0.69–0.73, mean 0.704, sd 0.0135 | 0.69–0.71, mean 0.692, sd 0.0063 |
| pairs of passes of the **same** configuration differing by ≥ 2 points | **20 of 45** | 9 of 45 |
| … by ≥ 3 points | **9 of 45** | 0 of 45 |
| largest difference between two passes of the same configuration | **4 points** | 2 points |

**NPU against CPU, one pass each** (all 10 × 10 = 100 pairings). Over 10 passes, the NPU averages 0.704 and the CPU 0.692.
- A single-pass comparison shows the NPU ahead in 65 pairings, a tie in 29, and **the CPU ahead in 6**.
- So about one in three single-run comparisons would miss the 1.2-point difference, and one in sixteen would reverse it.

**How many passes a comparison needs.** Two configurations run k passes each. The standard error of the difference of
their means is s·√(2/k), so telling a difference d apart at 2 standard errors needs k ≥ 8s²/d². With the NPU's
s = 0.0135:

| difference to detect | passes per configuration |
|---|---|
| 1 point | about 15 |
| 2 points | about 4 |
| 3 points | about 2 |

## What it means, in plain words
- **One run says little:** two identical runs of the same model on the same NPU can disagree by up to 4 points of
  accuracy on GSM8K, and by 2 or more in almost half of the pairs.
- **A real 1-point difference needs about 15 runs per side** to be told apart from this noise. Most papers report one
  run.
- **The CPU is quieter but not silent:** its spread comes from one transient burst early in session 1 (m8b).
- **The noise is run-to-run only.** It is the same 100 questions every pass. Sampling a different question set adds
  further variance on top.

## Verification
| step | result |
|---|---|
| ran the module | `analysis.py`, exit 0 |
| self-tests | no new library code (an inline analysis over `bench.nd_gsm8k.final_number`, tested in `tests/test_nd_gsm8k.py`) |
| independent re-derivation | (1) per-pass ranges equal m8b's report (NPU 0.69–0.73, CPU 0.69–0.71). (2) The 2-SE formula checked against resampling: 20,000 draws of k NPU passes against k NPU passes, 95% half-width of the difference of means. k = 1: 0.040 vs formula 0.038; k = 4: 0.0175 vs 0.0191; k = 16: 0.0088 vs 0.0095 (within 5–10%; the resampled values are coarse because accuracies come in steps of 0.01). |
| mutation check | not applicable (no new tool). A formula error was caught before reporting: the first draft used 4s²/d² (one-sample), which halves the counts; corrected to 8s²/d² for a two-sample difference and confirmed by the resampling above. |

## Direction checks
Not applicable.

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| detection criterion | 2 standard errors | DESIGN (conventional, about 95%) | 1.5–3 SE | the "passes needed" counts scale with its square |

## Numbers that changed
None.

## Disagreements recorded, not resolved
- **The NPU's sd rests on 10 passes from 2 sessions on one boot.** The CPU's spread is mostly one burst. The counts above
  are for this setup only.

## Blocked / needs a decision
- The "single run picks the wrong configuration" case here is NPU against CPU. A case between two NPU *configurations*
  (for example two quantisations) would be the stronger example. It needs new runs.

## What I could not verify
- Whether the same spread holds on other benchmarks or models: MMLU letters barely vary (m8), so the size depends on
  answer length.
- Whether it holds on the SM8750.

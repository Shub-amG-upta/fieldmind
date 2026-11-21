# Prediction formulas for NPU answer changes: one physical law, four side laws, two failures (S, post hoc, 21 Nov)

Not registered; exploratory, on data already collected (no board calls). Follows `hazard_models_2026-11-21.md` (five model
families, black-box trees best) and `length_model_2026-11-21.md` (a single per-token rate rejected). This report replaces the
black box with a formula built from measured noise, and states which predictions hold out of sample and which do not.

Scripts in `bench/nd_hazard/`: `noise.py` (shape of the run-to-run noise), `zit.py` (zero-inflated scaled-t noise model and its
flip chance), `zit2.py` (the same noise read without survivorship bias), `predict2.py` (parts 1-5 below), `loso.py`
(out-of-sample test of the main law), `heat_check.py` (second route to the heat law). Env vars: `ND_ROOT` = checkout of
`origin/nd-paper`, `ND_LOCAL` = S's checkout (SM8650 files), `ND_REPO` = a **full** checkout (`predict2.py` imports
`bench.nd_gsm8k`, which needs `fieldmind/`; the sparse board worktree fails with `ModuleNotFoundError`). Self-test:
`tests/test_nd_zit.py`.

**Correction (21 Nov, after first push).** The SM8650 length sweep ran at **3** HVX threads (`NHVX=3`, lane log `threads 3`),
not 4: every "v75, 4 threads" sweep row below is relabelled 3. The v75 default (4 threads) has no cool sweep, so this law has no
parameters for it in the first version. **Added the same day:** M9-S58's default arm (`m9_distinct_sm8650` D_LA/D_LB, 4 threads,
12 lengths, distinct-prefix sources) is a cool sweep at the v75 default; it is now the v75_t4 setting below. Fits that do not use
the thread number (all of §1-§3) are unchanged.

## 1. What the noise looks like (measured, no flips used)
At every generated position where two runs of the same prompt still agree, the run-to-run change in the top-1 / top-2 gap
(nats; run B's values of run A's two candidates, so positions where B already flipped are included) is:
- **zero-inflated**: most positions are bit-identical between runs. The share that is not grows with prompt length, steeply on
  v75 (3 threads: 2% at 100 tokens, 67% at 700, 98% at 2,500) and weakly on v79 (6 threads: 43%, 56%, 64%). At 3 threads on v79
  it is essentially always zero (no race, no flips);
- **heavy-tailed** when nonzero: Student-t with ν = 2.1-2.8 fits better than normal or Laplace in every setting (ν ≈ 2 means
  rare large jumps dominate);
- **scaled by length and gap**: scale grows as n^0.47-0.57 (v75) and n^0.03-0.19 (v79), and mildly with the gap itself (g^0.11-0.16);
- **hot sessions are never zero**: in the hot 300-call ST-1 sessions the zero share is 0-7%, against 3-56% at the same lengths in the cool sweep.

## 2. The main law (answer-change probability)

    P(two runs of a reply differ) = 1 - (1 - γ(n))² · Π_i [1 - q(n, g_i)]

    q(n, g) = π(n) · S_ν( g / s(n, g) )           chance that token i's top-1 / top-2 order reverses
    π(n)    = logistic(a0 + a1 ln n)               chance the run noise at a position is nonzero
    s(n, g) = exp(a + b ln n + c ln(g + 0.05))     noise scale (nats)
    S_ν     = upper tail of Student-t with ν degrees of freedom
    γ(n)    = chance a run is garbage (NaN / "@" run), section 3
    g_i     = top-1 / top-2 gap of token i in one reference run; n = prompt length in tokens

Reading: an answer changes when either run is garbage, or when the run-to-run noise at some token is larger than that token's
margin. Long prompts make the noise both more frequent (π) and larger (s); long answers give it more chances (the product).
The 0.05 offset is a design choice, not fitted.

**Fitted parameters** (survivorship-free noise, clean runs; length sweeps):

| setting | ν | a0, a1 | a, b, c | q at n = 700, gap 0.01 / 0.1 / 1 nat |
|---|---|---|---|---|
| v75, 4 HVX threads (default; M9-S58 sweep, distinct-prefix sources) | 3.08 | −22.76, 4.44 | −4.37, 0.13, 0.11 | 0.34 / 0.012 / 2.4e-5 |
| v75, 3 HVX threads | 2.46 | −15.14, 2.42 | −6.92, 0.47, 0.11 | 0.19 / 0.0059 / 3.8e-5 |
| v75, 2 threads | 2.77 | −13.50, 1.88 | −7.87, 0.57, 0.14 | 0.051 / 0.00064 / 2.4e-6 |
| v79, 5 threads | 2.65 | −1.70, 0.13 | −4.82, 0.19, 0.16 | 0.095 / 0.0036 / 2.1e-5 |
| v79, 6 threads (default) | 2.11 | −1.52, 0.27 | −3.79, 0.03, 0.12 | 0.18 / 0.012 / 1.6e-4 |
| v79, 3 threads | – | noise ≈ always zero | – | ≈ 0 |

**How well it predicts**

| test | pairs | predicted | observed | Brier (law / constant) |
|---|---|---|---|---|
| in-sample, v79 6 threads, measured garbage rate per cell | 2,152 | 0.151 | 0.161 | – |
| **leave one prompt out, garbage law also refitted** — v75 4 threads (default) | 936 | 0.070 | 0.109 | 0.0847 / 0.0971 |
| same — v75 3 threads | 936 | 0.042 | 0.048 | 0.0406 / 0.0458 |
| same — v75 2 threads | 936 | 0.021 | 0.011 | 0.0118 / 0.0106 |
| same — v79 5 threads | 936 | 0.021 | 0.027 | 0.0242 / 0.0260 |
| same — v79 6 threads | 1,656 | 0.167 | 0.132 | 0.1131 / 0.1148 |
| ST-1 v79, noise from half the prompts, predict the other half (hot) | 480 | 0.359 | 0.331 | – |
| ST-1 v75 (4 threads), same | 480 | 0.184 | 0.125 | – |
| ST-1 hot sessions, noise from the *cool* sweep at the same threads (ZIT part only) | – | v79 0.078, v75 0.126 | 0.362, 0.177 | – |

Plain reading: **the law gets each setting's average rate right to within 0.01-0.04 out of sample (the v75 default is the worst:
0.070 vs 0.109, about a third low), including the 12× gap between
v75 at 2 threads and v79 at 6. It does almost nothing for individual pairs** (Brier 0-11% better than predicting the setting's
mean, worse at v75 2 threads). Cell-level errors are 0.02-0.08, and single length cells (39 pairs) are noisy. Noise measured cool
under-predicts hot sessions 4.6× on v79 and 1.4× on v75 (2.2× at 2,500 tokens), so the law needs the heat term (section 4) or noise measured at the operating
temperature.

## 3. Garbage law (v79, 6 threads only)
    logit γ(n) = −5.184 + 0.41 ln n      →   γ = 0.036 at 100 tokens, 0.076 at 700, 0.122 at 2,500
Zero garbage runs at 5 threads (or on v75). Without this term the noise law under-predicts v79's default 3.4× (0.043 vs 0.129);
with it the in-sample fit closes to 0.151 vs 0.161. So v79's default changes answers by two separate mechanisms, near-tie flips
and whole garbage runs, and only the second disappears at 5 threads.

## 4. Heat law (per call, record level, clean runs)
    odds(call differs from the prompt's usual record) = odds(T₀) · 2^((T − T₀) / T₂)

| data | calls | T₂, likelihood fit | T₂, Theil-Sen on per-pass rates | Arrhenius Ea | LR test vs no heat |
|---|---|---|---|---|---|
| v79 stock, M9-S103 | 1,743 | **13.0 °C** | 13.4 °C (95% CI 12.1-14.8; 89 passes, interior only: 13.6) | 0.51 eV | p ≈ 4e-118 |
| v75 at 75 µs, M9-S84 | 1,800 | **2.8 °C** | 7.1 °C all passes; **3.2 °C** on the 47 passes with a nonzero rate | 2.49 eV | p ≈ 3e-126 |

Exponential-in-T and Arrhenius (1/T) fit equally well (log-likelihoods within 0.7); the data cannot tell them apart over 35-89 °C.
**v75 is a threshold, not a smooth exponential**: the odd share is 0.024-0.029 in every pass below ~58 °C (most passes have zero
odd calls), then rises from 0.20 at 60-65 °C to 0.54 at 70-73 °C. "Doubles every 2.8 °C" describes the climb above ~60 °C only.
v79 stock is never clean: 0.23-0.27 odd at 35-38 °C, 0.86 at 88 °C.

## 5. Accuracy spread law (GSM8K, 100 questions, 5 passes)
If questions changed independently, pass-to-pass accuracy would have SD = √(Σ p_i(1 − p_i)) / Q (p_i = question i's measured
correct share). Observed over predicted:

| setting | accuracy per pass | observed SD | independent-flip SD | ratio |
|---|---|---|---|---|
| v79 default, session 1 | 0.57, 0.32, 0.33, 0.14, 0.13 | 0.179 | 0.034 | **5.3** |
| v79 default, session 2 | 0.57, 0.63, 0.19, 0.38, 0.31 | 0.182 | 0.035 | **5.1** |
| v79 with the fix | 0.72 × 5 | 0 | 0 | – |
| v75 default, sessions 1 / 2 | 0.65-0.67 | 0.005 / 0.011 | 0.005 / 0.008 | 1.1 / 1.3 |

On v79's default, failures arrive together: whole passes go bad (consistent with garbage bursts), so a benchmark score from one
pass can be off by ±0.2. On v75 the independent-flip formula holds (ratio ≈ 1).

## 6. What does not work
- **Number of distinct answers in k runs** from the pairwise rate: a two-answer model under-counts (bias −1.7 on v79 ST-1, k = 25;
  −0.8 on GSM8K, k = 5); "modal + every variant unique" over-counts (+3.4, +0.4). The truth is between; no formula found.
- **Flagging unstable prompts from one run**: Spearman 0.25-0.31 on the agent (112 and 20 prompts), −0.17 to 0.64 on ST-1 (12
  prompts). The reply's smallest gap does as well as the full law. One run is not enough.

## 7. Methods tried (for the methods paragraph)
Discrete-time hazard models (survival analysis on the first differing token), logistic and isotonic regression, seeded
gradient-boosted trees, a probit noise-crosses-margin model, the zero-inflated Student-t noise model with survivorship-bias
correction, two-mechanism mixture, exponential vs Arrhenius likelihood comparison with likelihood-ratio tests, Theil-Sen robust
slopes, Poisson-binomial overdispersion for accuracy spread, leave-one-source-out and half-split validation. The trees in
`hazard_models_2026-11-21.md` remain the best black-box predictor (cell MAE 0.009 in-sample CV; agent 0.141 vs 0.149); the law here
is what the paper can state as a formula.

**Literature (from web-search summaries; the papers were not read in full).** MarginGate (arXiv 2605.30218) uses a top-1 / top-2
margin threshold to decide which steps to re-verify, a policy rather than a flip-probability model. A cross-precision study
(arXiv 2609.26621) tracks the top-2 logit gap and the share of steps below a threshold. Neither gives a closed-form flip
probability from the margin and the noise size; we found none. Our law is that formula, with the noise measured rather than assumed.

## Verification
| step | result |
|---|---|
| ran the modules | `predict2.py` from the board worktree with `ND_REPO` = full checkout: reproduces the scratch run exactly (0.151 / 0.161, T₂ 13.0 °C, ratio 5.3); `loso.py` and `heat_check.py` output as tabulated |
| self-tests | `tests/test_nd_zit.py` 3 passed: fit recovers known simulated parameters (a1, b, c, ν); q_flip matches simulated crossings; direction (rises with n, falls with g) |
| independent re-derivation | T₂ for v79: 13.0 °C (per-call likelihood) vs 13.4 °C (Theil-Sen on per-pass empirical logits), 3%. v75: 2.8 vs 7.1 °C (2.5×) until the zero-rate passes are excluded, then 3.2 °C (13%); cause verified by the binned table in §4, not assumed |
| mutation check | made q_flip two-sided (2·π·S_ν): `test_q_flip_matches_simulated_crossings` failed; restored (byte-compare), 3 passed; run with `-B` and caches removed |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| flip chance vs prompt length | rises | π and s rise with n in every setting (a1, b > 0) | OK |
| flip chance vs margin | falls | q falls 3-4 orders of magnitude from 0.01 to 1 nat | OK |
| flip chance vs HVX threads | rises | v75: 2 → 3 threads, q at 700 tokens ×3.8 (gap 0.01); v79: 3 → 5 → 6 threads, 0 → 0.095 → 0.18 | OK |
| answer changes vs heat | rise | T₂ > 0 on both chips | OK |
| garbage vs length | rises | b = +0.41 | OK |

## Pre-registered follow-up
M9-S116 (`m9_cause_prereg.md`, commit 3f74ff32): parameters frozen (`reports/data/nd_s116_params.json`), predictions for new
boiler-agent prompts written from a reference session before the test passes, SM8650 arms D (4 threads) and T3. Running 21 Nov.

## Disagreements recorded, not resolved
- v75 heat: an exponential fitted across a threshold. 2.8 °C (likelihood) vs 7.1 °C (all passes, Theil-Sen); the gap is explained (zero-rate passes), but no threshold model was fitted, so the onset temperature (~58-60 °C) is read from the binned table only.
- ST-1 v75 half→half over-predicts (0.184 vs 0.125); v75 2 threads over-predicts out of sample (0.021 vs 0.011). Unexplained.
- Cool-sweep noise under-predicts hot ST-1 sessions 4.6× on v79 (0.078 vs 0.362) and 1.4× on v75 with matched threads (4-thread sweep noise: 0.126 vs 0.177; at 1,400 tokens 0.149 vs 0.127, at 2,500 0.103 vs 0.227). Consistent with the heat law, but the two were not fitted jointly, so the heat explanation is not tested here.

## What I could not verify
- Temperature is not a feature in the main law: the sweeps have no per-call temperature, so heat and length are not separated.
- One model (Llama 3.2 3B Q4_0), one build per chip; GSM8K and MMLU have no token records, so §2 cannot be applied to them.
- `zit2.py` runs its analysis when imported (top-level code); scripts that import it are slow but correct.
- The two literature entries come from search summaries, not from reading the papers.

## For the paper (one paragraph)
Answer changes follow a two-mechanism law: a reply changes if either run is a garbage run (v79 default only; γ rises with
prompt length, 4-12%), or if run-to-run noise at some token exceeds that token's margin. The noise is mostly exactly zero,
heavy-tailed (Student-t, ν ≈ 2-3) when not, and grows with prompt length and HVX threads. The law predicts each setting's change
rate out of sample to within 0.01-0.04 across a 12× range, but cannot tell which prompts will change from one run. Heat raises
the odds of a changed record ×2 per 13 °C on v79; on v75 changes start near 60 °C and then double every ~3 °C.

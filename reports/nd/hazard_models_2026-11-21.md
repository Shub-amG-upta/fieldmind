# What predicts an NPU answer change? Five models, cross-validated and tested on unseen data (S, post hoc, 21 Nov)

Not registered; exploratory. Scripts `bench/nd_hazard/{common,fit,validate}.py` (set `ND_ROOT` to a checkout of `origin/nd-paper`,
`ND_LOCAL` to S's checkout for the SM8650 ST-1 file). Trees are seeded (`random_state=0`, no early stopping): two runs give
identical output. Follows `length_model_2026-11-21.md`, which rejected a single per-token flip rate.

**Correction (21 Nov, after first push).** The SM8650 length sweep (`length_sm8650`) ran at **3** HVX threads (`GGML_HEXAGON_NHVX=3`,
lane log `hwinfo: threads 3`), not 4 as first labelled. Relabelled in `bench/nd_hazard/common.py` and refitted; numbers below are the
refitted ones. Changed: M4 cell MAE 0.009 → 0.010; M3 thread coefficient +0.45 → +0.99; unseen v79 ST-1 0.350 → 0.324 (1,400) and
0.285 → 0.235 (2,500); v75 ST-1 0.208 → 0.172 and 0.196 → 0.189; agent 0.141 → 0.138. The earlier "v75 ST-1 predicted exactly" is
withdrawn: the v75 default (4 threads) is outside the v75 training data (2 and 3 threads).

## Data and unit
Training: the length sweeps (12 prompt lengths, 50–2,500 tokens; 6 sources; 5 calls per source and length per pass; 16 tokens with
top-20 log-probabilities): v75 at 3 and 2 HVX threads, v79 at 6, 5 and 3. Unit: a pair of calls to the same prompt in the same pass
(first 2 calls set aside); event: the first generated position where the token ids differ; features per position: prompt length n,
the reference run's top-1 / top-2 gap g (nats), position, thread count, chip.

## Raw hazard (per generated token, per pair) by prompt length
v79 at 3 threads: 0 at every length. v75 at 2 threads: ≤ 0.0025. v75 at 3: 0 up to 230 tokens, 0.011–0.015 at 1,400–2,500. v79 at 5:
0 up to 1,000, 0.014 at 2,500. **v79 at 6 (default): nonzero from 75 tokens**, 0.028–0.031 at 1,400–2,500. Sparse (60 pairs per cell).

## Cross-validation (leave one text source out)
| model | token log-loss | pair Brier | cell MAE (set × length) | cell Spearman |
|---|---|---|---|---|
| M0 one rate per setting | – | – | 0.041 | 0.53 |
| M1 logistic in log n, per setting | 0.0217 | 0.061 | 0.022 | 0.81 |
| M1b isotonic (monotone) in n, per setting | 0.0221 | 0.062 | 0.016 | **0.90** |
| M2 mechanistic: flip if run noise σ(n) exceeds the gap; log σ = a + b log n | 0.0533 | 0.075 | 0.042 | 0.81 |
| M3 logistic regression on features | 0.0188 | 0.057 | 0.031 | 0.79 |
| **M4 gradient-boosted trees on features** | **0.0147** | **0.049** | **0.010** | 0.85 |

**Interpretable fits.** M2: per-run noise on the gap grows with prompt length as n^0.59 (v75, 3 threads), n^0.87–0.92 (v79, 6 / 5
threads): on v79's default 0.011 nats at 100 tokens, 0.080 at 1,000, 0.18 at 2,500. M3 (logit scale): +0.48 per unit log n, −0.79 per
unit log gap, +0.99 per HVX thread (v75 base), i.e. flip risk ≈ ∝ n^0.48 · gap^−0.79, rising with threads.

## Unseen data (models trained on the whole sweep; no refit)
| test | observed pair divergence | M4 | M1b (length only) |
|---|---|---|---|
| v79 ST-1, 1,400-token prompts, hot 300-call session | 0.331 | **0.324** | 0.304 |
| v79 ST-1, 2,500 tokens | 0.548 | 0.235 | 0.310 |
| v75 ST-1, 1,400 tokens (4 threads; trained on v75 at 2 and 3) | 0.208 | 0.172 | 0.114 |
| v75 ST-1, 2,500 tokens | 0.283 | 0.189 | 0.183 |
| **v79 agent M9-S76 (new content, JSON grammar, ~700-token prompts)** | **0.149** | **0.138** | 0.350 |
| v79 GSM8K (text only, integrated over ~146 answer tokens) | 0.626 | – | 0.730 |
| v75 GSM8K | 0.087 | – | 0.018 |
| v79 MMLU (one letter) | 0.005 | – | 0.018 |
(The rejected single-rate formula predicted 0.66 for the agent and 0.97 / 0.89 for GSM8K.)

**Reading.** Prompt length, the token's top-1 / top-2 gap and the thread count together predict how often answers diverge, well within
the conditions they were learned on and on a new task (the agent, 0.138 vs 0.149). They **under-predict hot, long sessions** (v75 at 1,400 and 2,500 tokens, v79 at 2,500;
observed 1.2–2.3× the prediction): the sweep ran shorter and cooler, so this shortfall is consistent with heat adding to the
hazard (a missing feature; not separated here). The length-only curve misses v75 GSM8K by ~5×: content matters.

## Can one run flag the unstable prompts?
Per prompt, the risk predicted from a single run's gaps vs that prompt's observed divergence rate (Spearman): agent M9-S76 0.24 (112
prompts), M9-S103 hot agent 0.30 (20), ST-1 v75 0.65 / v79 −0.19 (12 each). The simplest score, the reply's smallest gap, does as well
(0.32, 0.34, 0.27, −0.16). **Weak: one run is not enough to tell which prompts will change.**

## Limits
Post hoc; sparse events in the sweep; one model (Llama 3.2 3B Q4_0); temperature not in the features (the sweep has no per-call
temperature); GSM8K and MMLU lack token records, so only length enters for them; the agent's prompt length is taken as 700 (range
630–815, from ST-1a's prompt ids).

## For the paper
A short "what drives a change" paragraph: per-token flip risk rises with prompt length (wobble ∝ n^0.6–0.9) and with the number of HVX
threads, and falls with the token's margin; long answers compound it. A model of those three predicts a new task to about 0.01 (0.138 vs 0.149), but
cannot pick unstable prompts from one run, and misses the extra change in hot, long sessions (heat).

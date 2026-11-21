# Prediction formulas v2: why M9-S116 under-predicted, a flip-fitted law, and three side laws (S, post hoc, 22 Nov)

## Status
PARTIAL. Post hoc analysis of data already collected (no board calls); follows `prediction_formulas_2026-11-21.md` (v1) and the
pre-registered M9-S116 test, which v1 passed on ranking (P3 skill 4 / 4, P4 order both boards) and failed on the rate (P1 1 / 4:
1.6–5× too low). Nothing here was registered before it was computed. Every number is from a script in `bench/nd_hazard/`
(`flipfit.py`, and `v2/*.py`, listed in `v2/README.txt`), run on `origin/nd-paper` data. Synthetic plant data; public prompts.

## 1. Why v1 under-predicted M9-S116 (tested, one cause at a time)

| explanation | test | result |
|---|---|---|
| heat (M9-S116 hotter than the fit sweeps) | session start / end temperatures in the run logs | **ruled out**: the fit sweeps heated the same (v75 3 threads 41.8 → 65.5 °C; v79 5 / 6 threads 38.8 → 82.6 / 39.6 → 83.4) as M9-S116 (v75 38 → 64.7–67.8; v79 37 → 82.6–83.4) |
| garbage only | split observed pairs into pairs with a garbage run vs clean pairs (`v2/decomp.py`) | **part of it, v79 only**: garbage runs v79 6 threads 0.204 vs v1's γ 0.096 (2.1×); **v79 5 threads 0.023 vs 0** (v1 had no garbage at 5 threads); pairs with a garbage run differ 85 % (455 / 537) and 99 % (70 / 71). But the **clean part is also low everywhere**: v75 4 thr 0.092 vs 0.045, v75 3 thr 0.057 vs 0.033, v79 6 thr 0.083 vs 0.029, v79 5 thr 0.023 vs 0.013 |
| the noise does not transfer to new prompts | refit v1's noise on M9-S116's own clean rows (`v2/ownnoise.py`) | **not the main cause**: in-sample own-noise predictions 0.046 / 0.033 / 0.049 / 0.015 against observed 0.092 / 0.057 / 0.083 / 0.023, i.e. still ~half |
| one reference run's gaps | predict each pair from its own gaps (`v2/pairgap.py`) | **ruled out**: 0.044–0.046 / 0.031–0.033 / 0.030–0.052 / 0.012–0.013, the same shortfall |
| **the fitting method** | fit the same physical form to the flips, not to the noise (`flipfit.py`) | **main cause**: see §2. v1's noise fit is dominated by positions with comfortable gaps; flips happen at near-ties, where it fits worst |

## 2. The flip-fitted law (replaces v1's fitting step, same formula)

    P(two runs of a reply differ) = 1 - (1 - γ(n))² · Π_i [1 - q(n, g_i)],   q(n, g) = π(n) · S_ν( g / s(n, g) )
    π(n) = logistic(a0 + a1 ln n),   s(n, g) = exp(a + b ln n + c ln(g + 0.05))

The six constants are now fitted by maximum likelihood on the flip events (every position up to and including a pair's first
differing token, clean runs, the session's first 2 calls aside), i.e. on what the law predicts.

| setting (fit data = v1's sweeps) | leave one source out (pred / obs) | M9-S116 new prompts, clean pairs: v1 → **v2** / obs | v2 / obs |
|---|---|---|---|
| v75 4 HVX threads (default) | **0.090 / 0.094** (v1: 0.070 / 0.109) | 0.045 → **0.067** / 0.091 | 0.74 |
| v75 3 threads | **0.038 / 0.041** (v1: 0.042 / 0.048) | 0.033 → **0.040** / 0.056 | 0.72 |
| v79 6 threads (default) | **0.062 / 0.062** | 0.029 → **0.051** / 0.080 | 0.64 |
| v79 5 threads | **0.025 / 0.026** (v1: 0.021 / 0.027) | 0.013 → 0.012 / 0.022 | 0.54 |

**Reading.** Within a prompt family the v2 law is essentially exact (leave-one-source-out within 0.004 in all four settings).
On a new family (boiler-agent prompts) it still under-predicts, by 26–46 %, against 50–64 % for v1.
**Where it misses (out of sample, per token, M9-S116, by the reference gap):** right below 0.01 nats (e.g. v75 4 thr obs 0.449 /
pred 0.395) and above 0.1 nats (0.012 / 0.010), but **1.4–3.2× low between 0.01 and 0.1 nats** (0.01–0.03: obs 0.30–0.41 vs
pred 0.13–0.21; 0.03–0.1: 0.06–0.10 vs 0.03–0.06). A logistic form in ln g and (ln g)² (tried as a second route) gives the same
leave-one-out accuracy and the same mid-band shortfall, so the shortfall is a property of the new prompts, not of the curve
shape: **the boiler-agent prompts flip 1.4–3× more often at mid near-ties than the TEP prompts at the same length, threads and
temperature.** Why is not known. A fit on M9-S116 itself (in-sample) reaches 0.082 / 0.047 / 0.072 / 0.020 vs 0.091 / 0.057 /
0.083 / 0.023, so about 20 % of the gap is the prompt family and ~10–18 % is the method's own in-sample shortfall.
**Tried, does not work:** recalibrating one constant (π's intercept) on M9-S116's 2-run reference session: 66–78 pairs with 0–9
flips are too few; the shift runs to its bound and the prediction gets worse (0.058 / 0.039 / 0.051 / 0.000).

## 3. Garbage arrives in bursts (v79)

| data | runs | garbage share | P(garbage \| previous garbage) | P(garbage \| previous clean) | ratio |
|---|---|---|---|---|---|
| M9-S116 v79 6 threads | 800 | 0.203 | **0.894** | 0.030 | 30× |
| M9-S116 v79 5 threads | 800 | 0.022 | **0.833** | 0.0038 | 217× |
| M9-46 sweep v79 6 threads | 1,080 | 0.067 | **0.736** | 0.019 | 39× |
| ST-1 v79 default | 300 | 0.150 | 0.091 | 0.161 | 1× (no persistence: **unexplained**) |

In consecutive calls a garbage run is followed by another 74–89 % of the time; mean burst length 1 / (1 − P) ≈ 3.8–9 calls. So a
session's garbage share is set by how many bursts start, which is why it differs 3× between the sweep (0.067) and M9-S116
(0.203) at the same threads and heat. **Formula for the paper:** a two-state chain with onset hazard h = P(g | clean) and
persistence ρ = P(g | g); stationary share h / (1 − ρ + h) (M9-S116 6 thr: 0.030 / 0.136 = 0.22 vs observed 0.203).
**Does it explain GSM8K's pass-to-pass accuracy spread (v1 §5, 5× the independent-flip value)?** No: fitted on one M9-41 session,
the burst model predicts the other session's accuracy SD at 0.044–0.048 (independent garbage 0.033–0.035) against **0.16**
observed. The passes show a slower regime: the cool first pass has 0.23–0.24 garbage, the hot passes (95–97 °C, temperature
logged once per pass) 0.10–0.81, e.g. session 2 passes 1–4: 0.10, 0.73, 0.52, 0.59 at the same temperature. Neither heat nor
call-to-call bursts explains that; it is recorded as **unexplained**. (The fix removes garbage altogether, so this matters for
the default only.)

## 4. LiteRT's changes do not follow heat (M9-S117 VERY HARD, both chips; `v2/litert_time.py`)
Odd calls by third of each 598-call process: SM8650 9 / 6 / 7 and 8 / 8 / 4 at a flat 79.5–79.7 °C; SM8750 10 / 5 / 5 and
8 / 5 / 3 at a flat 96.6–97.1 °C. No rise within the session, and the hotter chip (+17 °C) has the same rate (3.0 % vs 3.5 %).
llama.cpp's NPU path doubles its odds every 13 °C on v79 (v1 §4) and Genie's odd calls sit above 85 °C (88 / 89), so LiteRT's
variation is the first one here that heat does not explain. Post hoc and across chips (chip and heat confounded); **M9-S119**
(registered 01:14) tests one process / heat held ≤ 50 °C / two processes directly.

## 5. What goes in the paper (proposal)
1. **The answer-change law** (§2), fitted to flips: exact within a prompt family (leave-one-source-out within 0.004 across a 4×
   range of rates), 26–46 % low on a new prompt family; the shortfall sits at 0.01–0.1-nat near-ties and is a property of the
   prompts. Plus v1's ranking result: the law orders settings correctly out of sample (M9-S116 P3, P4).
2. **Two mechanisms** (§1 split): near-tie flips everywhere, plus garbage runs on v79 that make 85–99 % of affected pairs differ.
3. **The burst law** (§3): garbage onset h, persistence ρ = 0.74–0.89; stationary share h / (1 − ρ + h).
4. **Heat**: llama.cpp ×2 per 13 °C (v79), threshold near 60 °C (v75) (v1); Genie above 85 °C; LiteRT not heat-driven (§4).
5. **Limits stated:** a new prompt family needs its own calibration; the slow pass-level garbage regime is unexplained.

## Verification
| step | result |
|---|---|
| ran the module | `ND_ROOT=<full checkout> python bench/nd_hazard/flipfit.py`: the four rows in §2 (28.9 s); the `v2/` scripts as tabulated |
| self-tests | `tests/test_nd_flipfit.py` 3 passed (source parsing; pair rate exact on a hand example; the fit recovers a simulated pair rate within 0.02 of the observed and of the true value, and the length direction) |
| independent re-derivation | the per-token calibration table (§2, observed flip share per gap bin) against the pair-rate route: both show the shortfall on M9-S116 and its location; a second functional form (logistic in ln g) reproduces the leave-one-out numbers (0.0902 / 0.0942 vs 0.090 / 0.094 at v75 4 thr) |
| mutation check | q's upper tail → lower tail: caught (`test_fit_recovers…`); pair rate summing q instead of multiplying (1 − q): caught (`test_pair_rate_exact…`); the gap offset 0.05 → 0.5: caught (`test_fit_recovers…`); restored by byte-compare, caches removed |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| flip chance vs gap | falls | per-token observed share falls from 0.40–0.45 (< 0.01 nats) to ≤ 0.001 (> 1 nat) in every setting | OK |
| change rate vs prompt length | rises | simulated recovery test; fitted π, s rise with n (a1 > 0 in all four fits) | OK |
| change rate vs threads | rises | v75 3 → 4: 0.041 → 0.094; v79 5 → 6: 0.026 → 0.062 (leave-one-out obs) | OK |
| garbage persistence | positive | ρ ≫ h in 3 of 4 data sets; ST-1 1× | OK, one exception unexplained |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| G0 | 0.05 nats | DESIGN (kept from v1) | – | noise scale's gap dependence |
| optimizer bounds | a0 ±40, a1 ±10, a −15…5, b, c ±3, ln(ν−1) −3…5 | DESIGN | – | **two fits end at a bound** (v75 4 thr a0 = −40 and ln(ν−1) = 5; v79 5 thr a = −15 and ln(ν−1) = 5): those parameters are weakly identified; the pair-rate predictions, not the parameters, are what is reported |

## Numbers that changed
| quantity | v1 | v2 | ratio |
|---|---|---|---|
| leave-one-source-out, v75 4 thr | 0.070 vs 0.109 | 0.090 vs 0.094 | error 0.039 → 0.004 |
| M9-S116 clean rate, v75 4 / 3, v79 6 / 5 thr | 0.045 / 0.033 / 0.029 / 0.013 | 0.067 / 0.040 / 0.051 / 0.012 | 1.5× / 1.2× / 1.8× / 0.9× |
| "zero garbage at 5 threads" (v1 §3) | 0 | 0.023 of runs in M9-S116 | v1 statement withdrawn |

## Disagreements recorded, not resolved
- New-prompt-family shortfall (26–46 %) at 0.01–0.1-nat near-ties: cause unknown.
- ST-1 v79 garbage shows no persistence (1×) where three other data sets show 30–217×. Not explained.
- GSM8K's slow pass-level garbage swings at constant temperature: not explained by heat or bursts.
- v79 5 threads: v2 no better than v1 out of sample (0.012 vs 0.013 against 0.022).

## Blocked / needs a decision
- Whether to register a new prospective test of v2 (frozen v2 parameters on a third prompt family) for an idle board. Not done:
  both boards are booked tonight; proposed, not queued.

## What I could not verify
- Per-call temperatures: the sweeps and M9-S116 log temperature at session start and end only, and M9-41 once per pass.
- The litert heat reading compares two chips; it cannot separate chip from temperature (M9-S119 is the test).
- One model (Llama 3.2 3B Q4_0) for §1–§3.

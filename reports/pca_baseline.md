# PCA baseline (T² and SPE) for fault detection on TEP and Cranfield — report

## Status
DONE (laptop) — PCA T²/SPE detection fitted on normal data only and scored by the evaluator's own functions on
exactly the ticks FieldMind was scored on, TEP board subset (22 episodes) and Cranfield dev (6) and report (10).
Branch `pca-baseline` from `breadth-tep` (`1f7b422`); pre-registration `9cc0d41`. No board, no agent code.
FieldMind's numbers are from the board runs `tep_v3_board`, `cranfield_dev_v3`, `cranfield_report_v3` (detection
comes from the code layers, identical in every arm). Cranfield is real rig data; TEP is a simulated benchmark.

## Results (primary settings)
| plant, set | method | detection | false alarms before fault | after fault | fault-free false alarms / h | median delay |
|---|---|---|---|---|---|---|
| TEP board subset (20 faults, 2 fault-free) | FieldMind L1 | **0.810** | 0.239 | – | 5.80 | 1,800 s |
| | PCA T²/SPE | 0.646 | **0.019** | – | **0.35** | **1,260 s** |
| Cranfield dev (6) | FieldMind L1 | **0.760** | **0.376** | 0.842 | – | 60 s |
| | PCA T²/SPE | 0.723 | 0.520 | 0.751 | – | **22 s** |
| Cranfield report (10) | FieldMind L1 | **0.884** | 0.645 | 0.853 | – | 20 s |
| | PCA T²/SPE | 0.845 | **0.305** | 0.645 | – | 20 s |

Models: TEP k = 31 of 52 components (0.901 of normal variance), n = 250,000, limits T² 52.20 and SPE 11.98, alarm
rate on its own training data 0.0189. Cranfield k = 7 of 24 (0.916), n = 33,397, limits T² 18.48 and SPE 7.08,
training alarm rate 0.0492. No tag was constant on normal data, so none was dropped.

Sensitivity rows (reported, not selected; `results/pca_baseline/*.json`, copies in `reports/data/`):
| set | PCA, any sample of the tick | PCA, 95% variance | PCA, empirical 99% limits |
|---|---|---|---|
| TEP | 0.646 / 0.019 (same: one sample per tick) | 0.666 / 0.038 | 0.647 / 0.019 |
| Cranfield dev | 0.829 / 0.750 | 0.796 / 0.566 | 0.649 / 0.354 |
| Cranfield report | 0.972 / 0.707 | 0.932 / 0.638 | 0.758 / 0.151 |
(detection / false alarms before the fault)

### TEP per fault (detection rate on the ticks after onset)
| fault | FieldMind | PCA | | fault | FieldMind | PCA |
|---|---|---|---|---|---|---|
| 1 | 0.975 | 0.988 | | 11 | 0.919 | 0.713 |
| 2 | 0.944 | 0.950 | | 12 | 0.969 | 0.931 |
| **3** | 0.400 | **0.037** | | 13 | 0.688 | 0.700 |
| 4 | 0.994 | 0.994 | | 14 | 0.994 | 0.994 |
| 5 | 0.994 | 0.994 | | **15** | 0.419 | **0.037** |
| 6 | 0.994 | 0.994 | | **16** | **0.881** | 0.406 |
| 7 | 0.994 | 0.994 | | 17 | 0.581 | 0.531 |
| 8 | 0.894 | 0.912 | | 18 | 0.662 | 0.669 |
| **9** | 0.381 | **0.037** | | **19** | **0.988** | 0.244 |
| **10** | **0.825** | 0.356 | | **20** | **0.713** | 0.438 |
Fault-free episodes, false alarms per hour: FieldMind 6.27 and 5.33; PCA 0.56 and 0.13.

### What it means
- **The two detectors make a different trade.** On TEP FieldMind's checks detect more fault ticks (0.810 against
  0.646) but raise about 12× more false alarms before a fault (0.239 against 0.019) and 17× more per fault-free
  hour (5.80 against 0.35). PCA also detects sooner (median 1,260 s against 1,800 s).
- **Where FieldMind detects more on TEP, the faults are 10, 16, 19 and 20**, TEP's random-variation faults. On fault
  19, 156 of FieldMind's 158 alarming ticks carry a variability fact ("fluctuating: spread of changes over 60 min
  above healthy") and 48 alarm on it alone; limit and rate facts fire on the others. PCA scores single samples and
  has no window, so it sees a spread change only when single samples leave the limits. Measured on fault 19; the
  others not checked tick by tick.
- **Faults 3, 9 and 15** are undetected by PCA (0.037, the level of its false alarms), as stated beforehand.
  FieldMind's 0.38–0.42 on them sits just above its own 0.24 false-alarm level: mostly not detection either.
- **Cranfield is mixed.** Detection is similar (FieldMind a little higher on both sets). False alarms before the
  fault: FieldMind lower on dev (0.376 against 0.520), PCA lower on report (0.305 against 0.645). Both raise many,
  for the reason stated beforehand: three normal recordings cannot cover other days' normal operation.

## Verification
| step | result |
|---|---|
| ran the module | both plants, all 38 episodes, primary + 3 sensitivity rows; 20 s on the laptop |
| self-tests | `tests/test_pca_baseline.py` 6 passed |
| independent re-derivation | TEP T² limit by the large-n chi-square route: 52.191 against the F route 52.200 (0.02%); empirical 99th percentile of the training T² 52.103. TEP SPE: Jackson–Mudholkar 11.984 against the training data's empirical 99th percentile 11.848 (1.1%). Cranfield in Disagreements |
| mutation check | 5 / 5 caught: T² limit at 95% and SPE limit at the wrong normal quantile and SPE without removing the model part (all by `test_limits_give_about_one_percent_false_alarms…`); component count off by one (`test_component_rule…`); tick reads its first sample (`test_tick_rule…`) |
| scoring path | PCA's ticks go through `bench.evaluator.t7_detection` / `t5_false_positives`, unchanged, on FieldMind's own tick list per episode (`test_scoring_goes_through_the_evaluators_detection_function`) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| a shift along a principal direction raises T², not SPE | T² up by c²/λ₁, SPE unchanged | as expected (synthetic test, within 10% / 1e-6) | OK |
| breaking the normal correlation raises SPE | alarms on most samples | > 0.9 of samples alarm (synthetic test) | OK |
| TEP faults 3, 9, 15 undetectable by PCA | near the false-alarm rate | 0.037 each | OK |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| `ALPHA` | 0.99 | DESIGN, pre-registered (the literature's usual level) | 0.95–0.999 | both limits, every rate |
| `VAR_PRIMARY` | 0.90 | DESIGN, pre-registered | 0.80–0.95 | k, T² and SPE |
| `VAR_SENSITIVITY` | 0.95 | DESIGN, pre-registered sensitivity row | – | reported only |

## Numbers that changed
None: nothing in FieldMind changed.

## Decisions taken (conservative, recorded)
1. PCA is scored on FieldMind's published tick list per episode (read from its run file), so both are scored on
   identical ticks, including the harness's 5-minute fill at the start.
2. Work in a git worktree (`.worktrees/pca-baseline`) so the main checkout's branch is not touched; episode folders
   and the TEP data are symlinked into it (not committed).
3. A no-residual model (k = p) gets an infinite SPE limit (SPE is 0 there); it does not occur on either plant.

## Disagreements recorded, not resolved
1. **Cranfield's normal data is not Gaussian enough for the theoretical limits.** Training alarm rate 0.0492
   against about 0.02 expected for two 1% limits; empirical 99% limits T² 22.52 and SPE 9.37 against 18.48 and 7.08.
   The empirical-limit row is reported; the primary stays as pre-registered.
2. **TEP's "before the fault" false alarms come from one stretch of normal data.** Every board episode is from TEP
   test run 1, so all 20 fault episodes share the same first 8 hours: 0.239 and 0.019 are each one measurement.
   The fault-free rate rests on two runs.
3. **No equal-false-alarm comparison.** The two detectors sit at different false-alarm rates, so their detection
   rates are not directly comparable; a curve over thresholds was not pre-registered and is not computed.

## Blocked / needs a decision
- Whether the paper compares at equal false-alarm rate (a threshold sweep for both, pre-registered) or reports the
  trade as it is.
- Whether FieldMind should adopt a multiple-testing correction on TEP (52 tags, 5.8 false alarms per hour), the open
  item from `reports/b2_tep_pack.md`, now with PCA as the reference.

## What I could not verify
- Published PCA results on TEP for this dataset (Rieth et al. 2017 runs): not fetched, so no outside check of 0.646.
- Whether fault 19's explanation (variability facts) holds for faults 10, 16 and 20 tick by tick.
- Board timing: PCA is not run on the board (not needed for detection rates).

## Why
Our fault-detection numbers on TEP and Cranfield (detection rate, false alarms, delay) come from FieldMind's
L1 checks and have no reference point. PCA monitoring with Hotelling's T² and the squared prediction error
(SPE, Q statistic) is the standard baseline in the TEP and Cranfield literature. It answers detection only
(is something wrong?), not diagnosis (which cause?), so it is compared with the detection half of the agent.

## Pre-registration (fixed before any PCA score)

### Training data (normal only, never a fault episode)
- **TEP:** all 500 runs of the official fault-free TRAINING file (`TEP_FaultFree_Training.RData`, 500 samples
  each, 250,000 samples), the same data `data/tep/fingerprint.py` fits our thresholds on.
- **Cranfield:** normal sets T1, T2, T3 (`Training.mat`, 33,397 samples at 1 Hz), the same data our Cranfield
  thresholds come from.
- Variables: the agent's own tags, in the episodes' column order (TEP 52, Cranfield 24). A tag whose normal
  standard deviation is exactly 0 is dropped (it cannot be standardised); the dropped tags are listed.

### Model
- Each tag standardised with its normal mean and standard deviation.
- PCA on the standardised normal data. **Components k = the smallest number explaining at least 90% of the
  normal variance.** Sensitivity row (reported, never selected): 95%.
- **Limits at 99%**, from the training data:
  - T²: k(n−1)(n+1) / (n(n−k)) · F(k, n−k; 0.99), n = training samples.
  - SPE: Jackson–Mudholkar (1979) from the residual eigenvalues.
  - Sensitivity row (reported, never selected): empirical 99th percentiles of the training T² and SPE.
- A sample alarms when T² **or** SPE is above its limit.

### Scoring (the evaluator's own functions, unchanged)
- **Primary, one decision per tick:** tick k alarms when the **last sample of its window** [k·tick, (k+1)·tick)
  alarms: the sample available when the tick publishes. TEP has one sample per tick (180 s); Cranfield 30.
  Secondary rows (reported, never selected): tick alarms if **any** sample of its window alarms; and the
  literature's **per-sample** rates.
- The ticks become a run of `state` = ALARM / NORMAL and are scored by `bench.evaluator.t7_detection`
  (detection rate inside fault windows, false-alarm rate before the fault, after it, detection delay) and,
  on TEP's fault-free episodes, `t5_false_positives` (false alarms per hour). Tick k is dated (k+1)·tick (T7).
- Episodes: the ones FieldMind was scored on — TEP board subset (22: 20 faults + 2 fault-free), Cranfield dev
  (6) and report (10).
- FieldMind's numbers on the same episodes: from the board runs `tep_v3_board`, `cranfield_dev_v3`,
  `cranfield_report_v3` (their T7 / T5 blocks; detection comes from code layers, identical in every arm).

### What is compared, and no tuning
Per plant and per fault: detection rate, false alarms before the fault, false alarms per hour fault-free
(TEP), detection delay — PCA (primary) beside FieldMind's L1. Nothing is adjusted after seeing a score: not k,
not the limits, not the tick rule, not FieldMind's thresholds.

### Expectations stated beforehand (so a surprise is visible)
- TEP faults 3, 9 and 15 are known in the literature to be nearly undetectable by PCA; FieldMind's L1 also
  misses them (reports/b2_tep_pack.md).
- Cranfield has three normal recordings from different days; PCA fitted on them may raise false alarms on
  other days' normal operation, as FieldMind's L1 does.

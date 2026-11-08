# PCA baseline (T² and SPE) for fault detection on TEP and Cranfield — report

## Status
PARTIAL — pre-registration only (committed before any PCA score is computed). Human go-ahead 2026-11-08.
Branch `pca-baseline` from `breadth-tep` (`1f7b422`). Laptop only; no board, no agent code.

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

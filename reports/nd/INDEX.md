# Nondeterminism paper — run index

One row per run. All plant data is synthetic. Status is `kept`, or `rejected` with the reason.

| date (laptop) | module | folder | what changed | headline number | status |
|---|---|---|---|---|---|
| 2026-11-05 | m0 | saved runs `bevideas_A1, A2, A3, A_meas, A_soak` (no new run) | none: existing dev runs re-read by `bench/nd_repeat.py saved` | NPU Llama 3B: 595 / 4,060 reply pairs differ (uncontrolled saved runs; not a controlled test) | kept as motivation only |
| 2026-11-09 | m5 | `results/nd/m5_decisions/` | none: the 5 saved runs re-read by `bench/nd_decisions.py`, replayed under 6 merge rules | published top cause differs on 6 / 1,380 ticks (3 incidents); right vs wrong 4 / 809 scored; belief-only 0 | kept (descriptive; rule comparison waits for m6) |
| 2026-11-09 | m1 | `results/nd/m1_repeat/` | none: 100 dev requests × 5 reps, NPU 2 sessions, CPU 1 full + 2 partial (USB resets), pinned build, Llama 3B | NPU 800 / 4,500 pairs differ (47 / 100 requests); CPU 0 / 3,509 | kept (CPU arm partial) |

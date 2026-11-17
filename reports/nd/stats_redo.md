# nd / #53 statistics redo: intervals for every per-call run (part 1: odd calls): report

## Status
PARTIAL. Part 1 done: one table, `reports/nd/stats_redo.csv`, covering **358 per-call result files** (369 after the 17 Nov evening rebuild) under `results/nd/`
(every file whose rows carry token records), with 95 % intervals and zero-count upper bounds. Not yet done: putting these
intervals into each individual report, intervals for the shares and for the length / Genie / GSM8K measures.
Shubham's request 17 Nov 18:21 (#53 first in G's laptop list). Post hoc: a re-analysis of finished runs, no new data.

## Method (`bench/nd_stats.py`, 4 tests, mutation checked)
- **Odd call** (as `bench.nd_tune.odd_calls`): after the first 2 calls of a file, a call whose full token record differs
  from the most common record of the same prompt (and length, for length sweeps). Failed calls are left out and counted.
- **Wilson 95 % interval** for the odd-call rate, treating calls as independent.
- **Zero counts:** the exact one-sided 95 % upper bound `1 − 0.05^(1/n)` (Clopper-Pearson; about 3/n).
- **Prompt-clustered interval:** percentile bootstrap that resamples prompts (2,000 resamples, seed 20261117), because
  calls of the same prompt are not independent.
- **Which to quote:** with only 20 prompts per arm, the cluster bootstrap is known to be too narrow at times (it is
  narrower than Wilson in several rows below). **Recommendation: quote the wider of the two intervals**, and the
  zero-count bound for zero counts.

## Headline arms (SM8750 unless noted)

| run | arm | calls | odd | 95 % interval (wider of Wilson / cluster) | zero-count upper bound | prompts varying |
|---|---|---|---|---|---|---|
| M9-44 (#35) | 100 µs wait, A | 298 | 30 | 7.1 % – 14.0 % | – | 18 |
| M9-44 | 100 µs wait, B | 298 | 41 | 10.3 % – 18.1 % | – | 18 |
| M9-44 | 3 threads | 298 | 0 | 0 – 1.3 % | **1.0 %** | 0 |
| M9-47 (#41) | 4 threads, a | 598 | 1 | 0.03 % – 0.94 % | – | 1 |
| M9-47 | 4 threads, b | 598 | 0 | 0 – 0.64 % | **0.50 %** | 0 |
| M9-47 | 3 threads | 598 | 0 | 0 – 0.64 % | **0.50 %** | 0 |
| M9-S54 (#37) | 3 threads, 2,000-call soak | 1,998 | 0 | 0 – 0.19 % | **0.15 %** | 0 |
| M9-49 (#42) | 3 threads, quiet a / load a / load b | 298 each | 0 / 0 / 0 | 0 – 1.3 % each | **1.0 %** each | 0 |
| M9-49 | 3 threads, quiet b | 298 | 1 | 0.06 % – 1.9 % | – | 1 |
| M9-50 (#43) | 6 threads | 92 | 47 | 41 % – 61 % | – | 20 |
| M9-50 | 3 threads / CPU lane | 98 each | 0 / 0 | 0 – 3.8 % | **3.0 %** | 0 |
| M9-37 (#15) | 4 rows (`-ub 4`), a / b | 98 each | 0 / 0 | 0 – 3.8 % | **3.0 %** | 0 |
| M9-37 | 5 rows (`-ub 5`), a / b | 97 / 98 | 71 / 72 | 64 % – 81 % | – | 20 / 20 |
| M9-42 (#20) | 100 µs wait, A / B (100-call arms) | 98 each | 0 / 3 | 0 – 3.8 % / 1.0 % – 8.6 % | 3.0 % / – | 0 / 3 |
| M9-S55 (#38, SM8650) | 100 µs wait, a / b | 298 each | 0 / 0 | 0 – 1.3 % | **1.0 %** | 0 |
| M9-S55 (SM8650) | 1 thread | 298 | 1 | 0.06 % – 1.9 % | – | 1 (the known call-14 case) |

Across the table, 163 of the 358 files have zero odd calls; for each the CSV gives its own upper bound.

## What it means, in plain words
1. **"No difference in N calls" is a bound, not zero:** 300 calls bound the rate below about 1 %; the 2,000-call soak
   bounds 3 threads below 0.15 %.
2. **The headline contrasts survive the intervals easily:** the 100 µs wait on the SM8750 (7–18 %) and 6 threads
   (41–61 %) do not overlap the 3-thread bounds (≤ 1 %); 4 vs 5 rows (≤ 3.8 % against 64–81 %).
3. **4 threads and 3 threads cannot be told apart by these runs** (intervals overlap: 0.03–0.94 % and 0–0.64 %). Saying
   "4 threads has a low rate, 3 threads none observed" is accurate; "3 threads is safer than 4" is not shown.
4. **Repeated calls of one prompt are correlated**, and with 20 prompts per arm the honest unit for some claims is the
   prompt (e.g. "18 of 20 prompts varied") rather than the call.

## Verification
| step | result |
|---|---|
| ran it | `python -m bench.nd_stats scan results/nd` over 358 files, 23 s |
| self-tests | `tests/test_nd_stats.py` 4 pass (Wilson against M9-44's reported 0.096–0.148; zero bound 300 → 0.99 %; odd calls per prompt; clustered interval wider when odd calls sit in one prompt) |
| independent re-derivation | the odd counts in the table equal the counts in each run's own report, which were themselves recounted by string comparison (M9-44 30 / 41, M9-47 1 / 0 / 0, M9-49 0 / 0 / 0 / 1, M9-37 71 / 72); the Wilson interval for 71 / 596 matches M9-44's report (0.0955–0.1476) |
| mutation check | inverting the odd-call rule (`h == top`) fails `test_odd_calls_counted_against_each_prompts_most_common_record` |

## Disagreements recorded, not resolved
- **Cluster bootstrap narrower than Wilson** in several rows (20 clusters). Handled by quoting the wider interval;
  a cluster method suited to few clusters (e.g. a cluster-robust Wilson with a design effect) is not done.

## Blocked / needs a decision
- Whether S wants the per-report edits (adding these intervals to each report's table) or one appendix table in the
  paper built from the CSV. G's default: the appendix table, plus the headline rows above in the main text.

## What I could not verify
- Intervals for the shares (bit-identical share) and for the length-sweep, Genie and GSM8K measures: not computed yet.
- Older files (modules before m9) are in the CSV but were not checked against their reports one by one.

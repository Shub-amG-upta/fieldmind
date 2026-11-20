# #56 (TA E6): agent copying by confidence level, from the echo replay — report

## Status
DONE (post hoc, laptop only). Question: does the model copy the retriever's line 1 more when the agent's own belief,
shown in the prompt, is more confident? **By the rule fixed before computing, M1 (the board's 3B Q4_0) "copies more when
confident"; M2, M2b, M3 and M4 show "no confidence effect".** M1's effect does not survive an episode-clustered interval
(the low bin is 24 requests from 9 episodes), so it is not a claim for the paper. **Laptop replays (Gagan's Mac, Metal) of
the echo set, not NPU results.** Boiler data synthetic.

Rule and code: `bench/nd_copyconf.py` (committed `74e0d07f` before any number was computed). Inputs:
`sched-study:results/echo/R_*.jsonl` and `reports/data/echo_requests.json` (`b96b1aa7`; sha256 R_m1 39c45524…, R_m2
ae912b5a…, R_m2b cc1a7153…, R_m3 bb99ff2c…, R_m4 86dfac55…, requests eb801bc8…). Output `reports/data/nd_copyconf_echo.json`.

**Confidence** = the first value on the prompt's line `WORLD MODEL: belief (from code): …`. Bins low < 0.6 ≤ mid < 0.9 ≤
high. Requests per bin (of 450): low 24 (boiler 12, TEP 10, Cranfield 2; 9 episodes, 8 from `dev_A01_fcv_seize`),
mid 58, high 368 (most at the 0.98 cap).

## Results: share of calls whose rank-1 is line 1 (Wilson 95 %), original order

| arm | low (24) | mid (58) | high (368) | reading |
|---|---|---|---|---|
| M1 3B Q4_0 | 0.917 [0.742, 0.977] | 0.966 [0.883, 0.990] | **1.000** [0.990, 1.000] | copies more when confident |
| M2 3B Q8_0 | 0.917 [0.742, 0.977] | 0.897 [0.792, 0.952] | 0.916 [0.883, 0.940] | no confidence effect |
| M2b 3B 16-bit | 0.917 [0.742, 0.977] | 0.897 [0.792, 0.952] | 0.927 [0.895, 0.949] | no confidence effect |
| M3 Qwen2.5 7B | 0.667 [0.467, 0.820] | 0.534 [0.408, 0.657] | 0.641 [0.591, 0.689] | no confidence effect |
| M4 Llama 3.1 8B | 0.625 [0.427, 0.788] | 0.638 [0.509, 0.749] | 0.568 [0.517, 0.618] | no confidence effect |

The same shape holds in the shuffled orderings and with line 1 put last (per-bin numbers in the JSON). M1's low bin
drops to 0.771 shuffled and 0.708 line-1-last, against 0.988 and 0.997 at high confidence.

**Right answers (exact case match, scored calls only; 23 / 52 / 364 per bin), original order:**

| arm | rank-1 right: low / mid / high | line 1 would have been right: low / mid / high |
|---|---|---|
| M1 | 0.174 / 0.442 / 0.363 | 0.217 / 0.423 / 0.363 |
| M3 | 0.304 / 0.269 / 0.365 | 0.217 / 0.423 / 0.363 |
| M4 | 0.087 / 0.346 / 0.332 | 0.217 / 0.423 / 0.363 |

- **Line 1 and the belief often name different cases:** the line-1 case is the belief's top case in 8 % (low), 28 %
  (mid) and 47 % (high) of requests. Even when confident, the agent's belief points elsewhere about half the time, and
  every model still mostly picks line 1, not the belief's case.
- At high confidence the larger models (M3, M4) leave line 1 about 40 % of the time, and their right-rate is no better
  than taking line 1 (0.365 and 0.332 vs 0.363), as `echo_replay.md` found overall.

## Verification
| step | result |
|---|---|
| ran the module | `python -m bench.nd_copyconf` on the five R files: the tables above; every request parsed in every ordering (n sums to 450 per ordering) |
| self-tests | `tests/test_nd_copyconf.py` 3 passed |
| independent re-derivation | the pooled original-order line-1 share recombined from the bins against `echo_replay.md`'s table (computed by `bench/echo_test.py` on `sched-study`, different code): M1 (22+56+368)/450 = 0.991 vs 0.991; M3 283/450 = 0.629 vs 0.629; M4 261/450 = 0.580 vs 0.580; relative difference 0 |
| mutation check | bin edges `lo <= c < hi` → `lo < c <= hi`: `test_belief_and_bins` failed; restored, 3 passed |

## Direction checks
| claim | expected (stated in the rule) | measured | OK/FAIL |
|---|---|---|---|
| more copying when confident | high-bin line-1 share above low, intervals apart | M1 yes (Wilson); others no | reported as the reading |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| bin edges | 0.6, 0.9 | DESIGN, after seeing the confidence values only (not outcomes) | 2–4 bins considered | which calls are "low" |
| MIN_N | 20 calls per bin | DESIGN | 10–30 | whether a reading is given |

## Numbers that changed
None. New breakdown of existing data.

## Disagreements recorded, not resolved
- **M1's "copies more when confident" depends on the interval.** Wilson, as registered in the file: low 0.742–0.977
  against high 0.990–1.000, apart. An **episode-clustered** bootstrap (2,000 resamples, seed 20261118), the project's
  usual "quote the wider interval": low 0.818–1.000 over 9 episodes, high 1.000–1.000: **they overlap**. The registered
  reading is kept as computed; the paper should say "no clear confidence effect" for M1, with this caveat.
- **Bins are confounded with plant and episode:** the low bin is half boiler and 8 of its 24 requests come from one
  episode. A per-plant split has too few low-confidence calls to read (Cranfield 2).

## Blocked / needs a decision
- "TA E6 plots": no plot spec was found in the repo; this report gives the tables. A figure (line-1 share by bin per
  arm) can be added to `paper_nd/figures/make_figures.py` if S wants it in the paper.

## What I could not verify
- Look-alike-group scoring for the Cranfield and TEP targets (the group maps live on `sched-study`); right-rates here
  are exact matches only, so they are lower than group-scored ones.
- Whether the shown belief value is what drives copying, rather than features that come with it (episode, plant, tick).

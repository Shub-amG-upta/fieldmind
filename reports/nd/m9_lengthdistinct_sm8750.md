# nd module 9, amendment M9-46 / length sweep with prompts that differ from the start, v79 at 6 threads: report

## Status
DONE. Amendment M9-46 (`reports/nd/m9_cause_prereg.md`, fixed about 06:05 on 17 Nov, before any run; S's spec of 04:14
plus a shared-source twin and a 3-thread control).
- **When:** 2026-11-17, 10:10–11:38 laptop time. **Board:** SM8750 `1d9c8f40`, pinned 99b95488c.
- **Reading: 1, "holds for distinct prompts".** The distinct set reads "longer prompts are less repeatable"
  (tau −0.408 / −0.405). The shared set reads the same (−0.539 / −0.449). Expected 3 or 4: **not met.**
- **Caveat that matters more than the label:** at 6 threads the share is 0 at almost every length from 110 tokens up,
  in both sets; the "trend" is the 50- and 75-token cells against everything else, and the tau values sit just past the
  0.40 line. See "What it means".

Synthetic prompts (FaultExplainer's TEP requests, text only). Data: `results/nd/m9_lengthdistinct_sm8750/`.

## Results
Llama 3.2 3B Q4_0, NPU lane, 12 lengths × 6 sources × 5 reps = 360 calls per pass, fresh server each, first 2 calls
set aside. Validity: lane logs read 6 / 6 / 3 / 6 / 6 threads as registered (5 / 5); the distinct set passed the
60-token check (`content_start` 30, largest shared run after it **10 tokens**).

**Bit-identical share by length:**

| pass | set, threads | 50 | 75 | 110 | 160 | 230 | 330 | 480 | 700 | 1000 | 1400 | 1900 | 2500 | tau-b |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LA | distinct, 6 | 0.600 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | −0.408 |
| LB | distinct, 6 | 0.167 | 0 | 0 | 0.011 | 0 | 0.047 | 0 | 0 | 0 | 0 | 0 | 0 | −0.405 |
| SA | shared, 6 | 0.703 | 0.471 | 0 | 0 | 0 | 0.381 | 0 | 0 | 0 | 0 | 0 | 0 | −0.539 |
| SB | shared, 6 | 0.833 | 0.381 | 0 | 0 | 0 | 0 | 0 | 0.200 | 0 | 0 | 0 | 0 | −0.449 |
| LC | distinct, **3** | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | – |

| pass | ok calls | failed | "@" replies | long cells (≥ 700) varying |
|---|---|---|---|---|
| LA | 360 | 0 | 31 | 30 / 30 |
| SA | 360 | 0 | 38 | 30 / 30 |
| SB | 279 | **81** | 21 | 29 / 30 |
| LB | 360 | 0 | 41 | 30 / 30 |
| LC | 360 | 0 | **0** | **0 / 30** |

**SB's server stopped answering in its 4th repeat** ("Remote end closed connection without response"); the remaining
81 calls failed. Its share and tau use the 279 ok calls. The default (6 threads) has had failed calls in earlier
arms too (M9-34, M9-36).

## Reading (as registered)
- LC (control): share 1.000 at every length, as expected; nothing to report first.
- Distinct set reads "longer prompts are less repeatable": **reading 1.** (Reading 2 needs the distinct set to read "no
  length trend"; it does not.)
- **Expected:** 3 or 4. Not met.

## What it means, in plain words
1. **Making the six prompts different from their first tokens did not change the picture.** Both sets give the same
   pattern, so the earlier length results are not an artefact of the shared opening.
2. **At the default 6 threads this chip varies at nearly every length.** From 110 tokens up, almost no position is
   bit-identical in either set, and every long cell varies. Only the shortest prompts (50, sometimes 75 tokens) are
   partly repeatable. The registered tau rule calls that a trend; it is closer to a step between 50–75 tokens and the
   rest.
3. **3 threads is clean at every length up to 2,500 tokens** (LC, and S's M9-S53 for six models).
4. **"@" garbage is common at 6 threads** (21–41 replies per pass, at all lengths, most at 2,500 tokens) and absent at 3.

## Analysis-code change (needed to produce the shared set's numbers)
`bench.nd_probs.jitter` raised `TypeError` on the shared set: the server writes a NaN logprob as `null` (token 31, the
"@" garbage), and when every call of a prompt had it at the same position the spread could not be taken. The fix skips
such positions and counts them (`null_logprob_positions_skipped`). No earlier result can change: any earlier run that
reached that line would have raised. Checked: the distinct set's summary is identical before and after the fix. Test
`test_jitter_skips_null_logprob_positions_and_counts_them`; mutation (removing the `continue`) makes it fail.

## Verification
| step | result |
|---|---|
| ran it | 5 passes, 1,800 calls, 1,719 ok, 81 failed (SB, server stopped); summaries for both sets and the control |
| self-tests | `tests/test_nd_probs.py`, `tests/test_nd_length_sweep.py`, `tests/test_nd_tune.py`: 34 pass |
| independent re-derivation | tau-b recomputed with my own implementation from the share tables (not `nd_shape_run.tau_b`): LA −0.4082, LB −0.4045, SA −0.5394, SB −0.4495, identical to the tool (difference 0). Note: same shares as input, so this checks the tau step, not the shares |
| mutation check | `prepare --distinct-within` (disabling the refusal fails 2 tests, registered before the run); `jitter` null fix (removing the skip fails its test) |

## Disagreements recorded, not resolved
- **Expected 3 or 4 (no trend, or other); got 1.** Recorded; not re-read.
- **The tau values (−0.40 to −0.54) are just past the registered 0.40 line,** and the pattern is a step at 50–75
  tokens, not a gradual fall. Reported as registered; the shape is described here, not used to change the reading.
- **SB lost 81 calls to a server stop.** Not explained.

## Blocked / needs a decision
- None from this run. For the paper (G + S): the length effect on v79 at 6 threads is "only the shortest prompts are
  partly repeatable", not a dose-response.

## What I could not verify
- Why SB's server stopped (the lane log at the end of the pass is kept; not analysed).
- Whether the step sits between 50 and 75 tokens for a reason (HMX use depends on rows, not prompt length, at a fixed
  batch; not tested).

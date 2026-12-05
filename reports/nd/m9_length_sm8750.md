# nd module 9, amendment M9-S38b / does the bit-identical share change with prompt length? SM8750, 5 threads: report

## Status
DONE. Amendment M9-S38b (`reports/nd/m9_cause_prereg.md`, fixed `4582c7e` before any run). Run by G on the SM8750
(`1d9c8f40`) with S's driver unchanged (`results/nd/run_length_sm8750.sh`, chain `run_s_chain_sm8750.sh`), 04:15–04:51
laptop time; scored by S. Pinned 99b95488c, Llama 3.2 3B Q4_0, `GGML_HEXAGON_NHVX=5`.
- **Reading (registered): "no length trend"** (τ −0.18 and 0.00, both |τ| < 0.20).
- The SM8650 twin (M9-S38, 3 threads) has not run yet; it runs after the gate's A/C arms.

Text prompts only (FaultExplainer TEP prompts, cut to length). No plant data is read. No energy figures.
Data: `results/nd/length_sm8750/` (`LA.jsonl`, `LB.jsonl`, lane logs, `summary.json`).

## Validity
| check | result |
|---|---|
| lane log, both passes | `hwinfo: threads 5, hvx 5`; `offloaded 29/29 layers` |
| sources long enough | 2,631–2,638 tokens each (`prepare`; ≥ 2,500 required) |
| calls | 360 + 360, all `ok`; 0 failed |
| "@" garbage | 0 replies of 720 |
| empty replies | 5 per pass, all source 4 at 2,500 tokens: a single end-of-text token, the same record every time (a cut that ends the turn; not a failure) |
| cooling | 35.7 °C before LA, 31.5 °C before LB (rule ≤ 36.0 °C, ≥ 10 min) |

## Results: bit-identical share by length (first 2 calls of each session set aside; 6 sources × 5 reps)
| tokens | 50 | 75 | 110 | 160 | 230 | 330 | 480 | 700 | 1000 | 1400 | 1900 | 2500 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LA (order A) | 1.000 | 0.833 | 0.000 | 0.000 | 0.500 | 1.000 | 0.000 | 0.667 | 0.500 | 0.667 | 0.593 | 0.000 |
| LB (order B) | 1.000 | 0.500 | 0.167 | 0.000 | 0.667 | 0.833 | 0.000 | 0.833 | 0.833 | 0.516 | 0.970 | 0.000 |
| sources varying, LA / LB (of 6) | 0 / 0 | 1 / 3 | 6 / 5 | 6 / 6 | 3 / 2 | 0 / 1 | 6 / 6 | 2 / 1 | 3 / 1 | 2 / 3 | 3 / 2 | 6 / 6 |

| pass | τ-b (length, share) |
|---|---|
| LA | **−0.179** |
| LB | **0.000** |

## Reading (as registered)
**"No length trend":** |τ| < 0.20 in both passes. Not "more repeatable" (needs ≥ +0.40 in both) or "less repeatable"
(≤ −0.40 in both). Expected (a guess, low confidence): "more repeatable" or "undetermined". **Not met.**

LA's −0.179 is close to the 0.20 bar; the reading stands as registered.

## Post hoc, labelled (not in the rule)
- **The share depends on the length, but not in one direction.** The two passes agree length by length
  (τ-b between LA's and LB's shares over the 12 lengths: **+0.58**). 110, 160, 480 and 2,500 tokens vary in (nearly)
  every source in both passes; 50 tokens never varies; 330 and 700 are mostly identical.
- **So #3 part 2's trend (75–215 tokens, τ +0.36 / +0.45) does not extend** over 50–2,500 tokens on this chip and
  setting. Inside 75–215 the shares here fall with length (75 → 110 → 160), the opposite of part 2's direction; part 2
  used different lengths and prompts, so the two are not directly comparable.
- Which property of a length makes it vary is not explained. The shape predictor of #3 was not supported, and this
  test was not designed to find one.

## What it means, in plain words
1. **Longer prompts are not more (or less) repeatable on the SM8750 at 5 threads.** Over 50 to 2,500 tokens, length
   and repeatability have no steady relationship.
2. **Particular lengths do matter, and repeatably:** some lengths vary every time, others almost never, in both passes.
   What sets them apart is open.
3. **No "@" garbage at 5 threads, even at 2,500 tokens** (the default 6 threads gave 88% "@" on prompts this long in
   M9-25). Post hoc; one session per pass.

## Verification
| step | result |
|---|---|
| ran it | 2 passes × 360 calls, 0 failed (G); `analyse` re-run by S on the pushed rows: same reading as the driver's summary line |
| self-tests | `tests/test_nd_length_sweep.py`: 6 pass (unchanged since M9-S38, 6/6 mutations caught then) |
| independent re-derivation | sources varying per length counted by hashing each call's full token record (not `bench.nd_probs`): share 1.0 ⇔ 0 varying (LA 50, 330; LB 50) and share 0.0 ⇔ 6 varying (LA 110, 160, 480, 2500; LB 160, 480, 2500) in every case; agrees with the analyser |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| validity: 5 threads | `hwinfo: threads 5` | 5 / 5 in both passes | OK |
| a session's first 2 calls set aside | yes | yes (`analyse`) | OK |

## Disagreements recorded, not resolved
- **Correction recorded 2026-11-17 (after the run; found while preparing M9-S52):** the 6 FaultExplainer TEP sources share their first 2,196 tokens (the process description; they differ only in the fault data at the end). So at every length from 50 to 1,900 tokens the 6 "sources" are **one prompt**, asked in 6 interleaved groups of 5 calls; only the 2,500-token cells are 6 different prompts. The measurements stand (each cell is still 5 repeated calls of a prompt), but "sources varying (of 6)" at ≤ 1,900 tokens counts groups of the same prompt, not different prompts, and the length result rests on one prompt per length from one prompt family. Not re-scored; the registration is unchanged. Checked by comparing the token ids of the 6 sources (first difference at index 2,197 for every pair with source 0) and by the source file (8,844 shared leading characters of ~10,330).
- **#3 part 2 (75–215 tokens, same chip and thread count) saw τ(length, share) +0.36 / +0.45; here the full-range τ is
  −0.18 / 0.00**, and inside 75–215 the shares fall with length. Different prompts (agent requests there, FaultExplainer
  text cut to length here) and different lengths. Not explained.

## Blocked / needs a decision
- None from this run.

## What I could not verify
- Whether the length effect holds on prompts that differ from their first token (one prompt family here).
- **Why certain lengths vary** (110, 160, 480, 2,500 tokens here). Nothing in this test can tell.
- Whether the same lengths vary on the SM8650 at 3 threads: M9-S38 will show it.
- One session per pass; arm order fixed per pass (A forward, B reversed), so heat and order are partly confounded with
  length within a pass.

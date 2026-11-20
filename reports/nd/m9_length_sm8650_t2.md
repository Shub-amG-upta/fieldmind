# nd module 9, amendment M9-S45b (#25) / prompt length on the SM8650 at 2 threads (thread count on the same chip): report

## Status
DONE (S45b). Amendment M9-S45 (`reports/nd/m9_cause_prereg.md`, fixed `32f74d6` before any run). Driver
`results/nd/run_m9_s45.sh sm8650 2`. S45a (SM8750, 3 threads) is in `reports/nd/m9_length_sm8750_t3.md`.
- **When:** 2026-11-17, 01:35–02:16 laptop time (the driver was stopped while still waiting, before any call, for the
  21:20–22:00 laptop shutdown on 16 Nov, and restarted at 22:51). **Board:** SM8650 `ab8f6592`, pinned 99b95488c, 2 HVX threads.
- **Reading (registered): "longer prompts are less repeatable"** (τ −0.80 and −0.77, both ≤ −0.40).

Text prompts only (6 FaultExplainer TEP sources cut to 12 lengths, 50–2,500 tokens, 5 reps). Data:
`results/nd/length_sm8650_t2/` (`summary.json` = the analyser's output).

## Validity
| check | result |
|---|---|
| lane logs | `hwinfo: threads 2`, 29/29 layers offloaded, both passes |
| calls | 360 + 360, all ok; 0 failed |
| prompt sizes | source token counts 2,631–2,638 (all ≥ 2,500, as `prepare` requires) |
| cooling | ≤ 35.1 °C and ≥ 10 min before each pass; chip 39.9 → 64.3 °C (LA), 35.1 → 64.0 °C (LB) |

## Results: bit-identical share by length (first 2 calls of each session set aside)
| tokens | 50 | 75 | 110 | 160 | 230 | 330 | 480 | 700 | 1000 | 1400 | 1900 | 2500 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| share LA | 1 | 1 | 1 | 1 | 0.83 | 1 | 0.67 | 0 | 0.33 | 0 | 0 | 0 |
| share LB | 1 | 1 | 1 | 1 | 1 | 1 | 0.67 | 0.17 | 0.20 | 0.17 | 0.19 | 0 |
| sources varying LA / LB (of 6) | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 0 | 0 / 0 | 2 / 2 | 6 / 5 | 4 / 5 | 6 / 5 | 6 / 5 | 6 / 6 |

| pass | τ-b (length, share) |
|---|---|
| LA | −0.80 |
| LB | −0.77 |

## Reading and the registered comparison
- **Registered reading: "longer prompts are less repeatable"** (τ ≤ −0.40 in both passes).
- **Registered comparison:** "S45b shows whether the SM8650's effect holds at 2 threads." **It holds.** Together with
  S45a, which reads neither case of the comparison (`m9_length_sm8750_t3.md`), the three runs at matched settings are:

| run | chip, threads | short prompts (≤ 160 tokens) | long prompts (≥ 700 tokens) | τ LA / LB |
|---|---|---|---|---|
| M9-S38 | SM8650, 3 | identical up to 110; 160 partly | vary in every source | −0.87 / −0.89 |
| **M9-S45b** | **SM8650, 2** | **identical** | **vary in 5–6 of 6 sources** | **−0.80 / −0.77** |
| M9-S45a | SM8750, 3 | identical | identical | undefined (no spread) |

## What it means, in plain words
1. **On the SM8650 the length effect is there at 2 threads as well as at 3:** prompts up to 160 tokens give identical
   answers, prompts of 700 tokens or more vary in almost every source.
2. **At 3 threads the two chips differ** (S45a): the SM8750 does not vary at any length. So the length effect seen on the
   SM8650 is not explained by the thread count alone; on these runs it goes with the chip.
3. **The SM8650's agent prompts (~700 tokens) sit in the varying region even at 2 threads,** which fits the tuner's
   choice of 1 thread on this chip (M9-S39).

## Post hoc, labelled (not in the rule)
- **Where the drop starts moves with the thread count:** mean share of the two passes first falls below 1 at 160 tokens at
  3 threads (0.67) and at 230 tokens at 2 threads (0.92), and reaches about 0 at 700 tokens at 3 threads against
  0.08–0.27 from 700 tokens at 2 threads. Two thread counts, one chip; described only.
- **The two passes agree** (τ-b between LA's and LB's shares over the 12 lengths: +0.90).

## Verification
| step | result |
|---|---|
| ran it | 2 passes × 360 calls, 0 failed |
| self-tests | `tests/test_nd_length_sweep.py` unchanged since its mutation check (6 pass, 6 of 6 mutations caught) |
| independent re-derivation | (1) sources varying per length recounted by comparing each call's full token record as a sorted JSON string (not the analyser's code): share 1.0 ⇔ 0 varying and share 0.0 ⇔ 6 varying in every case, as in the table; (2) τ-b recomputed with `scipy.stats.kendalltau`: −0.8008 / −0.7659, equal to the analyser's to 4 decimals (relative difference 0) |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| short prompts are repeatable at 2 threads | share 1 at 50–160 tokens | 1 / 1 at all four, both passes | OK |
| fewer threads is not less repeatable than more | 2-thread share ≥ 3-thread share per length | mean share ≥ at all 12 lengths (post hoc) | OK |

## Disagreements recorded, not resolved
- **Correction recorded 2026-11-17 (after the run; found while preparing M9-S52):** the 6 FaultExplainer TEP sources share their first 2,196 tokens (the process description; they differ only in the fault data at the end). So at every length from 50 to 1,900 tokens the 6 "sources" are **one prompt**, asked in 6 interleaved groups of 5 calls; only the 2,500-token cells are 6 different prompts. The measurements stand (each cell is still 5 repeated calls of a prompt), but "sources varying (of 6)" at ≤ 1,900 tokens counts groups of the same prompt, not different prompts, and the length result rests on one prompt per length from one prompt family. Not re-scored; the registration is unchanged. Checked by comparing the token ids of the 6 sources (first difference at index 2,197 for every pair with source 0) and by the source file (8,844 shared leading characters of ~10,330).

## Blocked / needs a decision
- None.

## What I could not verify
- Whether the length effect holds on prompts that differ from their first token (one prompt family here).
- Whether 1 thread on the SM8650 is repeatable at 2,500 tokens (not registered; the tuner's 1-thread validation used
  ~700-token agent prompts).
- Why the length effect goes with the chip at 3 threads (not tested).

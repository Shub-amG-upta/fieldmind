# nd module 9, amendment M9-S38 / does the bit-identical share change with prompt length? SM8650, 3 threads: report

## Status
DONE. Amendment M9-S38 (`reports/nd/m9_cause_prereg.md`, fixed before any run; order moved by gate amendment 5 before
it ran). Run on the SM8650 (`ab8f6592`), 12:05–12:42 laptop time, by `results/nd/run_length_sm8650.sh` started from
`fe-baseline`'s `results/gate/run_after_tep_sm8650.sh`. Pinned 99b95488c, Llama 3.2 3B Q4_0, `GGML_HEXAGON_NHVX=3`.
- **Reading (registered): "longer prompts are less repeatable"** (τ −0.87 and −0.89, both ≤ −0.40).
- Twin on the SM8750 at 5 threads (M9-S38b, `reports/nd/m9_length_sm8750.md`): "no length trend".

Text prompts only (FaultExplainer TEP prompts, cut to length). No plant data is read. No energy figures.
Data: `results/nd/length_sm8650/` (`LA.jsonl`, `LB.jsonl`, lane logs, `summary.json`).

## Validity
| check | result |
|---|---|
| lane log, both passes | `hwinfo: threads 3, hvx 3`; `offloaded 29/29 layers` |
| sources long enough | 2,631–2,638 tokens each (the same 6 sources as M9-S38b) |
| calls | 360 + 360, all `ok`; 0 failed |
| "@" garbage | 0 replies of 720 |
| empty replies | 5 per pass, all source 4 at 2,500 tokens (one end-of-text token, the same record each time; as on the SM8750) |
| cooling | 35.1 °C before LA, 31.4 °C before LB (rule ≤ 35.1 °C, ≥ 10 min) |

## Results: bit-identical share by length (first 2 calls of each session set aside; 6 sources × 5 reps)
| tokens | 50 | 75 | 110 | 160 | 230 | 330 | 480 | 700 | 1000 | 1400 | 1900 | 2500 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LA (order A) | 1.000 | 1.000 | 1.000 | 0.500 | 0.500 | 0.500 | 0.333 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| LB (order B) | 1.000 | 1.000 | 1.000 | 0.833 | 0.833 | 0.578 | 0.167 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| sources varying, LA / LB (of 6) | 0 / 0 | 0 / 0 | 0 / 0 | 3 / 1 | 3 / 1 | 3 / 3 | 4 / 5 | 6 / 6 | 6 / 6 | 6 / 6 | 6 / 6 | 6 / 6 |

| pass | τ-b (length, share) |
|---|---|
| LA | **−0.870** |
| LB | **−0.888** |

## Reading (as registered)
**"Longer prompts are less repeatable":** τ ≤ −0.40 in both passes.
**Expected (a guess, low confidence):** "undetermined" or "longer prompts are more repeatable" up to a few hundred
tokens. **Not met: the direction is the opposite.**

## Side by side with the SM8750 (M9-S38b; no pooled reading, as registered)
| | SM8650, 3 threads (this run) | SM8750, 5 threads (M9-S38b) |
|---|---|---|
| reading | **longer prompts are less repeatable** (τ −0.87 / −0.89) | **no length trend** (τ −0.18 / 0.00) |
| short prompts (50–110 tokens) | identical in every source, both passes | 50 identical; 110 varies in 5–6 of 6 |
| long prompts (700–2,500) | vary in every source, both passes | mixed (0.5–0.97), 2,500 varies |
| "@" garbage | 0 / 720 | 0 / 720 |

The two runs differ in chip **and** thread count, so the difference is not attributed to the chip (registered limit).

## Post hoc, labelled (not in the rule)
- **The two passes agree almost exactly** (τ-b between LA's and LB's shares over the 12 lengths: +0.98).
- **The shape is a step, not a slope:** identical up to 110 tokens, partly repeatable from 160 to 480, never identical
  from 700 tokens up.
- **The two chips' length patterns are unrelated** (τ-b between the two chips' mean shares per length: +0.04).
- The agent's own prompts are several hundred tokens (M9's 20 agent prompts: 722–737 tokens for the first four, #3;
  gate episode `tep_board_F01_r1`: 824 tokens mean), so on the SM8650 at 3 threads they sit in or near the "never
  identical" range of this sweep.

## What it means, in plain words
1. **On the SM8650 at 3 threads, the variation needs a long prompt.** Prompts of up to about 110 tokens gave the same
   bits every time; from about 700 tokens up, no prompt did. In between, some did and some did not.
2. **This is not true of every chip and setting.** On the SM8750 at 5 threads the same prompts show no steady length
   effect. What makes the two differ (chip, thread count, or both) is open.
3. **For a deployed agent,** shortening the prompt is not a practical fix on its own (the agent's prompts are several
   hundred tokens, far above 110); fewer threads or the wait remain the fixes.

## Verification
| step | result |
|---|---|
| ran it | 2 passes × 360 calls, 0 failed; `analyse` reading "longer prompts are less repeatable" (the driver's summary) |
| self-tests | `tests/test_nd_length_sweep.py`: 6 pass (unchanged; 6/6 mutations caught at registration) |
| independent re-derivation | sources varying per length counted by hashing each call's full token record (not `bench.nd_probs`): share 1.0 ⇔ 0 varying (LA and LB 50, 75, 110) and share 0.0 ⇔ 6 varying (LA and LB 700–2,500) in every case; agrees with the analyser |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| validity: 3 threads | `hwinfo: threads 3` | 3 / 3 in both passes | OK |
| the registered guess | more repeatable or undetermined | less repeatable | recorded, not met |

## Disagreements recorded, not resolved
- **Correction recorded 2026-11-17 (after the run; found while preparing M9-S52):** the 6 FaultExplainer TEP sources share their first 2,196 tokens (the process description; they differ only in the fault data at the end). So at every length from 50 to 1,900 tokens the 6 "sources" are **one prompt**, asked in 6 interleaved groups of 5 calls; only the 2,500-token cells are 6 different prompts. The measurements stand (each cell is still 5 repeated calls of a prompt), but "sources varying (of 6)" at ≤ 1,900 tokens counts groups of the same prompt, not different prompts, and the length result rests on one prompt per length from one prompt family. Not re-scored; the registration is unchanged. Checked by comparing the token ids of the 6 sources (first difference at index 2,197 for every pair with source 0) and by the source file (8,844 shared leading characters of ~10,330).
- **The registered guess was the opposite direction.** Recorded; the reading stands as measured.
- **M9-11 (SM8650, 3 threads, 20 agent prompts of about 700–740 tokens) read 45.7% / 32.9% bit-identical with 13–14 of
  20 prompts varying; here 700 tokens reads 0.0% with 6 of 6 sources varying.** Different prompt texts (agent requests
  there, FaultExplainer text cut mid-sentence here), different answers (agent JSON there, 16 free tokens here) and
  different sessions. Not explained.
- **#3 part 2 (SM8750, 5 threads) saw longer prompts more repeatable over 75–215 tokens;** here the SM8650 at 3 threads
  is less repeatable over the same range. Different chips, thread counts and prompts. Not explained.

## Blocked / needs a decision
- None from this run.

## What I could not verify
- Whether the length effect holds on prompts that differ from their first token (one prompt family here).
- **Why length matters on this chip and setting.** Longer prompts mean more prefill work through the HMX path (M9-37:
  the variation needs HMX), but no test here separates "more HMX multiplies" from other effects of length.
- **Whether the chip or the thread count makes the SM8650 and SM8750 differ.** A same-thread-count comparison would be
  a new amendment.
- One session per pass; pass order fixed (A forward, B reversed), so heat and order are partly confounded with length
  within a pass (the reversed pass gives the same shape, τ +0.98 between passes).

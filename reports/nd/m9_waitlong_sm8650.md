# nd module 9, amendment M9-S50 (#32) / the wait on long prompts on the SM8650: report

## Status
DONE. Amendment M9-S50 (`reports/nd/m9_cause_prereg.md`, fixed `42b6691` before any run; order changes before any run
recorded). Driver `results/nd/run_m9_s50.sh`.
- **When:** 2026-11-17, 11:40–13:59 laptop time. **Board:** SM8650 `ab8f6592`, default 4 HVX threads in every pass.
- **Readings (registered):**
  - **100 µs: "partial"** (4 and 1 varying long cells of 30; neither 0 in both, nor ≥ 5 in both).
  - **80 µs: "the wait does not hold on long prompts"** (26 and 29 of 30, both ≥ 5).
  - The default varies (30 / 30 in both passes), so neither reading is "uninformative".
- **Expected (a guess, registered): both "hold". Not met for either.**

M9-S38's length sweep (6 FaultExplainer TEP sources, 12 lengths 50–2,500 tokens, 5 reps, 16 answer tokens). Long cells
= lengths ≥ 700 tokens (5 lengths × 6 sources = 30 per pass). Same-prompt property: up to 1,900 tokens each length is one
prompt (the six sources share their first 2,196 tokens); only the 2,500-token cells are six different prompts.
Data: `results/nd/m9_waitlong_sm8650/` (`waitlong.json`).

## Validity
| check | result |
|---|---|
| builds | D 99b95488c, W80 77c7f07ee (pushed by the driver, sha256 equal, `--version` checked; deleted by the driver at the end), W100 f7a381369 (`--version` checked) |
| lane logs | every pass `hwinfo: threads 4`, 29/29 layers offloaded |
| calls | 6 × 360 = 2,160, all ok; 0 failed |
| cooling | ≤ 35.1 °C and ≥ 10 min before each server start (30.6–34.7 °C); the "start" readings of 33.7–38.4 °C are taken after the model loads |

## Results: varying cells by length (of 6; first 2 calls of a pass set aside)
| tokens | 50 | 75 | 110 | 160 | 230 | 330 | 480 | 700 | 1000 | 1400 | 1900 | 2500 | long (of 30) | median call |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D_LA (default) | 1 | 0 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | **30** | 1.53 s |
| D_LB | 1 | 0 | 4 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | **30** | 1.48 s |
| W80_LA (80 µs) | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 4 | 5 | 5 | 6 | 6 | **26** | 1.63 s |
| W80_LB | 0 | 0 | 0 | 0 | 0 | 1 | 5 | 5 | 6 | 6 | 6 | 6 | **29** | 1.60 s |
| W100_LA (100 µs) | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 3 | **4** | 1.68 s |
| W100_LB | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | **1** | 1.69 s |

## Reading (as registered)
- D has ≥ 5 varying long cells in both passes: the effect is present.
- W80: 26 and 29, both ≥ 5: **"the wait does not hold on long prompts"**.
- W100: 4 and 1: not 0 in both, not ≥ 5 in both: **"partial"**.

## What it means, in plain words
1. **On the SM8650 the wait's protection shrinks with prompt length.** 80 µs keeps answers identical up to about 330
   tokens and fails from about 480; 100 µs keeps them identical up to 1,400 tokens (one cell at 480 in pass A) and lets a
   little through at 1,900–2,500 tokens (5 of 60 long cells over the two passes, 4 of them at 2,500).
2. **So the 100 µs wait is this chip's cheap fix for normal prompts, not for the longest ones.** Its cost here is
   +10–15 % per call against the default (100 µs: 1.68 / 1.69 s against 1.53 / 1.48 s; 80 µs: +7–8 %; 16-token
   answers; +18 % in M9-S44 with longer answers). (Corrected 2026-11-17 in the audit: first written as +6–10 %.)
3. **Combined with M9-S55** (100 µs: 0 / 596 odd calls over 300-call sessions of ~700-token prompts): on this chip the wait
   holds over long sessions but not fully over long prompts. Whether 1 thread holds on long prompts is M9-S57 (#39).
4. **A hint about the mechanism (not tested):** a longer prompt needs a longer wait. If the wait covers a window in which
   the output copy can overtake unfinished work, that window grows with the size of the prompt batch.

## Post hoc, labelled (not in the rule)
- The default varies at 110 tokens and up but hardly at 50–75 (1 and 0 cells), as on the SM8750 at 6 threads (M9-46).
- W100's failures sit almost all at 2,500 tokens, the only length where the six cells are six different prompts; with one
  prompt per length below that, "1,900 tokens is clean" rests on one prompt.

## Verification
| step | result |
|---|---|
| ran it | 6 passes × 360 calls, 0 failed |
| self-tests | `tests/test_nd_length_sweep.py` 19 pass on the current code (the `waitlong` tests caught 6 / 6 mutations, 42b6691) |
| independent re-derivation | varying cells recounted per pass by comparing full token records as sorted JSON strings per (length, source), without `varying_cells`: long cells 30, 30, 26, 29, 4, 1, equal to `waitlong.json` (relative difference 0); the by-length table comes from this recount |
| mutation check | not applicable (no new code in this run) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| a wait is slower than the default | slower | 1.60–1.69 vs 1.48–1.53 s | OK |
| a longer wait protects at least as well | W100 ≤ W80 varying at every length | yes, at all 12 lengths, both passes | OK |

## Disagreements recorded, not resolved
- **Expected "hold" for both waits; got "partial" (100 µs) and "does not hold" (80 µs).** M9-S42's "sharp at 80 µs"
  holds on ~700-token prompts only.

## Blocked / needs a decision
- None.

## What I could not verify
- Whether a wait longer than 100 µs holds at 2,500 tokens (no build; not registered).
- Whether the length pattern holds for prompts that differ from their first token on this chip (M9-46 tested that on the
  SM8750 at 6 threads only).

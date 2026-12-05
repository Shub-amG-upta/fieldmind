# nd module 9, amendment M9-48 (#26, SM8750 part) / Qualcomm Genie against llama.cpp, Llama 3.2 1B, v79: report

## Status
DONE. Amendment M9-48 (`reports/nd/m9_cause_prereg.md`, fixed about 13:04 on 17 Nov, before any run; S's spec of 12:51).
- **When:** 2026-11-17, 13:36–15:18 laptop time. **Board:** SM8750 `1d9c8f40`. Genie: the board's AI Hub export of Llama 3.2
  1B Instruct W4A16 (QAIRT 2.45, context 4,096); llama.cpp: pinned 99b95488c, Llama-3.2-1B Q4_0 (our recipe).
- **Reading: 3, "other".** Genie was repeatable on the agent prompts (0 of 20 varying) but **not on every length cell**:
  3 and 6 cells varied in its two passes (3 and 5 long cells), each time one call in five. That fails reading 1
  (Genie 0 everywhere) and reading 2 (≥ 4 long cells in **both** passes). llama.cpp at 6 threads varied in 29 of 30 long
  cells in both passes. Expected 1: **not met.**

Synthetic prompts (agent prompts; FaultExplainer TEP text). Data: `results/nd/m9_genie_sm8750/`.

## Results
**Agent prompts (GN, Genie, 20 × 5):** 100 / 100 ok, **0 prompts varying**, 0 of 200 reply pairs differ.

**Length prompts (12 lengths 50–2,500 × 6 sources × 5 calls per pass):**

| pass | runtime | calls ok / failed | cells varying (all) | long cells (≥ 700) varying |
|---|---|---|---|---|
| GA | Genie, order A | 355 / 5 | **3 of 71** | **3 of 29** |
| GB | Genie, order B | 355 / 5 | **6 of 71** | **5 of 29** |
| LA | llama.cpp 6 threads, order A | 360 / 0 | – | **29 of 30** |
| LB | llama.cpp 6 threads, order B | 360 / 0 | – | **29 of 30** |

**The Genie cells that varied** (each: 5 calls, one or two replies different from the rest):

| pass | cell | odd call(s) (rep) | where the text first differs |
|---|---|---|---|
| GA | 1,400 tokens, source 2 | 4 | character 225 |
| GA | 1,400, source 3 | 2 | character 43 |
| GA | 2,500, source 3 | 3 | character 4 |
| GB | 75, source 1 | 0 (first call) | character 192 |
| GB | 1,400, source 0 | 3 | character 164 |
| GB | 1,400, source 2 | 2 | character 164 |
| GB | 1,400, source 4 | 2 | one reply is a prefix of the other |
| GB | 1,900, source 5 | 1 and 4 (3 distinct replies) | character 85 |
| GB | 2,500, source 3 | 3 | character 4 |

**Genie failures:** the cell 2,500 tokens / source 5 failed on all 5 calls in both passes (10 calls): `genie-t2t-run`
returned 0 but printed no `[BEGIN]` / `[END]` answer. Not explained. Genie's own prompt-token count is one more than the
cell's length on every call (`max_prompt_token_gap` 1; probably its own start token).

**llama.cpp 1B at 6 threads, share by length** (post hoc beside the registered count): LA 1.0, 1.0, 0.67, 0.17, 0, 0.09,
0, 0.17, 0, 0, 0, 0 (50 → 2,500 tokens); LB 1.0, 1.0, 0, 0.17, 0, 0.67, 0, 0.8, 0, 0, 0, 0. Repeatable only at 50–75 tokens.

## Reading (as registered)
- **Not 1:** Genie has varying cells (3 and 6).
- **Not 2:** long cells 3 (GA) and 5 (GB): not ≥ 4 in both passes; agent prompts 0.
- **Reading 3, "other".** Expected 1: not met.

## What it means, in plain words
1. **Qualcomm's own runtime is not perfectly repeatable on the SM8750 either,** but it varies far less: a few cells, one
   call in five, mostly at 1,400–2,500 tokens. llama.cpp at its default thread count varies in nearly every cell above
   75 tokens.
2. **So "it is only a llama.cpp bug" is now too strong.** What we can say: llama.cpp's NPU backend at its default
   setting varies on nearly everything; Genie (different weights format, different kernels) varies rarely, on long
   prompts. Whether Genie's variation has the same cause is unknown.
3. **The SM8650 picture differs:** Genie there (Llama 3.2 3B, v75) had 0 of 132 cells varying up to 1,900 tokens (M9-S52).
   Different model and chip, so not a direct comparison.
4. **Genie also failed on one long cell every time,** silently (exit 0, no answer).

## Verification
| step | result |
|---|---|
| ran it | 6 passes (incl. smoke), 1,541 calls; Genie 10 failed (one cell), llama.cpp 0 failed; config and request file checked by sha256 on the board |
| self-tests | `tests/test_nd_genie.py` 14 pass (incl. the new library-path test) |
| independent re-derivation | varying Genie cells recounted by grouping the rows by (length, source) and comparing reply strings directly (scratchpad script, not `analyse_lengths`): GA 3, GB 6, identical to the tool (difference 0); the failed cell found the same way |
| mutation check | `--ld-path` / `--adsp-path` test fails when the ADSP path is not passed (registered before the run) |

## Disagreements recorded, not resolved
- **Expected 1; got 3.** Recorded; not re-read.
- **SM8650 Genie 0 / 132 against SM8750 Genie 3–6 / 71.** Model, export and chip differ. Not explained.
- **The always-failing 2,500-token cell.** Not explained (the same text round-tripped exactly through the llama.cpp
  tokenizer; Genie's own tokenizer may differ).
- **Driver error (G's), fixed before GA / GB ran:** the first driver passed `--order A` as one argument, so GA and GB made
  no call; fixed and resumed (TASKS 14:05). GN, LA, LB came from the first driver, GA and GB from the second.

## Blocked / needs a decision
- **For the bug claim and the upstream issue (#10), G + S:** the wording should change from "Qualcomm's runtime is
  repeatable" to "llama.cpp at its default varies on nearly every prompt; Genie varies rarely on long prompts". Whether
  to look into Genie's variation (e.g. more calls per cell, #47 is on hold for this) is S's call.

## What I could not verify
- Why Genie varies (no log-probabilities, one process per call; the variation could come from its own threading or
  from the NPU).
- Why the 2,500-token / source 5 cell never answers.
- Whether the Genie 1B and llama.cpp 1B outputs are comparable beyond repeatability (different weights: W4A16 vs Q4_0).

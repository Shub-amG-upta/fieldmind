# 11.24 hand-off count per model and 11.29 size law (post hoc, laptop only) — report

## Status
DONE (2026-11-23 01:45 laptop clock). Post hoc analysis of finished runs, no board calls: the M9-S46 model sweep (6 models × both
boards, 20 agent prompts × 5, default threads), M9-S135's D arms (Llama 3.2 3B, SM8650) and M9-S141's D arms (Llama 3.1 8B,
SM8750). Code `bench/nd_handoff.py` + `bench/nd_handoff_solver.c` (llama.cpp's own host-side HMX solver, `htp/matmul-ops.h`,
compiled unchanged; the header is identical at 99b95488c and in `pin-wqonce`). Synthetic plant data.

## Question
Does the race hazard follow the number of HMX hand-offs per call (11.24), and how does it scale with model size (11.29)? A
hand-off = one weight chunk of one HMX matmul in one micro-batch (DMA fills a raw buffer that HVX workers dequantize; HMX fills an
output buffer that HVX workers copy out). Per call: m-blocks × n-chunks from the solver, summed over the prompt's micro-batches
(512 rows, then the rest; every `nd hmxsel` line shows rows=512), layers and the seven weight matrices; prompt length per call
from the lane log.

## Results
Clean share = default calls equal to the race-free answer. **mode**: the prompt's modal default record seen ≥ 2 times (the sweep has
no HMX-only fix arm); **fix**: the HMX-cap arm's record (M9-S135 C, M9-S141 F).

| board | model | params | hand-offs / call | weight elements dequantized / call | clean share |
|---|---|---|---|---|---|
| 8 Gen 3 (4 thr) | Qwen3-0.6B | 0.75 B | 1,036 | 0.9 G | 1.000 (mode) |
| | Llama-3.2-1B | 1.24 B | 2,821 | 2.5 G | 1.000 (mode) |
| | Qwen2.5-1.5B | 1.54 B | 3,777 | 3.4 G | 1.000 (mode) |
| | SmolLM2-1.7B | 1.71 B | 4,963 | 4.4 G | 0.980 (mode) |
| | gemma-2-2b | 2.61 B | 5,572 | 5.2 G | 0.837 (mode) |
| | Qwen2.5-3B | 3.09 B | 9,266 | 8.0 G | ≥ 0.337 (mode) |
| | Llama-3.2-3B | 3.21 B | 8,176 | 7.0 G | 0.173 (fix, 34 / 196) |
| 8 Elite (6 thr) | Qwen3-0.6B | 0.75 B | 1,036 | 0.9 G | 1.000 (mode) |
| | Llama-3.2-1B | 1.24 B | 2,821 | 2.5 G | 0.939 (mode) |
| | Qwen2.5-1.5B | 1.54 B | 3,774 | 3.4 G | 0.854 (mode) |
| | SmolLM2-1.7B | 1.71 B | 4,963 | 4.4 G | 0.449 (mode) |
| | gemma-2-2b | 2.61 B | 5,572 | 5.2 G | 0.633 (mode) |
| | Qwen2.5-3B | 3.09 B | 9,259 | 8.0 G | ≥ 0.484 (mode) |
| | Llama-3.1-8B | 8.03 B (cited) | 30,336 | 27.1 G | 0.000 (fix, 0 / 156) |

Spearman rank correlation with "less clean": 8 Gen 3 — parameters 0.964, hand-offs 0.927, weight elements 0.927; 8 Elite — 0.893
for all three.

## What it means, in plain words
1. **Bigger models are hit more, on both chips** (11.29): from never (0.6B) to every call (8B), with one exception on the 8 Elite
   (SmolLM2-1.7B below gemma-2-2b).
2. **The hand-off count follows the hazard in rank (11.24), but so do parameters and weight streamed**: across these models all three
   grow together, so this data cannot say which one sets it. The smallest model's immunity (0.6B, 1,036 hand-offs per call, clean
   on both chips) fits all three.
3. **A constant risk per hand-off is rejected:** −ln(clean) / hand-offs rises from about 0.004 per 1,000 (SmolLM2, 8 Gen 3) to
   0.21 per 1,000 (Llama 3B, 8 Gen 3), about 50×. Bigger hand-offs, or more of them at once, are much riskier per hand-off.
4. **Llama 3B vs Qwen2.5-3B (8 Gen 3):** Llama has fewer hand-offs (8,176 vs 9,266) and is hit harder (0.17 vs ≥ 0.34), so the count
   alone does not order every pair.
5. **A test that would separate them** (proposed, not registered): one model at a different micro-batch size (`-ub`), which changes
   hand-offs per call without changing the model.

## Verification
| step | result |
|---|---|
| ran it | `python -m bench.nd_handoff <src>` and `extra()`: table above |
| self-tests | `tests/test_nd_handoff.py` 4 passed |
| independent re-derivation | Qwen3-0.6B hand-offs per call (8 Gen 3) rebuilt in zsh / awk from the solver binary and the lane log, without the Python code: 103,600 / 100 calls = **1,036.0 vs 1,036**, relative difference 0 |
| mutation check | `UBATCH` 512 → 256: **first not caught** (the counts coincide for the first test's shapes); added the 512 + 188 split test, now caught. Restored, `__pycache__` cleared, 4 pass |
| reference check | the mode method against the fix method on M9-S135's D arms: 2 / 98 vs 15 / 98 and 8 / 98 vs 19 / 98 — **the mode method undercounts when clean calls are rare**; high clean shares agree (A arms 23 vs 31, 19 vs 29: still low) |

## Disagreements recorded, not resolved
- **The sweep's fixed arm (T, fewer threads for every op) is not the race-free answer:** Qwen3-0.6B never varies, yet 0 / 98 of its
  default calls equal T's record. Changing the thread count of the HVX ops changes their arithmetic. So T cannot serve as the reference;
  only an HMX-only fix (C / F) can. Recorded; earlier reports that compare D and T records are unaffected (they count variation
  within an arm).
- The mode-based clean shares are lower bounds when clean calls are rare (Qwen2.5-3B on both chips, SmolLM2 on the 8 Elite), so the
  per-hand-off hazard in item 3 is overstated for those models; the rank order of the fix-referenced points is unaffected.

## What I could not verify
- The 8B's shapes are cited from Llama-3.1-8B-Instruct's config.json (hidden 4096, intermediate 14336, 32 layers, 8 KV heads × 128),
  not read from our GGUF (not on this laptop); its parameter count (8.03 B) is cited too.
- The solver is run with Q4_0 weights and 8 MB VTCM (both boards' `hwinfo` lines); the output head (one row) and attention's own
  products are not counted.
- Which op issues the partial-thread tasks that the work-queue candidate (M9-S152) needs is not addressed here.

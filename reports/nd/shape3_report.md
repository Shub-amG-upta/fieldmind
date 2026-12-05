# Task #3 / a shape predictor of the safe HVX thread count (part 1: after-the-fact comparison): report

## Status
PARTIAL. Part 1 (this report): a parameter-free predictor built from the pinned code, and an **after-the-fact**
comparison with the four known thread curves. Part 2: a prospective test with prompt lengths chosen from the
predictor, fixed before any run (Shubham's decision 2026-11-15 ~15:45; `reports/nd/shape3_prereg.md`, to come).

Laptop only. No board time, no plant data, no energy figures. Tool: `bench/nd_shape.py` and `bench/nd_shape_probe.c`
(`4521d53`). Data: `results/nd/shape3/`.

## What the predictor is
- **Hypothesis C11** (`paper_nd/FINDINGS_MAP.md`): the safe thread count depends on how the output copy is split
  between threads, which depends on matrix shapes.
- **The race (C9, C10):** an HMX job is marked done before HMX has stored its last output tiles. HVX threads then copy
  the chunk out of VTCM.
- **Read from the pinned source (99b95488c), nothing fitted:**
  1. **Chunks.** `htp_mm_hmx_solve_2d_params`, compiled unchanged on the laptop. With the same 8 MB VTCM on both boards
     (lane logs), the chunks depend only on the matrix shape and the batch's row count, **not on the thread count**,
     and so not on the chip.
  2. **HMX store order.** Row tiles outer, column tiles inner (`core_dot_chunk_fp16`). So the last tile stored is the
     bottom-right one.
  3. **Copy split** (`transfer_output_chunk_threaded`): 32-column blocks per thread when there are at least as many
     blocks as threads, otherwise rows.
  4. **Copy order.** Row pairs outer, the thread's own blocks inner.
- **Lead** of one copy = the number of reads the thread holding the last-stored tile makes before it reads that tile.
  Per prompt and thread count, the prediction is the minimum lead over every HMX copy of the prompt's prefill:
  - prompt lengths from the lane logs (`task.n_tokens`), batches of 512;
  - the 7 block matrices of each model, read from the GGUF files.
- **Smaller lead = predicted riskier.** The direction comes from the mechanism.

## Verification
| step | result |
|---|---|
| ran it | `nd_shape table` on 20 prompts × 2 models × 1–6 threads (`results/nd/shape3/leads.json`) |
| self-tests | `tests/test_nd_shape.py`: 292 passed; the solver test runs against the compiled pinned header |
| independent re-derivation | (a) the lead formula against a brute-force walk of the copy loops, on 288 (rows, cols, threads) cases: 0 differences. (b) By hand: Llama at 4 threads, the limiting copy is `ffn_down`'s 64-row remainder chunk of the first 512-row batch (512 = 224 + 224 + 64), 96 columns = 3 blocks < 4 threads, so rows are split 16 per thread; the last row tile starts at row 32, the start of thread 2's range. Lead = 0 × 3 + (3 − 1) = 2; the tool gives 2. Relative difference 0 |
| mutation check | 6 of 6 caught: last-thread share; row split not aligned to 2; within-row offset dropped; `>` for `>=` in the split condition; `HTP_MM_HMX_MIN_NROWS` 4 → 0; minimum replaced by maximum |

## Results: predicted lead, median over the 20 prompts (minimum in brackets where it differs)
| threads | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Llama 3.2 3B | 50 | 33 | 16 | 2 | 8 (3) | 5 |
| Qwen3 1.7B | 323 (48) | 161 (17) | 137 (6) | 80 (0) | 3 (0) | 3 |

**Known safe counts** (FINDINGS_MAP C2): Llama 1 on the SM8650, 3 on the SM8750 (4 borderline, 96 / 100%); Qwen3 3 on
the SM8650 (post hoc), 4 on the SM8750.

## After-the-fact comparison (NOT a pre-registered test)
The four safe counts were known before the predictor was built. Once the table existed, this comparison could be seen,
so nothing below is a confirmation.
- **SM8750: roughly consistent.**
  - **What fits:** one threshold between 8 and 16 (median leads) separates safe from varying for both models, and the
    predictor ranks Qwen3 above Llama.
  - **Misses:**
    - Llama at 4 threads has lead 2, below Llama at 5 (8), yet 4 threads was 96 / 100% and 5 was 67 / 57%;
    - by the minimum over prompts, two Qwen3 prompts have lead 0 at 4 threads, yet that arm was 100% identical.
- **SM8650: inconsistent.** Llama varies at 2 threads (lead 33), so a single threshold must be above 33. Qwen3 is safe
  at 3 (lead 137) and varies at 4 (lead 80), so it must lie in (80, 137]. No threshold fits both models.
- **The leads are not monotone in the thread count** (Llama: 2 at 4 threads, 8 at 5). The curves are (C2: adding a
  thread never helps).

**Plain reading:** the copy geometry alone accounts for part of the SM8750 pattern, not for the SM8650's. That fits
C4 (on v75 the carrier is mostly fused attention, which this predictor does not model), but that is a fit after the
fact, not a test.

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| more threads → smaller lead | decreasing in N | decreasing from 1 to 4; not monotone after 4 (Llama 2 → 8 → 5) | partly FAIL (the predictor itself) |
| Qwen3 tolerates more threads than Llama on the same chip | Qwen3 lead > Llama lead | true at 1–4 threads (median); false at 5–6 | post hoc |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| `TILE` | 32 | CITED: `HTP_MM_HMX_TILE_N_COLS/ROWS`, matmul-ops.h | – | every lead |
| `MIN_NROWS` | 4 | CITED: `HTP_MM_HMX_MIN_NROWS` | – | which batches use HMX |
| `VTCM_BYTES` | 8 MiB | CITED: both boards' lane logs, `hwinfo ... vtcm 8 MB` | – | chunk sizes |
| `UBATCH` | 512 | CITED: lane logs `n_ubatch = 512` | – | batch rows |
| shapes, types | 7 matrices per block | DERIVED: GGUF tensor shapes; Q4_0 per the lane log's tensor counts | – | chunk sizes |

No ASSUMED constant. The lead has no timing constant; a threshold on it would be one per chip, and none is fitted here.

## Numbers that changed
None (new work).

## Disagreements recorded, not resolved
- **The predictor against the curves:** the misses listed above. They are not resolved by adjusting the predictor.
- **What the misses suggest, untested:** timing, not geometry alone (how long HMX takes to store after "done" against
  how fast the copy reads), and fused attention on v75. The 30–100 µs window from the wait sweep (M9-21) has not been
  used.

## Blocked / needs a decision
- **Part 2 needs SM8750 time and Gagan's OK** (about 3 h). It runs on the SM8750 because there the multiply copy carries
  the variation (C4).

## What I could not verify
- **That the tiles left unstored at "done" are the last ones in loop order.** HMX could retire stores in another order.
- **That copy time is proportional to reads.** Memory stalls are not modelled.
- **Fused attention's own copy,** which is not modelled.
- **The Qwen3 Q4_0 file itself.** Its shapes were read from the Q8_0 twin (same architecture) and its types from the
  lane log.

## Part 2 result: the prospective test (scored 2026-11-15 ~21:45 by `reports/nd/shape3_prereg.md`; nothing re-run)
Run by G on the SM8750 (`1d9c8f40`), 20:36–21:04, with S's driver unchanged (`0d9b186`).
- **Validity:** every lane log reads `hwinfo: threads 5` with 29/29 layers offloaded. `prepare`'s token counts equal the
  chat endpoint's (722, 733, 726, 737). 280 + 280 calls, 0 failed.

| pass | lengths below 0.99 bit-identical | **tau-b (predicted lead, share)** | tau-b (length, share) |
|---|---|---|---|
| SA | 6 of 14 | **+0.150** | +0.357 |
| SB | 10 of 14 | **+0.012** | +0.451 |

**Reading: "undetermined".**
- Informative: at least 3 lengths below 0.99 in each pass.
- Not "supported": +0.40 was needed in both passes.
- Not "contradicted": tau is not ≤ 0.

**As registered, said plainly:** prompt length tracks the bit-identical share more strongly than the predicted lead
does, in both passes (longer prompts in 75–215 tokens were more often identical).

**What it means:**
- **The shape predictor does not predict which prompt lengths vary.** Its lead barely correlates with the outcome
  (+0.15, +0.01).
- **The copy geometry alone is not the mechanism's controlling variable.** This agrees with part 1 (rough at best on
  the SM8750, inconsistent on the SM8650).
- **Per-length shares are noisy.** The two passes disagree at several lengths (85 tokens: 1.0 in SA, 0.0 in SB;
  196: 1.0 and 0.75), with 4 sources × 5 reps per length. A weak effect could hide under that noise. The test is not
  powered to see one.

**Independent re-derivation:** the per-length share recomputed from the raw rows by a separate walk (not
`bench.nd_probs`), at lengths 135 / 196 / 85:
- SA 0.0 / 1.0 / 1.0;
- SB 0.0 / 0.75 / 0.0.

Equal to the analyser's, relative difference 0.

## Status of #3
**DONE: the parameter-free shape model is not supported.**
- Part 1 (after the fact): rough on the SM8750, inconsistent on the SM8650.
- Part 2 (prospective): undetermined, with the predictor's correlation near zero.
- The safe thread count is better found by measuring it, as G's load-time tuner (M9-35) does, than by predicting it
  from shapes.

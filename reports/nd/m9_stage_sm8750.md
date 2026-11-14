# nd module 9, amendment M9-17 / which multithreaded HVX stage of the HMX matrix multiply carries it: report

## Status
DONE. Amendment M9-17 (`reports/nd/m9_cause_prereg.md`, committed `5bd65b4` before any build or run; driver `053d819`,
made to wait for M9-18 and the fuel-gauge run).
- **When:** 2026-11-14, 13:49–15:33 laptop time.
- **Board:** SM8750 `1d9c8f40`.

Synthetic plant data; only model calls run on the board; no energy figures. Data: `results/nd/m9_stage_sm8750/`.

## The builds and their checks
Each build is 99b95488c plus one line, `n_threads = 1;`, at the top of one stage function in `htp/matmul-ops.c`. Every other
operation keeps 6 HVX threads.

| arm | stage on one thread | commit | pushed |
|---|---|---|---|
| S-act | activation staging (`transfer_activation_chunk_threaded`) | b843b3b57 | 26 files equal by sha256 |
| S-deq | weight dequantisation (`dequantize_tiled_weight_chunk_to_fp16_tiles`) | 04ba154d5 | 26 files equal by sha256 |
| S-out | output copy out of VTCM, fp16 → fp32 (`transfer_output_chunk_threaded`) | f4532b96c | 26 files equal by sha256 |

- **Every lane log** shows the arm's own build hash and `hvx 6, hmx 1`.
- **Builds:** `bench/nd_build_m3.sh`, the pinned image (digest `c012b817…`), 134 files each.

## Results
Llama 3.2 3B Q4_0, NPU lane, 20 agent prompts × 5 calls per arm. Order (palindromic): A_act, A_deq, A_out, B0, B_out,
B_deq, B_act.

| arm | bit-identical, primary (first 2 calls set aside) | all calls | prompts with any variation | reply pairs differing | failed ("@") | median call | °C before → after |
|---|---|---|---|---|---|---|---|
| A_act | 0.79% | 0.79% | 20 / 20 | 11 / 180 | 3 | 2.34 s | 34.2 → 83.4 |
| A_deq | 11.0% | 11.0% | 18 / 20 | 4 / 192 | 0 | 2.42 s | 35.3 → 84.9 |
| **A_out** | **100%** | 100% | **0 / 20** | **0 / 168** | 6 | 2.32 s | 35.7 → 83.4 |
| **B0 (pinned)** | 20.7% | 20.7% | 17 / 20 | 16 / 172 | 5 | 2.28 s | 35.7 → 82.2 |
| **B_out** | **93.8%** | 93.8% | **1 / 20** | **0 / 180** | 3 | 2.35 s | 33.8 → 84.5 |
| B_deq | 7.6% | 7.6% | 19 / 20 | 22 / 192 | 0 | 2.43 s | 35.7 → 85.7 |
| B_act | 12.0% | 12.0% | 18 / 20 | 16 / 108 | 23 | 2.34 s | 36.1 → 83.8 |

- **Failed calls:** all are the "@" token (id 31) that the grammar rejects (HTTP 500), seen before at 6 threads. B_act had
  23, in bursts.
- **B_out's one varying prompt:** prompt 15, a single call (pass 3) out of its 5. It has the same 42 tokens and the same
  reply as the other passes. Every probability is shifted slightly (median |Δ log-probability| 0.003, largest 0.043):
  the ordinary jitter, not a badly-wrong call.

## Pre-registered reading
**"Partial".**
- **Why not "Stage out carries it":** that needs both S-out arms ≥ 0.99. A_out is 1.0, but B_out is 0.938.
- **Why not "No single HVX stage":** that needs every stage arm < 0.95. A_out is 1.0.
- **Every S-act and S-deq arm is < 0.95, and B0 is < 0.95,** so the run is informative.
- **Expected (a guess):** "No single HVX stage". **Wrong.**

## Post hoc, labelled
**The output copy stands out from every other arm:**
- **With the output copy on one thread:** 1 prompt of 40 varied, over both arms, and no reply pair differed (0 of 348).
- **With either other stage on one thread, or the pinned build:** 17–20 of 20 prompts varied in every arm, and 4–22 reply
  pairs differed per arm.
- **Cost:** S-out calls take 2.32 / 2.35 s, against 2.28 s for the pinned build.

## What it means, in plain words
1. **Most of the run-to-run variation enters when the HVX threads copy HMX's results out of VTCM.** With only that copy on
   one thread and everything else on 6, one arm was fully bit-identical and the other had a single slightly-off call in
   98.
2. **The other two multithreaded stages don't matter:** activation staging and weight dequantisation on one thread change
   nothing (0.8–12%, the same as the pinned build).
3. **A nearly free, nearly complete fix:** S-out costs about 2% in call time (2.32–2.35 s against 2.28 s). The alternative,
   3 threads everywhere (M9-8), costs 1.1×.
4. **Not complete:** about 1 call in 100 still jitters. Either a second, rarer source exists, or the same race happens
   much less often.
5. **The "@" garbage bursts continue with every build** (0–23 per arm), so they are not caused by the output copy's
   threading. They look like a separate fault.
6. **Where to look next:**
   - **the hand-off from HMX to the copy:** whether HMX's results (written asynchronously with `HMX_STORE_AFTER`) are
     always complete when the 6 threads start reading them;
   - **or the copy itself:** the column-chunked and row-chunked paths split the work by thread count.

   **The hash test (M9-19, next) measures this directly.**

## Verification
| step | result |
|---|---|
| ran it | 7 arms, 700 calls, 40 failed ("@"); every lane log shows the arm's build and `hvx 6` |
| self-tests | `bench.nd_probs` unchanged; the patches change only the NPU library |
| independent re-derivation | the shares were recomputed with a second implementation (a position counts only if every kept call agrees on it): equal for A_out, B0 and B_out (1.0, 0.2067, 0.9382); for A_act, A_deq, B_deq and B_act 0.0000 / 0.1038 / 0.0706 / 0.1166, against the analyser's 0.0079 / 0.1098 / 0.0756 / 0.1199 (absolute differences of 0.003–0.008). The gap is recorded below. No reading changes |
| mutation check | not applicable to the run (one-line patches; presence checked by build hash in each lane log) |

## Direction checks
| claim | expected if the hypothesis were right | measured | |
|---|---|---|---|
| a stage on one thread makes the default repeatable | both arms of that stage ≥ 0.99 | out 1.0 / 0.938; deq 0.11 / 0.08; act 0.008 / 0.12 | out nearly; the others no |

## Disagreements recorded, not resolved
- **B_out 93.8% against A_out 100%:** one call. A rate of 1 in 98 is consistent with chance in both arms, but no claim of
  "complete" is made.
- **B0 at 20.7%** is above the earlier spread of the default (0–12%). It is still well below 0.95.
- **The second share implementation differs by 0.003–0.008 on the 4 varying arms:** unexplained. It is probably a
  difference in which positions the two implementations count. No reading depends on it.

## Blocked / needs a decision
- **Whether to treat S-out as "the fix" in the paper** before the hash test, or to wait for M9-19's localisation. My
  advice: wait, as M9-19 runs today.

## What I could not verify
- **Whether the residual call is the same mechanism at a lower rate, or a different source.**
- **Why the "@" bursts happen** (23 in B_act, 0 in the S-deq arms). They don't follow the stage.

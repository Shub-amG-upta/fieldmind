# Task #11: does setup explain the reading-speed contradiction with arXiv 2605.27435? Pre-registration

**Fixed 2026-11-15 about 00:20 by commit, BEFORE any run.** Shubham's side, `paper_nd/TASKS.md` #11. Plant data
synthetic; no energy.

**The contradiction.**
- **The paper:** Li, Qi and Chen, "When NPUs Are Not Always Faster", arXiv 2605.27435. Snapdragon 8 Gen 3 (Hexagon
  v75), llama.cpp, Llama 3.2 3B among others. The CPU reads prompts **1.27–1.62× faster** than the NPU.
- **Our SM8650** (the same chip): the NPU lane reads about **8× faster** than the CPU lane (972 against 124 tok/s,
  `reports/sched_fix.md` on `bc-build`).
- **Differences found in their text** (`reports/paperB_prep.md` item 8):
  - llama.cpp b7588 against our b11371;
  - fused attention not supported on their NPU (it falls back to the CPU);
  - batch 128 against our default.

**Arms.**
- **Board:** SM8650 `ab8f6592`, pinned build 99b95488c, `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`.
- **Lanes:** the NPU lane (default HVX threads) and the CPU lane (6 threads), as `bench.board` starts them.
- **Settings:**
  - **D:** our default;
  - **B:** `-b 128 -ub 128`;
  - **F:** `-fa off`;
  - **BF:** both (the paper's).
- **Order per lane:** D, B, F, BF, BF, F, B, D (two passes of each setting).
- **Calls:** `reports/data/nd_m9_first20.json`, 20 prompts × 2 reps per arm, `max_tokens` 1, no prompt cache.
- **Cooling:** ≤ 35.1 °C and ≥ 120 s between arms.
- **Driver:** `results/nd/run_speed_sm8650.sh`.
- **Tool:** `bench/nd_speed.py` (tests `tests/test_nd_speed.py`: 5 pass; mutations caught 6 of 6).

**Measure:** the server's own reading rate per call (`timings.prompt_n / prompt_ms`). The median over both passes per
lane and setting, and the NPU / CPU ratio of the medians.

**Reading (primary), on the ratio under D and under BF:**
1. **"Setup explains the contradiction":** BF ratio ≤ 1.0 (the CPU reads at least as fast) **and** D ratio ≥ 2.0.
2. **"Setup explains part of it":** otherwise, BF ratio ≤ half the D ratio.
3. **"Setup does not explain it":** otherwise.

  The B and F ratios are reported to show which setting carries any change.

**Expected (a guess):** 2. A small batch splits each prompt into many NPU dispatches; `-fa off` in our build does not
move attention to the CPU (see limits), so it should change little.

**Limits, stated now:**
- **The llama.cpp version is not tested** (b7588 is not built).
- **`-fa off` here is not the paper's condition.** Their fused attention fell back to the CPU; ours with `-fa off`
  uses the unfused path, which may still run on the NPU. The CPU-attention part is therefore only partly reproduced.
- One prompt set (median about 750 tokens; the paper's about 1,281).
- One model and one quantization.
- Default HVX threads on the NPU, as in the paper.

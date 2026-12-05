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

## Result (SM8650 `ab8f6592`, 2026-11-15 07:40–09:49 laptop time; scored by `bench.nd_speed analyse`)
640 of 640 calls answered (20 prompts × 2 reps × 2 passes × 4 settings × 2 lanes). Every NPU arm's lane log shows
29/29 layers offloaded and an HTP0 model buffer of 1,911.90 MiB; every CPU arm 0/29. Cooling ≤ 35.1 °C before each arm;
the temperature logged right after each lane start was 38.7–43.0 °C.

| setting | NPU median tok/s | CPU median tok/s | NPU / CPU |
|---|---|---|---|
| D (our default) | 935.4 | 103.2 | **9.06** |
| B (`-b 128 -ub 128`) | 739.7 | 102.5 | 7.22 |
| F (`-fa off`) | 323.7 | 92.5 | 3.50 |
| BF (the paper's) | 314.0 | 95.6 | **3.29** |

**Reading: "setup explains part of it"** (rule 2: BF 3.29 ≤ half of D, 4.53; rule 1 not met because BF > 1.0). Under
the paper's two settings the NPU's lead shrinks from 9.1× to 3.3×, but the NPU still reads faster. The CPU never reads
faster than the NPU here, so the paper's 1.27–1.62× CPU lead is **not reproduced** and the rest of the gap stays
unexplained (the untested llama.cpp version b7588 and their CPU-attention fallback are the known untested
differences, see Limits; neither is shown to be the cause).

**The guess was wrong about which setting matters.** It said `-fa off` "should change little". Instead `-fa off`
alone carries most of the change (NPU 935 → 324 tok/s, ratio 9.06 → 3.50); batch 128 alone moves it less
(9.06 → 7.22); together 3.29. The CPU slows a little with `-fa off` too (103 → 92).

**Checks.**
- A second route: the pooled rate (all tokens / all reading time per lane and setting, not the median of per-call
  rates) gives ratios D 8.85, B 7.01, F 3.45, BF 3.20, within 3% of the medians. The same reading.
- The two passes of each arm agree within 1.5% (for example NPU D 930.5 / 943.0, CPU BF 95.6 / 95.6).

**Limits** as stated above: one prompt set (median about 750 tokens), one model, one quantization; no energy.
Data: `results/nd/speed_sm8650/` (rows, lane logs, start records, `summary.json`, `run.log`).

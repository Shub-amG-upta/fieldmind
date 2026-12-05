# m1c_phone — A4, second device: an iQOO phone with the Snapdragon 8s Gen 4 (SM8735)

Human OK for A4 on 2026-11-09 ("yes"); the phone was connected 2026-11-11. Only `/data/local/tmp/nd_a4/` on the phone was
used. All prompts come from synthetic plant data (`reports/data/nd_requests.json`). No energy figures.

| field | value |
|---|---|
| device | iQOO I2405, `ro.soc.model` SM8735, platform `sun`, Android 16 (SDK 36), 8 cores (1 × 3.21 GHz, 3 × 3.01, 2 × 2.80, 2 × 2.02 GHz), 11 GB RAM; adb serial `10BF5N0RZK000ZA` |
| NPU | llama.cpp loads **`libggml-htp-v73.so`**: Hexagon **v73** (the board is v75). hwinfo: threads 4, hvx 4, hmx 1, vtcm 8 MB. Warning at start: "forcing ndev to 1 for SoCs archs lower than v75" |
| build | my Docker rebuild of the pinned commit (`results/nd/m3_builds/pin-99b95488c`): byte-identical to the board package in every inference library; phone `sha256sum` = manifest for all 134 files; `--version` build 11371, commit 99b95488c |
| model | `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf` copied from the board; sha256 `5aa3ece5…` on the laptop and on the phone |
| lane flags | as the board's lanes: `-c 4096 -np 1 -fit off --cache-ram 0 -lv 4`; NPU `--device HTP0 -ngl 99`, CPU `--device none -ngl 0 -t 6`; ports 8090 / 8091 |
| NPU confirmation | 29/29 layers offloaded incl. output layer, HTP0 model buffer 1,911.90 MiB (same as the board) |

## What happened
1. **NPU session s1, 14:36–14:50:** 217 calls ok (passes 0–1 and 17 calls of pass 2). Then the client stopped: the phone's
   USB link reset and its debugging authorization was dropped (adb `unauthorized`, new transport id). Kept as
   `npu_s1.jsonl`, partial.
2. **Every NPU reply was the same:** `{"r":[[1,[]]],"sep":null,"n":[1],"x":[1]}` for all 100 different prompts (pass 0).
   Its "0 differing pairs" therefore says nothing about determinism.
3. **CPU pilot, 10 prompts** (`pilot10_cpu.jsonl`, about 15:10): normal replies, 8 distinct over 10 prompts; 6 / 10 identical to the
   board's CPU replies (m1 s4). The model file and build are fine on this phone.
4. **NPU pilot with token probabilities, the same 10 prompts** (`pilot10_npu_probs.jsonl`):
   - the chosen tokens sit at log-probability −14 to −2 (median −7.18 over all tokens); on the board the median is −0.157;
   - requests 0, 1 and 2 give near-identical numbers (first 4 tokens −14.25 / −6.8 / −2.8 / −14.7), so the output does not
     depend on the prompt. The raw top token at position 0 is id 121026 at −7.28, a near-flat distribution.

   **The phone's NPU computation is broken for this model and build,** while it reports every layer on the NPU. The grammar
   hides it by forcing valid-looking JSON.

## Observation, not tested
The board's rare far-off calls (m4: 1.0–1.4% of NPU calls) had first-token log-probabilities of −13.49 and −14.45. The phone's
is −14.25 on every call. They may be the same failure, rare on v75 and constant on v73. Nothing here tests that.

## Not done
- A4's planned repeat test (NPU and CPU, 2 sessions each) is not meaningful on this phone's NPU as it stands. A CPU-lane repeat
  test on the phone is possible (about 10.4 s per call: 500 calls ≈ 87 min per session).
- Whether a newer llama.cpp (for example the fix build) works on v73: not tested.

## The fix build on the phone (2026-11-11 about 15:25)
`results/nd/m3_builds/fix-c479922` (build 11458, commit c479922ac), pushed to `/data/local/tmp/nd_a4/fix-c479922`, phone
sha256 = manifest for all 134 files. Same 10 prompts with token probabilities (`pilot10_npu_probs_fix.jsonl`): **the same
broken output**, one identical reply for all 10, chosen-token median −7.179 (pinned: −7.18), first tokens −14.25 / −6.81 / −2.76.
#30067 does not change it, as expected for a change to copy kernels. Next: current upstream (adde94c, 830 commits after the fix,
including Hexagon changes such as #31744 "improve repacking/tiling robustness").

## Current upstream on the phone (2026-11-11 about 19:10)
llama.cpp `adde94c` (build 12288, 2026-11-11, 830 commits after the fix), built in Docker with toolchain
`arm64-android:v0.8` (digest `e39e5e9c0957550a92c0de756b7556d81196c7c7f7328ed80de252bfb4878adf`, Hexagon SDK 6.7.0.0), as
upstream's README requires for this commit; 141 files, phone sha256 = manifest; it loads `libggml-htp-v73.so`, 29/29 layers
offloaded, HTP0 buffer 1,911.90 MiB. Same 10 prompts (`pilot10_npu_probs_master.jsonl`): **still broken**, one identical reply
for all 10, chosen-token median −7.175, first tokens −14.25 / −6.81 / −2.76.

**Summary: in every llama.cpp version tested (the pinned b11371, the fix c479922 / b11458, and today's upstream b12288), the
phone's v73 NPU path returns an output that does not depend on the prompt for this model, while reporting full offload. The phone's
CPU answers correctly.** Not tested: other models on the phone's NPU, and whether a specific operation is at fault.

## The other three models on the phone's NPU (pinned build, 2026-11-11 about 19:20)
Models copied from the board (sha256 = `bench.board.CANDIDATES` on the laptop and on the phone). Each lane log shows
`libggml-htp-v73.so` and full offload (Qwen3 29/29, gemma 27/27, Qwen2.5 25/25). Same 10 prompts with token probabilities.

| model | distinct replies over 10 prompts (board NPU, m1b s1) | equal to the board NPU's reply | median chosen-token log-prob |
|---|---|---|---|
| Llama-3.2-3B (above) | 1 | – | −7.18 |
| Qwen3-1.7B | 3 (8) | 0 / 10 | −6.61 |
| gemma-3-1b-it-qat | 5 (5) | 0 / 10 | −17.66 |
| Qwen2.5-0.5B-Instruct | 1 (7) | 0 / 10 | −7.89 |

**Every model gives output the model itself rates as near-impossible** (healthy runs sit near 0; the board's Llama median is
−0.16). No reply equals the board's. gemma's replies vary between prompts but at about −17 nats, so the grammar shapes noise.
On this phone the llama.cpp NPU path is broken for all four models, while the CPU lane answers correctly (Llama checked).
Not tested: which operation is wrong.

## Why the phone's NPU gives nonsense: diagnosis (2026-11-11 about 19:40)
llama.cpp's own operation test (`bin/test-backend-ops test -b HTP0`, pinned build) on the phone:
- The full run (`test_backend_ops_HTP0_pinned.txt`): 13 small GELU_MUL failures (error about 2e-4, op not used by Llama), then an abort
  ("HTP0 dspcall : dsp-rsp NO-SUPPORT"). Start-up log: "Hexagon Arch version v73, DMA64 disabled".
- Op by op (`test_backend_ops_HTP0_by_op.txt`): GET_ROWS, RMS_NORM, MUL, ROPE, SOFT_MAX, CPY, CONT, SET_ROWS, SCALE: 0 failures.
  **MUL_MAT: 103 failures with error = inf; FLASH_ATTN_EXT: 1,875 failures with error = inf.** ADD: 3 tiny rounding failures.
- MUL_MAT by shape (`test_backend_ops_HTP0_MUL_MAT.txt`): **every single-token case (n = 1) passes, for every weight type**; the
  failures are multi-token cases (n > 1), for nearly every quantised type, including q4_0 (11 failures).

A model reads the prompt many tokens at a time (n > 1) and writes the answer one token at a time (n = 1). Hypothesis: the
prompt is computed wrongly, the KV cache fills with inf / NaN, and the answer is written from garbage, so it no longer depends
on the prompt.

**Direct test, same 10 prompts, Llama 3B on the phone NPU with `-ub 1 -fa off`** (prompt read one token at a time, flash
attention off; `pilot10_npu_probs_ub1_faoff.jsonl`): 10 distinct replies, chosen-token median −0.158 (board NPU −0.157),
7 / 10 identical to the board's NPU replies and 7 / 10 to the board's CPU replies. **The phone's NPU gives normal answers.**
Confirmed: the fault is in llama.cpp's multi-token NPU path on v73 (matrix multiply with n > 1, and possibly flash attention).
`-ub 1` and `-fa off` were not separated (both changed at once). Prompt reading one token at a time is much slower.

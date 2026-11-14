<!-- DRAFT for a llama.cpp GitHub issue (task #10). Not posted. Gagan decides when and whether to file it.
     Fill the "Fix" section after M9-24 (poll fix) is read. Keep every number traceable to reports/nd/. -->

# Hexagon backend: run-to-run nondeterministic output at temperature 0, traced to the HVX output copy reading HMX results before the HMX job has finished

## Summary
- **The symptom:** with `--device HTP0`, the same request at temperature 0 gives different log-probabilities, and
  sometimes different replies, from call to call. At the default HVX thread count, about 0–21% of identical-prefix token
  positions are bit-identical across 5 repeat calls (Llama 3.2 3B Q4_0, 20 prompts).
- **The cause:** the multithreaded HVX copy of the HMX matrix multiply's output (`transfer_output_chunk_threaded`) starts
  reading VTCM before HMX has finished writing it.
- **How it was found:** forcing only that copy to one thread, or delaying it by 100 µs, makes calls bit-identical.
  Changing how the copy splits its work does not.
- **Where:** reproduced on SM8750 (v79) and SM8650 (v75), at the pinned commit 99b95488c and on master adde94c11.

## Environment
| | |
|---|---|
| boards | Snapdragon SM8750 (Hexagon v79, 6 HVX threads, 1 HMX) and SM8650 (v75, 4 HVX threads, 1 HMX), Qualcomm dev kits |
| llama.cpp | 99b95488c (b11371), built with the `arm64-android-snapdragon-release` preset in `ghcr.io/snapdragon-toolchain/arm64-android` (digest `c012b817…`); also master adde94c11 |
| model | Llama 3.2 3B Instruct, Q4_0 (token embedding and output Q8_0); also Qwen3 1.7B Q4_0 |
| server | `llama-server -c 4096 -np 1 --device HTP0 -ngl 99 -fit off --cache-ram 0`; temperature 0, seed 0, `cache_prompt: false`, logprobs on |

## Reproduce
Send the same chat request (prompt about 700 tokens) 5 times. Compare the returned token log-probabilities bit for bit.
- **Default HVX threads:** most prompts give more than one sequence.
- **`GGML_HEXAGON_NHVX=1`:** all identical.

## Evidence (each step pre-registered before it ran; 20 prompts × 5 calls per arm unless noted)
| test | result |
|---|---|
| HVX thread count 1…6 (v79), 1…4 (v75), two passes each | repeatable up to 3–4 threads on v79 and 1 on v75 (Llama); never better with more threads |
| `MM_SELECT=1` (matrix multiply off HMX), v79 | 100% bit-identical |
| `syncht` at every HVX↔HMX hand-off (4 points) | no effect |
| one HVX thread for activation staging / weight dequantisation / **output copy**, each alone (2 arms each) | 0.8–12% / 7.6–11% / **100% and 93.8%** (pinned: 20.7%) |
| **100 µs busy-wait at the entry of `transfer_output_chunk_threaded`** (6 threads, the column split unchanged) | **100% and 100%** on v79; **100% and 99.85%** on v75 with fused attention on (pinned: 0–2%) |
| the output copy forced to the row split instead of the column split (6 threads) | 0.19% and 0.20%: the split pattern does not matter |
| wait sweep 0 / 1 / 5 / 10 / 30 / 100 µs (v79, two passes) | 1–30 µs: no effect; 100 µs: 100% and 93.5% (one call in about 390 over all 100 µs arms still differed) |
| reading back one word of each output tile on the HMX thread before the job returns | no effect (12.8%) |

## Why we think the job is marked done too early
- `hmx_queue_process` (`htp/hmx-queue.c`) sets `d->done` as soon as `d->func(d->data)` returns.
- For the matrix multiply, `hmx_matmul_worker_fn` calls `core_dot_chunk_fp16`, which issues `mxmem` / `HMX_STORE_AFTER`
  instructions and returns.
- **If HMX executes them asynchronously,** `hmx_queue_pop` releases the HVX copy while HMX is still computing.
  - More copy threads reach the last-written tiles sooner, which explains the thread-count dependence.
  - Waits shorter than an HMX job neither help nor cost time: they are hidden behind HMX's work in the pipelined loop.
  - A scalar read-back does not wait: it returns the old VTCM contents.
- We could not find public documentation of HMX store-completion semantics. **Corrections are welcome.**

## Fix
<!-- After M9-24: describe the poll fix (markers in every output vector, spin until overwritten before marking done), its
     result and its cost; or the alternative if it fails. Link the patch. -->
TBD: a completion wait that costs about nothing (under test). A fixed wait of about 100 µs works on both chips but costs
14–19% per call and leaves a rare tail.

## Related
- #26759: HMX fused-attention nondeterminism on v75 (a queue race; #27042 fixed part of it). This report persists after
  #27042, and is located in the matrix-multiply output copy.
- #29977 / #30067 (stale-cache copies, v81): that fix does not remove this variation.
- The "@" (token 31) garbage bursts at 6 HVX threads on v79 may be related: none in 400 calls with the 100 µs wait, but
  about 2% of calls at the default. Not established.

# M9-S66 (#60): LiteRT-LM on the CPU and the Adreno GPU, SM8750 — report

## Status
PARTIAL. **CPU: "repeatable"** in both passes (0 / 0 of 20 prompts varying on the reply + score record, 0 odd of
196). **GPU: not reachable on the SM8750**: the Adreno 830 shader compiler aborts while building LiteRT's OpenCL
kernels, with the board's August libraries and with v0.19.1's, and Google's own `litert_lm_main` fails on the GPU too.
NPU: not reachable (no Qualcomm dispatch library; registration). Runs 18 Nov 12:32–13:04 (cpu) and three gpu smoke
attempts 06:05, 12:09, 13:10 (laptop time). **Caveat:** Gemma 3 1B gives the same reply text to all 20 prompts (it
copies the example answer printed in the prompt), so the result rests on the score, which differs for every prompt.

## Results (Gemma 3 1B IT q4, `model.litertlm` sha256 1325ae36…; LiteRT-LM C API v0.19.1; 20 agent prompts × 5)

| arm | backend | calls (after 2) | odd calls | prompts varying (reply + score) | prompts varying (text) | failed | unscored | median generation s | cpu °C before / after |
|---|---|---|---|---|---|---|---|---|---|
| C_a | cpu | 98 | **0** | **0** | 0 | 0 | 0 | 3.395 | 32.3 / 86.9 |
| C_b | cpu | 98 | **0** | **0** | 0 | 0 | 0 | 3.418 | 35.3 / 85.7 |
| G_a, G_b | gpu | — | — | — | — | — | — | — | not reachable (below) |

- **Across passes too:** every prompt's (reply, score) record is identical in C_a and C_b (20 / 20), two runner
  processes 20 minutes apart.
- Zero-count bound per pass: 0 of 98 calls, 95 % upper bound 3.0 % per call; pooled 0 of 196, 1.5 %.
- **The replies carry little:** all 20 prompts get `{"r":[[2,[1,3]],[1,[1]]],"sep":2,"n":[1],"x":[]}`, the prompt's own
  "Example:" line. The text measure is therefore trivially repeatable; the **score** (log-likelihood of that reply
  under each prompt, read by a fresh session) is distinct for all 20 prompts and bit-identical across every repeat, so
  the prompt-reading computation itself repeats bit for bit on the CPU.

**GPU attempts (each before any counted call):**

| when | accelerator libraries | runner | result |
|---|---|---|---|
| 06:05 | board's (12 Nov copy of an August checkout) | 62e95675 | runner did not link (`verneed`; fixed by the stub link) |
| 12:09 | board's | 04a6ffaf | `ENCODE FATAL ERROR … QGPUMachineEncoder.cpp:1083: address register can't be src operand in direct addressing`; `Failed to build program executable - Out of host memory`; "Failed to modify graph with delegate" |
| 13:10 | **v0.19.1** `prebuilt/android_arm64` (LFS hashes checked; GpuAccelerator 49055120…, OpenClAccelerator ef9776d8…, WebGpuAccelerator 59520412…, webgpu_dawn bfaa7e59…) in a separate folder, first on the path | 04a6ffaf | the same shader-compiler abort |
| 13:11 (diagnostic, not data) | board's | Google's `litert_lm_main --backend=gpu` | `Check failed: MainHelper … llm_litert_compiled_model_executor.cc:1546` |

## Verification
| step | result |
|---|---|
| ran the module | `run_m9_s66.sh sm8750` with `CPU_ONLY=1` ran to "M9-S66 done"; `bench.nd_litert score` per arm (table) |
| self-tests | `tests/test_nd_litert.py` 3 passed |
| independent re-derivation | per prompt, the set of raw (reply, score-hex) pairs taken straight from the rows, not through `nd_stats.record_hash`: at most 1 distinct pair per prompt in both arms (0 varying, as scored); cross-pass 20 / 20 equal |
| mutation check | `prompts_text_varying` threshold `> 1` → `> 2`: `test_a_score_change_alone_is_an_odd_call_but_not_a_text_change` failed; restored, 3 passed |

## Direction checks
| claim | expected (registered guess) | measured | OK/FAIL |
|---|---|---|---|
| CPU repeatable | ≤ 1 prompt varying in both | 0 / 0 | OK |
| GPU repeatable | ≤ 1 prompt varying in both | not measurable | — |

## Constants introduced
None.

## Numbers that changed
None downstream. Breadth table: a second CPU runtime (after llama.cpp's CPU lane, M9-S64) is repeatable.

## Disagreements recorded, not resolved
- **The GPU failure's cause** is attributed to the Adreno shader compiler because the abort is printed from
  `vendor/qcom/…/adreno200/shadercompiler` and it persists across two LiteRT library versions and Google's own CLI.
  Whether a different LiteRT GPU kernel set or an OpenCL driver update would avoid it is **not tested**.
- **The model copies the example**, as the larger models did in the echo study at line 1 (#56): LiteRT's Gemma 1B
  answer is useless for diagnosis here, so no accuracy is reported (registered: replies not scored for accuracy).

## Blocked / needs a decision
- **SM8650 twin (S):** its Adreno 750 may compile these kernels; `run_m9_s66.sh sm8650` runs all four arms as
  registered (no `CPU_ONLY`). The zip on G's Desktop (8655602c…) has the runner; the v0.19.1 GPU libraries are not in it
  (use `GPU_LIBS` only if the board's own fail).

## What I could not verify
- Decode-side repeatability beyond the score: the C API gives no per-token log-probabilities, and every reply is the
  same text, so token-level variation during generation would be visible only if it changed the text or the score.
- Board clock wrong; laptop times.

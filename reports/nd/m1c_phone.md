# nd module 1c (A4) / second device: iQOO phone, SM8735, Hexagon v73: report

## Status
DONE for the diagnosis; the planned repeat test was **not run**, because the phone's NPU output is broken.
- **Phone:** iQOO I2405, connected 2026-11-11. Only `/data/local/tmp/nd_a4/` was used.
- **Data:** prompts from synthetic plant data (`reports/data/nd_requests.json`), in `results/nd/m1c_phone/`. The
  README there has the full log.
- No energy figures.

## Setup
- **Phone:** SM8735, Android 16, NPU Hexagon **v73** (llama.cpp loads `libggml-htp-v73.so`; hwinfo: threads 4, hvx 4,
  hmx 1).
- **Build:** the pinned b11371 (99b95488c, Docker rebuild; sha256 = manifest for all 134 files).
- **Lane flags:** as on the board.
- **Model:** Llama 3.2 3B Q4_0 (`5aa3ece5…`), plus Qwen3-1.7B, gemma-3-1b and Qwen2.5-0.5B.
- **NPU load:** every lane log shows full offload to HTP0, including the output layer.

## Results
| test | result |
|---|---|
| NPU repeat session (Llama, 217 calls before a USB reset) | **the same reply for all 100 different prompts** |
| NPU, 10 prompts with token probabilities, pinned build | 1 distinct reply; chosen-token median log-probability **−7.18** (board NPU −0.157) |
| the same with the fix build c479922 (b11458) | 1 reply, −7.18 |
| the same with upstream adde94c (b12288, toolchain v0.8) | 1 reply, −7.175 |
| Qwen3 / gemma / Qwen2.5 on the phone NPU | 3 / 5 / 1 replies, medians −6.61 / −17.66 / −7.89; 0 of 10 equal to the board's |
| phone **CPU** lane, Llama, 10 prompts | normal: 8 distinct replies, 6 of 10 equal to the board's CPU |
| `test-backend-ops -b HTP0` by op | MUL_MAT 103 failures with error = inf, all with n > 1 (every n = 1 case passes); FLASH_ATTN_EXT 1,875 failures with error = inf; the other Llama ops pass |
| **NPU with `-ub 1 -fa off`** (prompt read one token at a time, fused attention off) | 10 distinct replies, median **−0.158**, 7 of 10 equal to the board's NPU replies |

## What it means, in plain words
- **On this v73 phone, llama.cpp's NPU path computes the prompt wrongly while reporting that every layer runs on the NPU.**
  - The answers are garbage the model itself rates as near-impossible.
  - The grammar makes them look like valid JSON.
- **The cause is the multi-token computation:** matrix multiplies over several tokens (and fused attention) return
  infinite values.
- **Reading the prompt one token at a time (`-ub 1 -fa off`) restores normal answers,** at the price of much slower
  prompt reading.
- **This is a known upstream bug, so we cite it rather than claim it:**
  - llama.cpp #29473 (SM7750 v73: some lower-end v73 parts lack FP16 HMX; fix PR #29740 not merged);
  - #31645 (a commenter on the SM8735);
  - Qualcomm GenieX #1429.
- **For the paper,** it is the clearest example of a *silent wrong answer* on a phone NPU, and it backs the advice to run
  the operation checker and compare against the CPU on every new device.

## Verification
| step | result |
|---|---|
| ran the module | the sessions and pilots above (2026-11-11); all files in `results/nd/m1c_phone/` |
| self-tests | the probe tool (`bench/nd_probs.py`, 7 tests) and the build manifests (sha256 on the phone = manifest) |
| independent re-derivation | recomputed from the raw JSONL for this report (2026-11-13): pinned 1 distinct reply, median −7.179; upstream −7.175; `-ub 1 -fa off` 10 distinct, −0.158; gemma 5 distinct, −17.664. All equal to the README. |
| mutation check | no new code |

## Direction checks
| | expected | measured | |
|---|---|---|---|
| a correct NPU gives near-0 chosen-token log-probabilities | about −0.16 (board) | −7.18 broken; −0.158 with `-ub 1 -fa off` | the broken path is clearly wrong; the workaround is OK |

## Constants introduced
None.

## Numbers that changed
None. This is the first report. The README's "DMA64 disabled" guess is superseded by the upstream FP16-HMX explanation
(`paper_nd/outline.md`).

## Disagreements recorded, not resolved
- **The board's rare far-off calls** (m4, first tokens at about −14) look like the phone's constant failure (−14.25 on every
  call). Possibly the same fault, rare on v75 and constant on v73. Not tested.

## Blocked / needs a decision
- **A repeat test on the phone with the workaround** (`-ub 1 -fa off`) would give a third device's nondeterminism data.
  The phone is needed again (about 1.5 h per session). Human decision.
- `-ub 1` and `-fa off` were changed together and are not separated.

## What I could not verify
- Which of the two (multi-token matrix multiply, or fused attention) is enough on its own to break the answers.
- Other v73 devices.

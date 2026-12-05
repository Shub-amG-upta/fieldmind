# ST-1a / a full LLM on the Apple Neural Engine (ANEMLL Llama 3.2 1B, G's Mac M5): report

## Status
DONE. Amendment ST-1a (`reports/nd/m9_cause_prereg.md`, fixed 2026-11-21 12:39 by S, before any call) and its runner
notes (G, 13:01, before any counted call).
- **When:** 2026-11-21, 13:02–15:05 laptop time.
- **Where:** G's 24 GB Mac (Apple M5, macOS 27.2). No board.

Synthetic plant data (the 20 agent prompts); no energy figures. Data: `results/nd/st1a_mac/`.

## Setup (from the runner notes)
- **Model:** ANEMLL `anemll/anemll-meta-llama-Llama-3.2-1B-Instruct-ctx1024_0.3.4`, rev 394dbf8b (context 1024, LUT6
  FFN and head; full logits). The newest build (0.3.5) bakes argmax into its head (no logits), so it was not used. All 75
  model files are hashed in `model_file_sha256.json`.
- **Runner:** `bench/nd_ane_llm.py` (Core ML `CompiledMLModel`, compute units `CPU_AND_NE`). It follows ANEMLL's bundled
  `chat.py`: prefill in batches of 64, one `infer` step per token, the 8 logit chunks joined; a fresh KV state per call;
  greedy; no early stop.
- **The record per generated token:** `{"id", "logprob", "top"}`, top-20 log-probabilities in float32: llama.cpp's
  `tokens` schema.
- **Prompts:** `reports/data/nd_m9_first20.json` rendered with the model's own chat template ("26 Jul 2024"), 630–815
  tokens; `prompt_ids.json` sha256 ed199444…; all 20 fit both caps.
- **On the ANE (validity, deviation: no sudo for `powermetrics`):** pilot CPU_AND_NE 1.82 s against CPU_ONLY 7.05 s per
  60-token call, with different token ids from the 4th token. CPU_AND_NE excludes the GPU.

## Results
Counted calls exclude the first 2 of each arm (the `bench.nd_stress` / audit rule). The three levels follow
`bench.nd_audit_textlevel`.

| arm | design | calls | odd: record (probability) | odd: token ids | odd: text | prompts varying | failed | median call |
|---|---|---|---|---|---|---|---|---|
| A_a | 20 × 15, cap 60 | 300 | **0** | 0 | 0 | 0 / 20 | 0 | 1.816 s |
| L | 20 × 45, cap 60, no cooling | 900 | **0** | 0 | 0 | 0 / 20 | 0 | 1.818 s |
| A2 | 20 × 15, cap 200 | 300 | **0** | 0 | 0 | 0 / 20 | 0 | 5.488 s |
| B | 20 × 15, cap 60, all 10 cores loaded (`yes`) | 300 | **0** | 0 | 0 | 0 / 20 | 0 | 1.844 s |
| A_b | 20 × 15, cap 60 (repeat of A_a) | 300 | **0** | 0 | 0 | 0 / 20 | 0 | 1.828 s |

- **Garbage / non-finite log-probabilities:** 0 in 2,100 calls.
- **Thermal (`pmset -g therm`):** no thermal or performance warning was recorded in any arm.
- **Zero-count bound:** 0 odd calls in 2,090 counted calls gives a one-sided 95% upper bound of **0.14%** of calls (rule
  of three).

## Pre-registered reading
**1, "the ANE repeats a full LLM at the probability level under stress":** 0 record-level odd calls in every arm, no
failures.
- **Expected (a guess):** 1 (M9-52). **Held.**

## What it means, in plain words
1. **Apple's Neural Engine, running a whole language model, gives the same answer every time,** down to the last bit of
   every top-20 probability.
   - It holds over 2,100 calls: back to back for 900 calls, with long answers, and with every CPU core busy.
   - It holds across arms too: each prompt's record is the same in A_a, L, B and A_b.
2. **This upgrades M9-52 (LLM-shaped operations) to a full model,** and makes Apple a second non-Qualcomm NPU maker in the
   paper's "everything else repeats" comparison (with Intel, ST-1i / ST-1i2).
3. **Limits** (as registered):
   - Core ML / ANEMLL, not llama.cpp (engine and chip maker are still confounded);
   - LUT6 quantization, not Q4_0;
   - no grammar, the 1B model only, context 1024;
   - no °C on macOS;
   - one Mac;
   - validity by the speed contrast, not by power.

## Verification
| step | result |
|---|---|
| ran it | 5 arms, 2,100 calls, 0 failed; the driver checked the prompt file's and the model's sha256 before starting |
| self-tests | `tests/test_nd_ane_llm.py` 6 pass; M9-52's `tests/test_nd_ane.py` 3 pass (unchanged) |
| independent re-derivation | a separate hash (sha1 over `repr` of id, log-probability and sorted top-20) pooled **across** the four cap-60 arms, all 1,800 calls including the first two: **1 distinct record per prompt, 20 of 20** (the per-arm audit counts records within an arm, via `record_hash`); this agrees, and also shows the arms agree with each other |
| mutation check | rounding the stored log-probabilities to 1 decimal fails 2 tests (one-changed-logit hash, normalisation); to 3 decimals fails 1 (normalisation) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| longer answers take longer | A2 > A_a | 5.49 vs 1.82 s | OK |
| CPU load slows the ANE little, if at all | B ≈ A_a | 1.84 vs 1.82 s | OK |
| the ANE is faster than the CPU path (validity) | NE < CPU | 1.82 vs 7.05 s | OK |

## Disagreements recorded, not resolved
- **The model build differs from the amendment's wording** ("newest release"): 0.3.4 was used for its logits. Recorded
  before any counted call.

## Blocked / needs a decision
None.

## What I could not verify
- **ANE power** (`powermetrics` needs sudo). The placement rests on the speed contrast.
- **Whether a Q4_0-style quantization on the ANE would behave the same.**

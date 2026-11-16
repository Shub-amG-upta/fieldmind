# nd module 9, amendment M9-S46 (#27) / model sweep, SM8750 part: report

## Status
DONE (SM8750 part). Amendment M9-S46 (`reports/nd/m9_cause_prereg.md`, fixed before any run). Driver
`results/nd/run_m9_s46.sh sm8750`, run by G unchanged; scored by S with the driver's own scoring code. The SM8650 part is
running; the registered side-by-side table follows in its report.
- **When:** 2026-11-17, 00:03–02:28 laptop time (G's). **Board:** SM8750 `1d9c8f40`, pinned 99b95488c.
- **Reading A (registered): "widespread"**: k = 5 of 6 models are not repeatable or partial at the default 6 threads.
- **Reading B (registered): "the safe thread count fixes every model"**: all 6 are repeatable at 3 threads.
- **Expected (a guess, registered):** A "widespread", B "fixes every model". **Both met.**

Six models built by `bench/build_sweep_models.sh` (every matrix Q4_0, embedding and output Q8_0; G's rebuilds are byte-identical
to S's, 6 / 6). NPU lane, `reports/data/nd_m9_first20.json` × 5 = 100 calls per arm, text prompts only. Data:
`results/nd/m9_modelsweep_sm8750/`.

## Validity
| check | result |
|---|---|
| model files | each pushed by the driver, sha256 equal to the build's before its arms; each deleted after its two arms |
| lane logs | D arms `hwinfo: threads 6`, T arms `threads 3`; every arm all layers offloaded (Qwen3-0.6B 29/29, Llama-3.2-1B 17/17, Qwen2.5-1.5B 29/29, SmolLM2-1.7B 25/25, gemma-2-2b 27/27, Qwen2.5-3B 37/37) |
| order | D, T for models 1, 3, 5; T, D for 2, 4, 6, as registered |
| cooling | "before" readings 31.9–35.3 °C (limit 36.0); chip after an arm 66.5–83.8 °C |
| calls | 1,200; **5 failed**, all at D: Qwen2.5-1.5B calls 98, 99 and Qwen2.5-3B calls 28, 30, 48, each "HTTP Error 500"; 0 failed at T |

## Results
| model | D: share | D: prompts varying (of 20) | D: class | T: share | T: varying | T: class | median call D → T |
|---|---|---|---|---|---|---|---|
| Qwen3-0.6B | 1.000 | 0 | repeatable | 1.000 | 0 | repeatable | 0.94 → 1.08 s (+15%) |
| Llama-3.2-1B | 0.705 | 6 | **partial** | 1.000 | 0 | repeatable | 0.90 → 0.99 s (+10%) |
| Qwen2.5-1.5B | 0.415 | 12 | **not repeatable** | 1.000 | 0 | repeatable | 1.34 → 1.43 s (+7%) |
| SmolLM2-1.7B | 0.000 | 20 | **not repeatable** | 1.000 | 0 | repeatable | 1.49 → 1.65 s (+11%) |
| gemma-2-2b | 0.099 | 18 | **not repeatable** | 1.000 | 0 | repeatable | 2.13 → 2.18 s (+2%) |
| Qwen2.5-3B | 0.131 | 19 | **not repeatable** | 1.000 | 0 | repeatable | 2.18 → 2.36 s (+8%) |

Share = bit-identical share (M9-17 primary, first 2 calls set aside). Class (M9-42): repeatable ≤ 1 prompt varying, not
repeatable ≥ 10, partial otherwise.

## Reading (as registered)
- **A:** k = 5 (Llama-3.2-1B partial; Qwen2.5-1.5B, SmolLM2-1.7B, gemma-2-2b, Qwen2.5-3B not repeatable) ≥ 3 → **"widespread"**.
- **B:** 6 of 6 repeatable at T → **"the safe thread count fixes every model"**.

## What it means, in plain words
1. **It is not one model's problem.** On the SM8750, five of six common open models, from four families (Llama, Qwen2.5,
   SmolLM2, Gemma 2), give answers that differ from run to run at llama.cpp's default NPU setting.
2. **The same fix works for all of them.** At 3 threads every model gives identical answers on every prompt, for 2–15%
   more time per call.
3. **Size alone does not set it:** the smallest model (Qwen3-0.6B) does not vary; the 1B varies on some prompts; the
   1.5B–3B models vary on most.

## Post hoc, labelled (not in the rule)
- **The reply text itself changes at D for three models** (prompts whose text differs between calls): Qwen2.5-1.5B 2,
  SmolLM2-1.7B 6, Qwen2.5-3B 6; Llama-3.2-1B and gemma-2-2b vary only below the text (probabilities). At T: 0 for every model.
- **The 5 failed calls are all at D** (server error 500). Cause not examined; recorded only.

## Verification
| step | result |
|---|---|
| ran it | 12 arms × 100 calls (G); rescored by S from the pushed rows with the driver's scoring code: identical to the driver's log lines for all 12 arms |
| self-tests | `bench.nd_tune` tests (11) and `bench.nd_probs` unchanged since their mutation checks |
| independent re-derivation | prompts varying recounted by comparing each call's full token record as a sorted JSON string (not `record_hash`): D 0, 6, 12, 20, 18, 19 and T 0 × 6, equal to the driver's for all 12 arms (relative difference 0) |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| fewer threads is slower | T slower than D | +2% to +15% for every model | OK |
| fewer threads is not less repeatable | T share ≥ D share | 1.000 ≥ D for every model | OK |

## Disagreements recorded, not resolved
- None with the registration.

## Blocked / needs a decision
- None.

## What I could not verify
- Why 5 default-setting calls returned HTTP 500 (the server's error text was not kept in the rows).
- Whether 3 threads stays repeatable for these models on long prompts (only the 20 agent prompts, ~700 tokens, were used).

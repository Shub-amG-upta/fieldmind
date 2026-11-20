# nd module 9, amendment M9-S46 (#27) / model sweep, SM8650 part and both chips side by side: report

## Status
DONE (both chips). Amendment M9-S46 (`reports/nd/m9_cause_prereg.md`, fixed before any run). Driver
`results/nd/run_m9_s46.sh sm8650` (S); the SM8750 part (G ran, S scored) is in `reports/nd/m9_modelsweep_sm8750.md`.
- **When:** 2026-11-17, 02:16–05:23 laptop time. **Board:** SM8650 `ab8f6592`, pinned 99b95488c.
- **Reading A (registered): "widespread"**: k = 3 of 6 models are not repeatable or partial at the default 4 threads
  (SmolLM2-1.7B partial; gemma-2-2b, Qwen2.5-3B not repeatable). k = 3 is the registered boundary.
- **Reading B (registered): "the safe thread count fixes every model"**: all 6 repeatable at 1 thread.
- **Expected (a guess, registered):** A "widespread", B "fixes every model" on both chips. **Met on both.**

Six models built by `bench/build_sweep_models.sh` (S's builds; G's rebuilds byte-identical, 6 / 6). NPU lane,
`reports/data/nd_m9_first20.json` × 5 = 100 calls per arm, text prompts only. Data: `results/nd/m9_modelsweep_sm8650/`.

## Validity
| check | result |
|---|---|
| model files | each pushed by the driver, sha256 equal to the build's; each deleted after its two arms (6 / 6) |
| lane logs | D arms `hwinfo: threads 4`, T arms `threads 1`; all layers offloaded in every arm (29, 17, 29, 25, 27, 37) |
| order | D, T for models 1, 3, 5; T, D for 2, 4, 6, as registered |
| cooling | the driver waited for ≤ 35.1 °C and ≥ 10 min before every arm; the separate "before" readings are 29.4–35.6 °C (D_Qwen3-0.6B's 35.6 was read just after the check passed, as in the SM8750 part); 46–65 °C after an arm |
| calls | 1,200; **0 failed** |

## Results, SM8650
| model | D (4 threads): share | D: prompts varying (of 20) | D: class | T (1 thread): varying | T: class | median call D → T |
|---|---|---|---|---|---|---|
| Qwen3-0.6B | 1.000 | 0 | repeatable | 0 | repeatable | 1.62 → 2.75 s (1.70×) |
| Llama-3.2-1B | 1.000 | 0 | repeatable | 0 | repeatable | 1.45 → 2.65 s (1.83×) |
| Qwen2.5-1.5B | 1.000 | 0 | repeatable | 0 | repeatable | 2.04 → 3.87 s (1.90×) |
| SmolLM2-1.7B | 0.897 | 2 | **partial** | 0 | repeatable | 2.32 → 4.55 s (1.96×) |
| gemma-2-2b | 0.411 | 12 | **not repeatable** | 0 | repeatable | 2.85 → 5.25 s (1.84×) |
| Qwen2.5-3B | 0.033 | 20 | **not repeatable** | 0 | repeatable | 2.84 → 5.76 s (2.03×) |

## Both chips side by side (prompts varying of 20 at the default; the safe count; its time cost)
| model | SM8650, 4 threads | SM8750, 6 threads | SM8650 fix: 1 thread | SM8750 fix: 3 threads |
|---|---|---|---|---|
| Qwen3-0.6B | 0 | 0 | 0 varying, 1.70× | 0 varying, +15% |
| Llama-3.2-1B | 0 | 6 (partial) | 0, 1.83× | 0, +10% |
| Qwen2.5-1.5B | 0 | 12 | 0, 1.90× | 0, +7% |
| SmolLM2-1.7B | 2 (partial) | 20 | 0, 1.96× | 0, +11% |
| gemma-2-2b | 12 | 18 | 0, 1.84× | 0, +2% |
| Qwen2.5-3B | 20 | 19 | 0, 2.03× | 0, +8% |
| **models varying at the default** | **3 of 6** | **5 of 6** | **fixes 6 of 6** | **fixes 6 of 6** |

## Reading (as registered)
- **SM8650, A:** k = 3 → "widespread" (k ≥ 3). **B:** 6 / 6 at T → "fixes every model".
- **SM8750 (its report):** A "widespread" (k = 5), B "fixes every model".
- Reported side by side; no pooled reading (as registered).

## What it means, in plain words
1. **It is not a one-model problem on either chip.** At llama.cpp's default NPU setting, 3 of 6 common open models vary
   on the SM8650 and 5 of 6 on the SM8750, across four model families.
2. **The safe thread count fixes every model on both chips.** It is cheap on the SM8750 (+2–15% time) and costly on the
   SM8650 (1.7–2.0×), where the safe count is 1 thread.
3. **Bigger models vary more on both chips:** the two smallest are clean on the SM8650, and Qwen2.5-3B varies on 19–20 of
   20 prompts on both.

## Post hoc, labelled (not in the rule)
- **The reply text itself changes at D** for gemma-2-2b (1 prompt) and Qwen2.5-3B (7 prompts) on the SM8650; at T, for
  no model on either chip.
- **Model size and variation (descriptive):** on the SM8650, prompts varying at D rise with file size with no exception
  (0.58, 0.83, 0.99 GB: 0, 0, 0; 1.02 GB: 2; 1.77 GB: 12; 1.90 GB: 20). On the SM8750 the order is not monotone
  (Qwen3-0.6B 0, Llama-3.2-1B 6, Qwen2.5-1.5B 12, SmolLM2 20, gemma-2-2b 18, Qwen2.5-3B 19). Six models; not tested.
- **The SM8650's default is cleaner than the SM8750's** for 4 of the 6 models; the two chips run different default thread
  counts (4 against 6), so this is not attributed to the chip.

## Verification
| step | result |
|---|---|
| ran it | 12 arms × 100 calls, 0 failed |
| self-tests | `bench.nd_tune` (11) and `bench.nd_probs` tests unchanged since their mutation checks |
| independent re-derivation | prompts varying recounted by comparing each call's full token record as a sorted JSON string (not `record_hash`): D 0, 0, 0, 2, 12, 20 and T 0 × 6, equal to the driver's for all 12 arms (relative difference 0) |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| fewer threads is slower | T slower than D | 1.70–2.03× for every model | OK |
| fewer threads is not less repeatable | T share ≥ D share | 1.000 ≥ D for every model | OK |

## Disagreements recorded, not resolved
- None with the registration. (k = 3 sits exactly on the registered boundary for "widespread".)

## Blocked / needs a decision
- None.

## What I could not verify
- Whether 1 thread stays repeatable for these models on long prompts on the SM8650 (the SM8750's 3-thread twin is
  M9-S53, queued on G's board; no SM8650 twin is registered).
- Why the chips differ at their defaults (different thread counts; not tested).

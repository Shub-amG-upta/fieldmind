# nd module 8 (A2, A3) / MMLU repeat test — report

## Status
DONE — the MMLU repeat test on all 4 models, NPU and CPU, 2 sessions each: 24,000 / 24,000 calls ok. The first
night stopped at the human's time limit; the remaining 9 sessions ran 2026-11-11 05:07–07:52 (`bench/nd_queue.sh`). Public questions, not plant data. No energy figures. Data: `results/nd/m8_public/`.

## Expected direction (A3, stated before any MMLU run, in the plan)
1. Letter changes at least as frequent as reply changes in the system (m1: 17.8% of NPU pairs for Llama).
2. Right→wrong and wrong→right flips roughly balanced.

## Results
300 questions × 5 reps × 2 sessions per lane. Letter = the one-letter answer (A–D, enforced by grammar).

| model | lane | pairs with a different letter | questions whose letter changed | questions both right and wrong | right→wrong / wrong→right (consecutive, run order) | accuracy per rep |
|---|---|---|---|---|---|---|
| Llama-3.2-3B | npu | 51 / 13,500 (0.38%) | 4 / 300 | 3 | 4 / 5 | 0.527–0.533 |
| Llama-3.2-3B | cpu | 0 / 13,500 | 0 | 0 | 0 / 0 | 0.533 (all 10) |
| Qwen3-1.7B | npu | 0 / 13,500 | 0 | 0 | 0 / 0 | 0.247 (all 10) |
| Qwen3-1.7B | cpu | 0 / 13,500 | 0 | 0 | 0 / 0 | 0.247 (all 10) |
| gemma-3-1b-it-qat | npu | 0 / 13,500 | 0 | 0 | 0 / 0 | 0.380 (all 10) |
| gemma-3-1b-it-qat | cpu | 0 / 13,500 | 0 | 0 | 0 / 0 | 0.370 (all 10) |
| Qwen2.5-0.5B-Instruct | npu | 0 / 13,500 | 0 | 0 | 0 / 0 | 0.400 (all 10) |
| Qwen2.5-0.5B-Instruct | cpu | 0 / 13,500 | 0 | 0 | 0 / 0 | 0.397 (all 10) |

Full output: `results/nd/m8_public/score.json`.

- **CPU against NPU, same letters?** First reply per question, s1 of each lane: Llama 295 / 300, Qwen3 300 / 300, gemma
  288 / 300, Qwen2.5 288 / 300. gemma and Qwen2.5 never change a letter on either lane, yet the two lanes disagree on
  12 questions each. Same model, same file, different hardware: a different temperature-0 answer.
- **gemma and Qwen2.5 use all four letters** (s1 rep 0: gemma B 106, A 80, C 68, D 46; Qwen2.5 B 90, D 89, A 74,
  C 47), unlike Qwen3. Their zeros are real answers that do not change.

- **Llama, per session (NPU):** 10 / 3,000 pairs within s1 and 14 / 3,000 within s2 (2 and 3 questions).
- **CPU against NPU (Llama):** the CPU's letter equals the NPU's most common letter on 296 / 300 questions.
- **The 4 Llama NPU questions whose letter changed** (letters across the 10 calls in run order):
  - 116 clinical_knowledge: `CCCCDCCCCC`, answer B
  - 184 professional_law: `BBBBBBBDBB`, answer D
  - 279 formal_logic: `CDCDDDCCDD`, answer D
  - 295 high_school_us_history: `CCCCCCCCAC`, answer A

  Three of the four prompts are 1,101–1,365 characters long, against a median of 426. That is an observation; prompt
  length is a module 2 factor.
- **Qwen3 doesn't use the format:** it answers "A" on 299 / 300 questions on both lanes, so its accuracy (0.2467) is
  about chance. Its zero letter changes say nothing about NPU nondeterminism. A likely but untested reason: Qwen3's chat
  template expects a thinking block first, and the one-letter grammar removes it. The template and grammar were fixed before
  the run and were not changed.

## Verification
| step | result |
|---|---|
| ran the module | `run_a2.sh` (7 sessions) and `bench/nd_queue.sh` (9 sessions), `bench.nd_public score` on all files; outputs above |
| self-tests | `tests/test_nd_public.py` 9 passed (in the 34 of the nd suites, run 2026-11-09 on the same code) |
| independent re-derivation | Llama NPU pairs with a different letter, from per-question letter tallies (C(n,2) − Σ C(kᵢ,2)) rather than pair enumeration: 51 vs tool 51; relative difference 0 |
| mutation check | no new code since commit 884944d (11 mutations caught there); not repeated |

## Direction checks
| claim | measured | |
|---|---|---|
| 1. letter changes ≥ system reply changes (Llama NPU) | 0.38% of pairs vs 17.8% | **FAIL**: the expectation was wrong |
| 2. right→wrong ≈ wrong→right | 4 vs 5 | OK (counts too small to test) |
| CPU letters identical across repeats | 0 / 54,000 pairs (4 models) | OK |

The failed expectation is recorded, not explained. A one-letter, 2-token answer offers far fewer chances for a near-tie
than a ~31-token JSON reply, and MMLU prompts are shorter (median 126.5 tokens against 725). Neither is tested.

## Constants introduced
None. The time limit is a human decision (board free by 09:00 on 2026-11-10; no session starts after 08:15).

## Numbers that changed
None.

## Disagreements recorded, not resolved
- Direction check 1 failed: see above. For the paper this means the "no protection" baseline on public questions
  is far less exposed than the system's free-form replies, at least for Llama. Comparing the two at the decision level, rather
  than per reply, needs the published-decision rate from m5 (6 / 1,380 ticks), which is of the same order as this 0.38%.
  Not yet computed side by side.

## Blocked / needs a decision
- **Qwen3 on MMLU:** keep it as an "unusable format" row, or rerun with a template that lets it think. A rerun changes the
  pre-registered template and so needs the human's OK.
- None for the runs; all sessions are done.

## What I could not verify
- **Per-question token margins:** not measured, so whether the 4 changing questions sit near a tie is untested (module 4).
- **Thermal peaks:** not collected from logcat for this run.

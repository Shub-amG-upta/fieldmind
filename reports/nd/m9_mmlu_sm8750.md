# M9-S65 (#62): MMLU at the default against the safe thread count, SM8750 — report

## Status
DONE. Reading **1, "the fix makes MMLU repeatable"** on the SM8750: 0 / 0 questions with differing answers in the two
safe sessions (3 HVX threads), 2 / 2 in the two default sessions (6 threads). The variation reaches a one-letter
multiple-choice benchmark, but only just: 2 of 300 questions per session. Run 18 Nov 05:14–06:05 (laptop time).

## Results (Llama 3.2 3B Q4_0, NPU lane, pinned 99b95488c, 300 MMLU questions × 3 per session, grammar `[ABCD]`)

| session | HVX threads (`hwinfo`) | questions with differing answers | which (letters seen) | accuracy per pass | failed calls ("@" rejected) | non-letter | median call s | cpu °C before / after |
|---|---|---|---|---|---|---|---|---|
| D_s1 | 6 | **2** | 183 (A, C), 257 (A, C) | 0.5267 / 0.5288 / 0.5140 | 19 (19) | 0 | 0.204 | 35.3 / 82.6 |
| T_s1 | 3 | **0** | — | 0.53 / 0.53 / 0.53 | 0 | 0 | 0.223 | 33.8 / 81.1 |
| T_s2 | 3 | **0** | — | 0.53 / 0.53 / 0.53 | 0 | 0 | 0.225 | 34.9 / 81.8 |
| D_s2 | 6 | **2** | 17 (A, C), 205 (A, D) | 0.5267 / 0.5270 / 0.5171 | 12 (12) | 0 | 0.204 | 34.2 / 82.6 |

- The two default sessions vary on **different** questions (183, 257 vs 17, 205): no question is fragile in both.
- At the default, ~1.7 % of calls fail outright (31 / 1,800, all "@" garbage rejected by the grammar, lane log
  `Unexpected empty grammar stack after accepting piece: @`); at 3 threads none do. Accuracy per pass is computed over
  answered calls, so failures do not count as wrong answers here.
- Both safe sessions give identical accuracy in every pass (0.53); the default's passes spread 0.514–0.529.
- Cost of the fix: median call 0.223 / 0.225 s against 0.204 / 0.204 s, **≈ 1.10×** (one-token answers, so mostly the
  prompt-reading pass).

## Verification
| step | result |
|---|---|
| ran the module | driver `results/nd/run_m9_s65.sh sm8750` ran to "M9-S65 done (sm8750): the fix makes MMLU repeatable"; `python -m bench.nd_mmlu score` on the four files gives the table above; request file sha256 ffddacad… as registered |
| self-tests | `tests/test_nd_mmlu.py` 3 passed |
| independent re-derivation | differing questions recounted on the **raw reply strings** (set of replies per question, not `nd_mmlu.letter`): D_s1 2 / 2, T_s1 0 / 0, T_s2 0 / 0, D_s2 2 / 2; relative difference 0. A second route: every T_s2 reply equals the T_s1 reply of the same question (0 of 300 differ across the two safe sessions); D_s2 has 3 questions with some reply different from T_s1's |
| mutation check | `reading`: safe bar `x == 0` → `x <= 1`; `tests/test_nd_mmlu.py::test_score_counts_differing_questions_and_accuracy_per_pass` failed; restored, 3 passed |

## Direction checks
| claim | expected | measured | OK/FAIL |
|---|---|---|---|
| safe setting repeatable | 0 differing in both safe sessions | 0 / 0 | OK |
| default varies at this depth | > 0 in at least one default session | 2 / 2 | OK |
| safe setting slower | median T > median D | 1.10× | OK (reported only) |

## Constants introduced
None.

## Numbers that changed
None downstream. Adds a fourth task type to the impact section (agent diagnosis #54, GSM8K M9-41, MMLU here).

## Disagreements recorded, not resolved
- **Size of the effect.** "Repeatable vs not" is met, but 2 / 300 questions is small next to GSM8K's free-text
  collapse (M9-41). Registered limit: one-token answers see only the prompt-reading pass, so the decode-side variation
  has no room to compound. Not a contradiction; recorded so the paper does not overstate MMLU.
- **The two failed-call counts (19, 12)** are larger than the differing-question counts: on MMLU the "@" failure
  costs more answers than the changed letters do. Whether a failed call would have been right is unknown.

## Blocked / needs a decision
- **SM8650 twin** is S's run; reading is S's. Pooling the two chips is not registered (no pooled reading).

## What I could not verify
- Whether questions 17, 183, 205, 257 are close calls for the model (no letter probabilities were logged: the run
  used `bench.nd_repeat`, which records the reply, not logprobs).
- The board clock is wrong; all times are laptop times.

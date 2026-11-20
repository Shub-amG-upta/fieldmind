# M9-S51 (#33): GSM8K with the 100 µs wait on v75 (SM8650), twin of M9-41 — report

## Status
DONE. Amendment M9-S51 (`reports/nd/m9_cause_prereg.md`, fixed by commit before any run). Ran 2026-11-17 15:04–19:57
(laptop time). **Reading 1, "the wait makes GSM8K repeatable": met** (expected 1).

## Result
SM8650 `ab8f6592`, Llama 3.2 3B Q4_0, NPU lane, 4 HVX threads in every session (lane logs), 100 GSM8K questions × 5 passes
per session, zero-shot, temperature 0, cap 256 tokens. Scored by M8b's `bench.nd_gsm8k score`, one session at a time.

| session | build | calls (failed) | within-session pairs with different text (of 1,000) | questions whose text changes | accuracy per pass | median call |
|---|---|---|---|---|---|---|
| D_s1 | pinned 99b95488c | 500 (0) | **77** | 15 | 0.65–0.66 | 7.38 s |
| W_s1 | wait `f7a381369` | 500 (0) | **0** | 0 | 0.66 every pass | 7.50 s |
| W_s2 | wait `f7a381369` | 500 (0) | **0** | 0 | 0.66 every pass | 7.67 s |
| D_s2 | pinned 99b95488c | 500 (0) | **99** | 20 | 0.64–0.67 | 7.64 s |

- **Reading:** W has 0 within-session text-differing pairs in both sessions, D has more than 0 (77, 99): **reading 1**.
- **Also reported (not gating):** the wait gives one reply per question over all 10 passes (0 of 100 questions with more
  than one reply across both W sessions; pooled 0 / 4,500 pairs); accuracy 0.66 every pass. The default pooled over its two
  sessions: 399 / 4,500 pairs differ, 24 questions change text, 9 change their final answer, 4 are right in some passes and
  wrong in others; accuracy 0.64–0.67. No "@" garbage in any session (on v79 the default gave 514 / 1,000). Replies cut at
  the 256-token cap: 5–7 per session. The wait's time cost on these long replies: about +2 % median per call (7.50–7.67 s
  against 7.38–7.64 s; decoding one token at a time stays at or below 4 rows, which never uses HMX).
- **Comparison with M9-41 (SM8750):** both chips read 1. On v75 the default's damage is smaller (accuracy 0.64–0.67 against
  0.13–0.63 on v79, no "@"), but replies still change between passes on 15–20 of 100 questions.

## In plain words
On the 8 Gen 3 the default gives a different maths answer text on about a fifth of the questions from pass to pass, and
the accuracy moves by up to 3 points. With the 100 µs wait, every pass gives the same 100 replies and the same 66 %, at
about 2 % more time per answer.

## Verification
| step | result |
|---|---|
| ran the scorer | `bench.nd_gsm8k score` per session file → `results/nd/m9_gsm8k_sm8650/score_*.json` |
| self-tests | `tests/test_nd_gsm8k.py` 7 passed (M8b's scorer, unchanged) |
| independent re-derivation | within-session differing pairs recounted from the raw rows with separate code (`itertools.combinations` over each question's 5 replies): 77 / 0 / 0 / 99, equal to the scorer (difference 0) |
| validity | every lane log `hwinfo: threads 4`; W build `f7a381369` checked by `--version` before D_s1 |

## Disagreements recorded, not resolved
- The wait's cost here (+2 %) is far below its cost on the agent prompts (+18 % in M9-S44, +10–15 % in M9-S50). Explanation offered, not
  tested: GSM8K replies are long, so decoding (one row at a time, HVX only) dominates the call, and the wait only touches
  HMX multiplies, which run during the prompt pass.

## What I could not verify
- 100 questions, one model, one chip; the wait is repeatable here for 256-token replies, but M9-S50 showed it stops
  holding on prompts above about 1,400 tokens (GSM8K prompts are short).

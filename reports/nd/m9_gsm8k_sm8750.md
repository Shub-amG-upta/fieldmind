# nd module 9, amendment M9-41 / GSM8K with the fix (3 HVX threads) against the default, v79: report

## Status
DONE. Amendment M9-41 (`reports/nd/m9_cause_prereg.md`, fixed about 09:54 on 16 Nov, before any run).
- **When:** 2026-11-16, 09:55–15:57 laptop time. **Board:** SM8750 `1d9c8f40`, pinned 99b95488c.
- **Reading: 1, "the fix makes GSM8K repeatable".** With 3 threads, 0 of 4,500 reply pairs differ (within and across
  sessions); at the default (6 threads) 2,754 do. As expected.

GSM8K, M8b's 100 questions (no plant data). Data: `results/nd/m9_gsm8k_sm8750/`
(`score_D.json`, `score_F.json` from `bench.nd_gsm8k score`).

## Results
Llama 3.2 3B Q4_0, NPU lane, 100 questions × 5 passes per session, 256-token cap, temperature 0. Validity: every lane
log reads `hwinfo: threads 6, hvx 6` (D) or `threads 3, hvx 3` (F): pass, 4 / 4.

| | D_s1 (6 thr.) | F_s1 (3 thr.) | F_s2 (3 thr.) | D_s2 (6 thr.) |
|---|---|---|---|---|
| within-session pairs with different text (primary), of 1,000 | **644** | **0** | **0** | **607** |
| questions with more than one reply in the session | 97 | 0 | 0 | 92 |
| accuracy per pass | 0.57, 0.32, 0.33, 0.14, 0.13 | 0.72 × 5 | 0.72 × 5 | 0.57, 0.63, 0.19, 0.38, 0.31 |
| replies with "@" garbage | 297 / 500 | 0 | 0 | 217 / 500 |
| "@" replies per pass | 24, 58, 57, 77, 81 | 0 | 0 | 23, 10, 73, 52, 59 |
| replies cut at the 256-token cap | 298 | 10 | 10 | 221 |
| failed calls | 0 | 0 | 0 | 0 |
| median call | 13.3 s | 7.3 s | 7.6 s | 9.3 s |
| chip °C, before → after | 35.3 → 92.2 | 33.8 → 88.0 | 34.9 → 89.6 | 36.9 → 95.7 |

**Pooled per setting (scorer, all 45 pairs per question over the 10 passes):**

| | default (D) | fix (F) |
|---|---|---|
| reply pairs with different text | 2,754 / 4,500 | **0 / 4,500** |
| cross-session pairs with different text (s1 against s2) | 1,503 / 2,500 | **0 / 2,500** |
| distinct replies over 1,000 calls | 256 | **100** (one per question) |
| questions whose final answer changes | 86 | **0** |
| questions both right and wrong | 71 | 0 |
| accuracy over the 10 passes | **0.13 – 0.63** | **0.72** (all 10) |

## Reading (as registered)
- **Reading 1:** F has 0 within-session text-differing pairs in both sessions, and D has more than 0 (644, 607).
- **Expected:** 1, with F accuracy one value over all 10 passes. Met (0.72 × 10).

## What it means, in plain words
1. **With the fix, the same 100 maths questions gave the same 100 replies, character for character, 10 times**, across
   two fresh servers. Accuracy was 72% every time.
2. **At the default, the same model on the same questions scored anywhere from 13% to 63%** depending on the pass.
   Most of the damage is "@" garbage: 514 of the 1,000 default replies are garbage, and 514 of the 519 replies that ran
   to the cap are garbage ones.
3. **The garbage grows during a session** (D_s1: 24 "@" replies in the first pass, 81 in the fifth), and accuracy falls
   with it. Post hoc; temperature rises over the session too (to 92–96 °C), so heat and session length are confounded.
4. **On the SM8650 at its default (M8b, 4 threads) the spread was mild** (accuracy 0.69–0.73, 533 / 4,500 pairs). The
   SM8750's default (6 threads) is much worse on long replies. The fixed setting's 0.72 sits inside the SM8650's range.

## Post hoc, labelled
- **Median call is not a fair time comparison here:** the default's garbage replies run to the 256-token cap, so D's
  medians (13.3 s, 9.3 s) are inflated. The equal-work time cost of 3 threads is M9-36's 1.10×.

## Verification
| step | result |
|---|---|
| ran it | 4 sessions × 500 calls, 0 failed; scorer run on D and F separately (driver) |
| self-tests | `bench.nd_gsm8k` unchanged (M8b); no new code |
| independent re-derivation | (a) text pairs counted by direct string comparison per question (scratchpad script, not the scorer): within s1 / s2 D 644 / 607, F 0 / 0; cross D 1,503, F 0; sum 2,754 = scorer. (b) accuracy re-scored with my own `#### <number>` regex against the request file's answers: D_s1 0.57/0.32/0.33/0.14/0.13, D_s2 0.57/0.63/0.19/0.38/0.31, F 0.72 × 10, identical to the scorer (difference 0) |
| mutation check | not applicable (no new code) |

## Disagreements recorded, not resolved
- None with the registered expectation.
- The scorer's `no_final_line` (550 D, 80 F) and `accuracy_last_number_fallback` (0.427 D, 0.78 F) are reported as
  produced; the primary accuracy is the `####` one.

## Blocked / needs a decision
- None from this run.

## What I could not verify
- Whether the within-session growth of garbage is heat, session length or both (per-call temperature is in the rows
  but this run was not designed to separate them).
- Whether the result holds for Qwen3 or for other benchmarks (one model, one benchmark, one chip).

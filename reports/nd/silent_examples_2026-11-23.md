# 11.27 silent-change examples (post hoc, laptop only) — report

## Status
DONE (2026-11-23). Existing GSM8K default passes only (100 questions × 10 passes): SM8650 M9-36 D and m8b NPU, SM8750 M9-41 D.
Llama 3.2 3B Q4_0, temperature 0, one request at a time. A **silent change** = the same question, same configuration, two fluent
replies (no "@" garbage, a final `####` number), one right and one wrong.

## How many
| data set | questions with a fluent right and a fluent wrong reply | note |
|---|---|---|
| 8 Gen 3, M9-36 default | 2 / 100 | the fix arm (W) answers both questions right, 10 / 10 |
| 8 Gen 3, m8b NPU | 3 / 100 | |
| 8 Elite, M9-41 default | 3 / 100 | 71 questions were both right and wrong, but most changes there carry "@" garbage (visible) |

## Examples (text from the replies; split = first character where the two replies differ)
1. **8 Gen 3, question 74** (gold 560; right 8 calls, wrong 2): both replies compute "Round-trip distance = 2 hours * 70 mph = 140
   miles"; one continues " (one way) … 140 miles * 2 = 280 miles … 280 miles * 2 = 560 miles  #### 560", the other skips the round
   trip: "… 140 miles * 2 = 280 miles  #### 280". Split after 184 characters. The fix answers 560 every time.
2. **8 Gen 3, question 8** (gold 540; right 7, wrong 1): split at character 34 ("To solve this problem, we need to " → "find out how
   many boxes…" vs "calculate the number of boxes sold on both days…"); the wrong reply reads "Apple pie: 10 - 4 = 6 boxes" and ends
   at 966. The fix answers 540 every time.
3. **8 Gen 3 (m8b), question 3** (gold 36; right 2, wrong 8): split after 474 characters at "The total hours spent in the " →
   "remaining 5 weeks with 4 hours … = 36" vs "6 weeks with 4 hours … = 40". Here the usual reply is wrong and the changed one right.
4. **8 Gen 3 (m8b), question 75** (gold 240; 5 / 5): split at "Find the height of the roof: " → "Subtract … 420 - 180 = 240" vs
   "420 inches (second floor) + 180 inches (first floor) = 600".
5. **8 Elite, question 83** (gold 42; right 6, wrong 2): "3 grams (protein per cup) * 200 grams (mushrooms per day) " → "/ 100 grams
   (mushrooms per cup) … 6 grams … 42" vs "= 600 grams … 4200".
6. **8 Elite, question 22** (gold 4; 1 / 1): the replies split at character 3 and take different approaches (4 vs 0).

## What it means, in plain words
- **Silent changes are real but rare:** 2–3 of 100 questions per data set, on both chips. Each wrong reply is fluent, shows its
  working, and ends in a confident number; nothing marks it as changed.
- **They go both ways** (examples 3 vs 1–2): the race can break a right answer or, less often, fix a wrong one. For the two 8 Gen 3
  questions with a fix arm, the model's own answer (the fix's) is the right one.
- **The split is usually mid-calculation** at a step where two continuations are both plausible (a near-tie), as §5 found from
  log-probabilities.

## Verification
| step | result |
|---|---|
| ran it | inline analysis over `bench.nd_gsm8k.final_number` (tested in `tests/test_nd_gsm8k.py`); counts and texts above |
| independent check | question 74's pair reproduces the paper's existing 560 / 280 example; the fix arm's answers checked in the raw W rows |
| mutation | not applicable (no new tool) |

## What I could not verify
- Whether the 8 Elite examples' right answer is the race-free one: M9-41's fix arm used 3 threads for every op, which changes the
  arithmetic of other ops too (`handoff_sizelaw_2026-11-23.md`), so it is not that reference.

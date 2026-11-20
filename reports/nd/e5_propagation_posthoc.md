# nd / E5: how often does a numeric difference change the answer? (post hoc, existing data): report

## Status
DONE, **post hoc**: an analysis of data already collected, not pre-registered, no new runs (Gagan 2026-11-17: "yea
sure" to G's proposal, item E5 of an external experiment plan). Nothing here is a registered reading; numbers are
described, not tested against a threshold.
- **Data:** GSM8K M9-41 (SM8750, Llama 3.2 3B Q4_0; default 6 threads sessions D_s1 + D_s2, 1,000 calls; 3-thread
  sessions F_s1 + F_s2, one reply per question across all 1,000 calls); agent prompts: M9-42's wait arms, M9-44's W100
  arms and M9-47's T4_a (2,328 calls, all with a varying setting). Synthetic agent prompts; GSM8K is public text.

## 1. GSM8K: each default reply against the repeatable 3-thread reply of the same question

| | calls | share |
|---|---|---|
| default replies identical to the 3-thread reply | 323 / 1,000 | 0.32 |
| differing, with "@" garbage | 514 | |
| differing, without "@" | 163 | |

| differing replies | final answer changed | right → wrong | wrong → right |
|---|---|---|---|
| with "@" (514) | 468 * | 361 | 5 |
| without "@" (163) | **33 (20 %)** | 15 | 8 |

\* 501 of all 677 differing replies change the final number; 33 of those are in the no-"@" group, so 468 in the "@" group.

**Where the reply first departs from the 3-thread reply** (character position as a share of the 3-thread reply):

| group | median | quartiles | median characters |
|---|---|---|---|
| without "@" | 0.37 | 0.24 – 0.71 | 159 |
| with "@" | 0.18 | 0.004 – 0.76 | 101 |

No-"@" first departures by tenth of the reply (0–10 % … 90–100 %): 24, 16, 7, 37, 9, 3, 17, 23, 17, 10. They are
spread over the whole reply, not bunched at the start.

## 2. Agent prompts (short JSON replies made of IDs)
Across 2,328 calls at settings that vary (wait builds at 6 threads, 4 threads): **293 odd calls** (probabilities differ
from the prompt's usual record), of which **22 (7.5 %) change the reply text** and **0** contain "@".

## 3. SM8650 (#44 on #33's data, added 2026-11-17 20:04): each default reply against the repeatable wait-build reply
Data: M9-S51 (Shubham's run, scored by him; SM8650, Llama 3.2 3B Q4_0, GSM8K 100 questions): default sessions D_s1 + D_s2
(1,000 calls, 0 failed) against the 100 µs wait sessions W_s1 + W_s2, which gave exactly one reply per question across
all 1,000 calls (checked). The wait changes timing, not arithmetic, so the W reply is the default's repeatable answer.

| | calls | share |
|---|---|---|
| default replies identical to the wait reply | **946 / 1,000** | 0.95 |
| differing, with "@" garbage | **0** | |
| differing, without "@" | 54 | |

| differing replies (all without "@") | final answer changed | right → wrong | wrong → right |
|---|---|---|---|
| 54 | **20 (37 %)** | 5 | 2 |

First departure from the wait reply: median 35 % into the reply (quartiles 19 %–59 %), median 153 characters; spread
over the reply (by tenths: 8, 6, 10, 10, 4, 3, 1, 9, 2, 1).

**The two chips side by side (post hoc):**

| | SM8750 (default 6 threads) | SM8650 (default 4 threads) |
|---|---|---|
| default replies identical to the repeatable reply | 32 % | **95 %** |
| "@" garbage replies | 514 / 1,000 | **0** |
| differing replies (no "@") that change the final answer | 33 / 163 (20 %) | 20 / 54 (37 %) |
| right → wrong / wrong → right among those | 15 / 8 | 5 / 2 |

So the SM8650's default varies much less often and never degenerates, but when a reply does differ it changes the answer
at least as often as on the SM8750. The direction is mixed on both chips (more right → wrong than wrong → right, on
small counts: 23 events and 7 events).

Verification (SM8650 part): recounted with my own `####` regex (not `final_number`): identical 946, answer changed 20
among the 54, the same as above (difference 0).

## What it means, in plain words
1. **Most of the damage on long answers is the "@" garbage, not small numeric drift.** On GSM8K at the default, half the
   replies degenerate into "@", and 361 of those turn a right answer wrong.
2. **Without garbage, a differing reply changes the final answer about one time in five**, and the change goes both
   ways (15 right → wrong, 8 wrong → right). So the drift itself is not biased towards wrong answers on this sample;
   it makes the answer a matter of chance for the questions it touches.
3. **On short agent replies (IDs), most numeric differences do not reach the text** (92.5 % do not), but 7.5 % do, and
   an agent acts on the text.
4. **A difference can appear anywhere in a long reply**; once the text departs, everything after it is a different
   continuation.

## Verification
| step | result |
|---|---|
| ran it | scratchpad scripts over the existing files (GSM8K 2,000 calls; agent 2,328 calls) |
| self-tests | uses `bench.nd_gsm8k.final_number` and `bench.nd_tune.odd_calls`, both tested and unchanged |
| independent re-derivation | GSM8K counts recomputed with my own `####` regex (not `final_number`): identical 323, answer changed 501 of all differing and 33 of the no-"@" group, the same as above (difference 0). The 3-thread reference is checked to have exactly one reply per question across both F sessions |
| mutation check | not applicable (no new code in the repo) |

## Disagreements recorded, not resolved
- None; this is description only.

## Blocked / needs a decision
- Whether E5 should be pre-registered and run on more data (e.g. a second benchmark, or the SM8650) before it goes in
  the paper as more than an illustration. G + S.

## What I could not verify
- Token-level first divergence on GSM8K: these runs stored text only, so positions are in characters.
- Whether the 15 / 8 split between right → wrong and wrong → right holds on a larger sample (23 events).

# nd module 9, amendment M9-33 / does the variation need many rows at once? The micro-batch size: report

## Status
DONE. Amendment M9-33 (`reports/nd/m9_cause_prereg.md`, fixed `f20d75a` before any run). Paused at 15:06 when the
SM8750 was disconnected (UB1_a aborted after 21 calls, kept unread in `aborted_UB1_a_1506/`; `bc21ead`), resumed at 17:39
from UB1_a.
- **When:** 2026-11-15, 17:39–20:36 laptop time.
- **Board:** SM8750 `1d9c8f40`, pinned build 99b95488c in every arm; the arms differ only in `-ub`.

Synthetic plant data; only model calls run on the board; no energy figures. Data: `results/nd/m9_ubatch_sm8750/`.

## Results
Llama 3.2 3B Q4_0, 6 HVX threads, 20 prompts × 5 (630–815 tokens); primary measure with the first 2 calls set aside.
Every lane log shows build 99b95488c, `hvx 6` and the arm's `n_ubatch`.

| arm | `-ub` | bit-identical, primary | prompts varying | reply pairs differing | failed ("@") | median call | chip °C before → after |
|---|---|---|---|---|---|---|---|
| UB1_a | 1 | **100%** | 0 / 20 | 0 / 192 | 0 | 28.5 s | 33.0 → 92.2 |
| UB8_a | 8 | **0.0%** | 20 / 20 | 38 / 131 | **16** | 7.4 s | 33.8 → 86.1 |
| B0_a | 512 (default) | 0.55% | 20 / 20 | 33 / 185 | 2 | 2.3 s | 34.6 → 83.8 |
| UB8_b | 8 | **0.0%** | 20 / 20 | 30 / 120 | **19** | 7.5 s | 33.8 → 88.8 |
| UB1_b | 1 | **12.5%** | 18 / 20 | 8 / 192 | 0 | 31.0 s | 35.3 → 93.0 |

## Pre-registered reading
- **`-ub 1`: 3, "partial"** (UB1_a 1.000 ≥ 0.99, UB1_b 0.125 < 0.95). B0_a 0.0055 < 0.95, so the run is informative.
- **`-ub 8`: 2, "varies"** (both 0.0).
- **Expected (a guess):** UB1 "repeatable", UB8 "varies". **UB8 held; UB1 did not.**

## Post hoc, labelled
1. **UB1_b's variation is a single shift late in the session, not call-to-call jitter.** Calls 1–81 after the warm-up
   are bit-identical to each other (as in UB1_a). From call 82 (the fifth pass), every call differs from the earlier
   passes of the same prompt, at the first output token, by 0.0004–0.013 nats; 2 of those 18 replies changed. The
   chip ended at 93 °C. The lane log shows no message around the shift.
2. **The same pattern was seen once before, on the other chip:** M9-22's Wf_a (SM8650, the wait build) had "passes 1–4
   agree with each other and pass 5 (calls 80–99) differs", chip at 78 °C (`reports/nd/m9_wait_sm8650.md`). Two
   sessions, two chips, both otherwise repeatable settings, both at the fifth pass on a hot chip. **Unexplained.**
   Candidates, none tested: a thermal or clock state that changes how the work is split; a state the server builds up
   over about 80 calls.
3. **Code reading (pinned `ggml-hexagon.cpp`):** a multiply uses HMX only when it has more than
   `HTP_MM_HMX_MIN_NROWS` = 4 rows. **So with `-ub 1` no multiply uses HMX** (all run on HVX). UB1_a's 100% therefore
   agrees with C4 (moving the multiply off HMX removes the variation), and is not evidence that "few rows" are safe.
   M9-37 (4 rows against 5) tests the switch directly.
4. **8 rows on HMX gives the most garbage of any short-prompt arm so far:** 16 and 19 "@" calls in 100, against 0–5 in
   every earlier arm (B0_a here: 2).
5. **Cost:** `-ub 1` is about 12× slower per call (28.5–31 s against 2.3 s); `-ub 8` about 3×.

## What it means, in plain words
1. **Taking HMX out of the prompt reading removes the per-call variation,** as before (C4).
2. **There is a second, rarer effect:** a one-time shift in the results late in a long, hot session, on both chips,
   even in settings that are otherwise repeatable. It is not the per-call race.
3. **Small row counts on HMX make the garbage much worse,** not better.

## Verification
| step | result |
|---|---|
| ran it | 5 arms, 500 calls, 35 failed ("@", all in the UB8 arms); `n_ubatch` and `hvx 6` checked in every lane log |
| self-tests | `bench.nd_probs` unchanged; no new analysis code |
| independent re-derivation | prompts varying, by sha256 of each call's whole token record: UB1_a 0, UB8 20 and 20, B0_a 20, UB1_b 18 of 20; the per-call listing for UB1_b shows the step at call 82 |
| mutation check | not applicable (server arguments only, checked in the lane log) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| without HMX, repeatable | UB1 ≥ 0.99 | 1.000; 0.125 (late shift) | holds for UB1_a; UB1_b broken by a different effect |
| 8 rows on HMX varies | UB8 < 0.95 | 0.0, 0.0 | OK |

## Disagreements recorded, not resolved
- **UB1_a against UB1_b:** the same setting gives 100% and 12.5%. Recorded as the late-session shift (post hoc 1–2), not
  explained.

## Blocked / needs a decision
None. M9-37 is amended before its run to report each arm's share before and after any such step.

## What I could not verify
- **Whether the calls after the shift agree with each other** (each prompt was called once after it).
- **The trigger of the shift** (temperature, clock, call count or time). No log line marks it.

## Post hoc note (2026-11-19, S's request, Shubham said yes; reading unchanged)
UB1_b's late shift at call 82 fell at ≈ 20:26–20:27 laptop time, the SM8750's board midnight: the chat template inserts the
board's date, so the shift is the date line, not "a second, rarer effect". `-ub 1` was repeatable in both sessions before
it. Evidence: `reports/nd/review_recheck_2026-11-19.md` §2, `reports/nd/leads_2026-11-19.md`.

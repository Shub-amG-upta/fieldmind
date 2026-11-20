# nd module 9, amendment M9-47 / the odd-call rate at 4 HVX threads on the SM8750, v79: report

## Status
DONE. Amendment M9-47 (`reports/nd/m9_cause_prereg.md`, fixed about 11:03 on 17 Nov, before any run).
- **When:** 2026-11-17, 11:48–13:35 laptop time. **Board:** SM8750 `1d9c8f40`, pinned 99b95488c.
- **Reading: 2, "low rate".** 1 odd call in 1,196 at 4 threads (T4_a 1 / 598, T4_b 0 / 598); 3 threads 0 / 598.
  Expected 2: **met.**

Synthetic prompts (M9-21's 20 agent prompts). Data: `results/nd/m9_t4rate_sm8750/`.

## Results
Llama 3.2 3B Q4_0, NPU lane, 20 prompts × 30 = 600 calls per arm, first 2 set aside. Validity: `hwinfo` threads 4 / 3 / 4
as registered (3 / 3).

| arm | threads | odd calls | prompts varying | prompts whose reply text varies | share | failed / "@" | median call | NPU °C |
|---|---|---|---|---|---|---|---|---|
| T4_a | 4 | **1 / 598** (call 244, prompt 4) | 1 | 0 | 0.957 | 0 / 0 | 2.66 s | 33.9 → 87.2 |
| T3 | 3 | **0 / 598** | 0 | 0 | 1.000 | 0 / 0 | 2.87 s | 34.3 → 86.1 |
| T4_b | 4 | **0 / 598** | 0 | 0 | 1.000 | 0 / 0 | 2.66 s | 34.3 → 86.5 |

**Pooled 4 threads: 1 / 1,196 odd calls, rate 0.08 % (Wilson 95 % interval 0.015 %–0.47 %).**

## Reading (as registered)
- T3 has no odd call: no caveat.
- Pooled T4 odd calls 1, in 1–60: **reading 2, "low rate".**
- **Expected:** 2. Met.

## What it means, in plain words
1. **4 threads is nearly, but not fully, repeatable** on this chip over long sessions: one call in about 1,200 gave
   different probabilities, and that difference did not change the reply text.
2. **3 threads had no difference** in the same session length, as in every earlier run.
3. **Cost (post hoc, this run):** 4 threads 2.66 s per call, 3 threads 2.87 s, so 3 threads is about 8 % slower here,
   close to M9-36's 1.07–1.10× (against 6 threads).
4. **For the paper:** 4 threads can be offered as the cheaper setting with "about 1 call in 1,000 differs, without
   changing the reply" on this model; 3 threads stays the setting with no observed difference.

## Post hoc, labelled
- The single odd call came at call 244 of T4_a (prompt 4), not at the start. The chip was well past its warm-up by then
  (temperature per call not logged).

## Verification
| step | result |
|---|---|
| ran it | 3 arms, 1,800 calls, 0 failed, no "@" |
| self-tests | `tests/test_nd_tune.py` 11 pass (unchanged) |
| independent re-derivation | odd calls recounted by comparing full JSON token records as strings with each prompt's most common record (not `record_hash` / `odd_calls`): T4_a 1 (call 244, prompt 4), T3 0, T4_b 0, identical to the driver (difference 0) |
| mutation check | not applicable (no new analysis code) |

## Disagreements recorded, not resolved
- **M9-35 / M9-39: the tuner rejected 4 threads for Llama within 43–56 calls; here 1 odd call in 1,196.** A tuner check
  rejects on the first difference, so a single early odd call is enough; both results fit a low rate, but the earlier
  rejections came much sooner than 1 in 1,200 would suggest. Not explained.

## Blocked / needs a decision
- None from this run. Paper wording (G + S): whether to offer 4 threads as a "low rate" option next to 3 threads.

## What I could not verify
- Whether the rate is the same for other models (Qwen3's tuner rejected 4 threads at call 87, M9-39).
- Whether heat matters (per-call temperature not logged).

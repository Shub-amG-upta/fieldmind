# nd module 9, amendment M9-21 / wait sweep, how long must the output copy wait?: report

## Status
DONE. Amendment M9-21 (`reports/nd/m9_cause_prereg.md`, committed `4e38e79` before any run).
- **When:** 2026-11-14, 19:16–22:16 laptop time.
- **Board:** SM8750 `1d9c8f40`.

Synthetic plant data; only model calls run on the board; no energy figures. Latency was measured under laptop load (A9
reading-test arms and builds ran on the Mac). Data: `results/nd/m9_sweep_sm8750/`.

## Design
- **Builds:** 99b95488c plus the M9-20 W change (a busy-wait at the entry of the HMX output copy) with 1, 5, 10, 30 µs
  (644e7cef3, b62c3ca97, bde0fa447, a0ed4b466), 100 µs (f7a381369), and 0 µs, which is the pinned build.
- **Arms:** palindromic, W0 → W100 → W0, 12 arms; Llama 3.2 3B Q4_0, 6 HVX threads, 20 prompts × 5.
- **Checks:** each build was pushed just before its arm, checked by sha256 and `--version`, and deleted from the board after
  its last arm (human OK). Every lane log shows the arm's build and `hvx 6`.

## Results
| wait | pass A share | pass B share | prompts varying (A / B) | failed "@" (A / B) | median call (A / B) |
|---|---|---|---|---|---|
| 0 µs (pinned) | 7.3% | 10.5% | 19 / 18 | 0 / **17** | 2.34 / 2.32 s |
| 1 µs | 5.2% | 0.35% | 19 / 20 | 0 / 0 | 2.33 / 2.35 s |
| 5 µs | 5.5% | 6.2% | 19 / 19 | 1 / 6 | 2.33 / 2.34 s |
| 10 µs | 0.55% | 0.50% | 20 / 20 | 0 / 1 | 2.32 / 2.32 s |
| 30 µs | 15.4% | 12.4% | 17 / 18 | 0 / 0 | 2.35 / 2.34 s |
| **100 µs** | **100%** | **93.5%** | **0 / 1** | **0 / 0** | 2.74 / 2.73 s |

The one varying prompt at 100 µs in pass B is a single call (prompt 18, pass 4): the same reply, every log-probability
shifted slightly (median |Δ| 0.002, largest 0.030). It is the ordinary jitter.

## Pre-registered reading
**"Not reproduced":** W100 is below 0.99 in pass B (0.935), so reading 4 applies.
- **Expected (a guess):** a threshold at 5 or 10 µs. **Wrong:** 1–30 µs do not remove it in either pass.

## What it means, in plain words
1. **Waits of up to 30 µs do nothing;** 100 µs removes nearly all of it. Over the four 100 µs arms so far (M9-20 W_a,
   W_b; here A, B), 1 call in about 390 still jittered.
2. **So a fixed timed wait is not a complete fix.** What the copy must wait for usually takes 30–100 µs, but sometimes
   longer.
3. **Post hoc (the timings, not pre-registered):** the wait's cost is not proportional to its length.
   - 1–30 µs cost nothing measurable (2.32–2.35 s against 2.32–2.34 s).
   - 100 µs costs about 0.4 s per call.

   In the pipelined loop the copy runs while HMX computes the next chunk, so a short wait is hidden behind HMX's work.
   That fits the copy having to wait for **the whole HMX job**, not just for a store to drain: the queue may mark a job
   done when its instructions are issued, not when HMX has finished them. **A hypothesis, not tested.** M9-23 (read-back)
   is the first test of it.
4. **"@" bursts:** 17 in pass B's pinned arm, 6 at 5 µs, none at 30 or 100 µs (0 of 400 calls). Too few, and too
   clustered, to read. Descriptive only.

## Verification
| step | result |
|---|---|
| ran it | 12 arms, 1,200 calls, 25 failed ("@", 34 grammar-exception lines in B_W0's log = 17 calls); build and `hvx 6` checked per arm |
| self-tests | `analysis.py --selftest` 8 pass |
| independent re-derivation | prompts with more than one distinct log-probability sequence, by pooled hashes (a separate route from the share): W100 0 / 20 and 1 / 20; every other arm 17–20 / 20. This agrees with the shares |
| mutation check | the threshold rule's "every smaller wait < 0.95" clause replaced by "always": 3 of 8 self-tests fail (before the run) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| a longer wait does not make it less repeatable | share non-decreasing at the extremes | W0 7–11% → W100 94–100% | OK at the ends; 1–30 µs flat |
| the wait costs time once it exceeds the HMX job | latency up at large waits | 100 µs: +0.4 s; ≤ 30 µs: no change | OK (post hoc) |

## Disagreements recorded, not resolved
- **M9-20 (2 of 2 arms at 100%) against M9-21 pass B (93.5%):** one call. A fixed wait is probabilistic.
- **My guess (5–10 µs) against the result (more than 30 µs).**

## Blocked / needs a decision
None. **Next:** M9-23 (read-back fix F1), running now.

## What I could not verify
- **The duration of an HMX job** per chunk on this board (no timing instrumentation). That would test the post hoc reading
  directly.

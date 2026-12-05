# nd module 9, amendment M9-8 / HVX thread sweep 1–6 on the SM8750 (v79): report

## Status
DONE. Amendment M9-8 (`reports/nd/m9_cause_prereg.md`, committed `a555271` before any run). Timing amendments: M9-10, and
the pause note under M9-11.
- **Pass A:** 2026-11-13 15:56–17:29.
- **Between the passes:** the board went to Shubham's laptop, and came back rebooted (uptime 44 s at the check).
- **Pass B:** 2026-11-13 23:59 to 2026-11-14 01:30.
- **Checks before pass B** (`run_sm8750_when_connected.sh`): SoC SM8750P, commit 99b95488c, no lane running.

Synthetic plant data; only model calls run on the board; no energy figures. Data: `results/nd/m9_threads_sm8750/`.
- **Laptop load:** during pass B the laptop also ran Shubham's laptop jobs, so latencies are marked as taken under laptop
  load (M9-10).

## Results
Llama 3.2 3B Q4_0, NPU lane, 20 agent prompts × 5 calls per arm. Every lane log confirms N.

| N | bit-identical, pass A / B | reply pairs differing, A / B | failed calls, A / B | median call (A / B) |
|---|---|---|---|---|
| 1 | **100% / 100%** | 0 / 0 | 0 / 0 | 4.82 / 4.82 s (2.1×) |
| 2 | **100% / 100%** | 0 / 0 | 0 / 0 | 3.01 / 2.94 s (1.3×) |
| 3 | **100% / 100%** | 0 / 0 | 0 / 0 | 2.56 / 2.48 s (1.1×) |
| 4 | 96.0% / **100%** | 0 / 0 | 0 / 0 | 2.35 / 2.31 s |
| 5 | **66.9% / 57.3%** | 0 / 4 | 0 / 0 | 2.34 / 2.31 s |
| 6 (default) | **0.5% / 0.0%** | 33 / 33 | 1 / 4 | 2.32 / 2.30 s |

- **Chip temperature:** at the start, 33.4–36.5 °C. At the end it rises with N: about 66 °C at 1 thread, 84–86 °C at 6.
  The before-reading is taken just after the cooling check passes, so a few arms read up to 0.5 °C above the 36.0 °C
  target.
- **Failed calls at 6 threads:** the "@" bursts seen before (M9-3). No other arm had a failed call.

## Pre-registered reading
`analysis.py --nmax 6`: 12 valid arms, none excluded. **Reading: graded.**
- **Kendall tau-b:** −0.81 over all 12 arms; −0.89 in pass A and −0.77 in pass B, the same sign.
- **Why it is not a threshold:**
  - at k = 3, N = 4 would need to vary in both passes, but pass B is 100%;
  - at k = 4, N = 4 would need ≥ 0.99 in both passes, but pass A is 96.0%.

  N = 4 sits between, so the rule falls through to "graded".
- **Expected (stated before):** N = 1 and 2 at 100%: **held** in both passes. Guess "threshold at k = 2": **wrong**
  (3 is also 100%).
- **Secondary measure** (first call per session set aside, pre-registered under M9-13 for later runs, computed here for
  comparison): identical to the primary in every arm. No first-call effect on the SM8750.

## What it means, in plain words
1. **On the SM8750, Llama is fully repeatable at 1–3 threads in both passes.** It is borderline at 4 (96% and 100%),
   varies at 5 (57–67%), and almost never repeats at the default 6 (0–0.5%).
2. **Repeatability never improves with more threads,** on either pass.
3. **The cheapest fully repeatable setting here is 3 threads,** at about 1.1× the default's call time. On the SM8650 the
   same model is only safe at 1 thread (M9-11).
4. **Across the three curves measured:**

   | model, chip | repeatable up to | reading |
   |---|---|---|
   | Llama, SM8750 | 3 (4 borderline) | graded |
   | Llama, SM8650 | 1 | threshold at 1 |
   | Qwen3, SM8650 | 3 (post hoc; registered reading "none" because of the first-call effect) | none |

   **The direction is the same everywhere; the safe count depends on the chip and the model.**

## Verification
| step | result |
|---|---|
| ran it | 12 arms, 1,200 calls; 5 failed ("@", 6 threads only); lane logs confirm N |
| self-tests | `analysis.py --selftest` 9 pass |
| independent re-derivation | the shares were recomputed by a separate implementation (identical-prefix positions over all calls). All 12 equal the analyser's to 4 decimals (relative difference 0) |
| mutation check | the analysis mutation checks are in the M9-8 (15:45) and M9-11 (17:30) commits; no new code here |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| more threads → not more repeatable | s non-increasing in N, each pass | A: 1, 1, 1, 0.96, 0.67, 0.005; B: 1, 1, 1, 1.0, 0.57, 0.0 | OK |
| more threads → faster calls | latency falls with N | 4.82 → 3.0 → 2.5 → 2.3 s, then flat | OK (flat from 4 to 6) |

## Disagreements recorded, not resolved
- **N = 4, pass A vs pass B:** 96.0% against 100%. Within the spread at fixed N seen elsewhere. It prevents a "threshold"
  reading; not adjusted.
- **The passes ran under different conditions:** about 6.5 h apart, across a board reboot, with laptop load in pass B.
  The ordering is the same in both.
- **Thresholds differ by chip** (Llama: 3 here, 1 on the SM8650). Not explained.

## Blocked / needs a decision
None.

## What I could not verify
- **Latency in pass B** was measured under laptop load. The relative costs agree with pass A.
- **Why speed stops improving after 4 threads** (2.3 s from 4 to 6) is not known. It may be another bottleneck, such as
  memory bandwidth or HMX.

# nd module 9, amendment M9-27 / does the copy go wrong because it overlaps the next HMX job? (Q, P20): report

## Status
DONE. Amendment M9-27 (`reports/nd/m9_cause_prereg.md`, fixed `f4fb2cb` 2026-11-15 about 00:05, before any run; order and
time limit corrected `ffe74fd` and `8def5fe`, before any M9-27 call).
- **When:** 2026-11-15, 04:54–06:07 laptop time, after M9-25 and before M9-26.
- **Board:** SM8750 `1d9c8f40`.
- **Board space:** the driver deleted our own finished folders pin-sreadback, pin-syncht and pin-sout (standing OK);
  nothing else.

Synthetic plant data; only model calls run on the board; no energy figures. **Laptop load:** during every arm the Mac
also ran Shubham's FaultExplainer A4 runs (Llama 3B until 05:13, then Qwen 7B). Data: `results/nd/m9_overlap_sm8750/`
(`result.json` holds the numbers below).

## Builds
- **Q** (2df84d18b, 99b95488c plus a reorder in both pipelined HMX matmul loops): wait for C_{i−1} and copy its output
  **before** submitting C_i, so the HVX output copy never runs while an HMX matmul job runs. 6 threads, column split, no wait.
- **P20** (08c2af20b): F3's poll (M9-24) with the per-job timeout raised from 2 ms to 20 ms.
- Both built incrementally in a copy of pin-spoll's source tree (same image digest and preset). **Pushed:** 26 files each
  equal by sha256; `--version` printed 2df84d18b and 08c2af20b. **Every lane log** shows the arm's build and `hvx 6`.

## Results
Llama 3.2 3B Q4_0, 6 HVX threads, 20 prompts × 5; primary measure with the first 2 calls of each session set aside.

| arm | bit-identical, primary | prompts varying | reply pairs differing | failed ("@") | median call | chip °C before → after |
|---|---|---|---|---|---|---|
| Q_a | **53.9%** | 9 / 20 | 3 / 119 | **19** | 2.33 s | 34.6 → 84.6 |
| P20_a | 37.0% | 13 / 20 | 11 / 134 | **15** | 2.43 s | 35.3 → 79.9 |
| B0_a | 5.8% | 19 / 20 | 30 / 188 | 1 | 2.33 s | 34.6 → 83.8 |
| Q_b | **30.9%** | 14 / 20 | 8 / 188 | 1 | 2.34 s | 33.8 → 83.8 |
| P20_b | 25.5% | 15 / 20 | 11 / 184 | 2 | 2.44 s | 34.2 → 84.6 |

- **Q_a's 19 failed calls** are all the "@" grammar error, 18 of them in a row (calls 57–74). P20_a's 15 are the same
  error. Q_b and P20_b have 1 and 2.
- **m_P** (the mean of M9-24's P_a and P_b medians, 2.48 and 2.45 s) = 2.465 s.

## Pre-registered readings
1. **Q: reading 2, "no effect"**: both Q < 0.95 (0.539, 0.309). B0_a 0.058 < 0.95, so the run is informative.
2. **P20: reading 2, "no timeouts"**: both P20 medians within 5% of m_P (−1.4%, −1.0%).
- **Expected (a guess):** Q reading 1, P20 "no timeouts". **Q did not hold; P20 held.**

## What it means, in plain words
1. **Removing the overlap between the copy and the next HMX job does not fix it.** H2b ("an HMX job writing VTCM
   while HVX reads it gives wrong reads"), as the whole cause, is rejected by its own pre-registered test.
2. **The poll was not timing out.** Raising the timeout tenfold leaves the call time where it was, so in M9-24 the poll
   really did see every marker overwritten before marking the job done. H2a ("HMX holds its last store until its next
   instruction") predicted timeouts and is rejected.
3. **This run's pattern is what H1 predicted** (Q no effect, no timeouts). But H1 also predicted that the poll would fix
   it, and M9-24 showed it does not. **So none of the three hypotheses explains every result. The mechanism stays open.**
4. **What still stands:** the variation enters in the multithreaded HVX output copy (M9-17), and a 100 µs wait before the
   copy removes it (M9-20, M9-22) together with the "@" bursts (M9-25).
5. **By the time box agreed with the human (about 23:55):** Q failed, so the mechanism is written up as open, and the
   next work uses the wait as the fix (#9).

## Post hoc observations (not readings)
- **Both patches are well above the same-session control** (Q 31–54%, P20 25–37%, against B0_a 5.8%; M9-24's pinned
  arms were 4.2% and 0.2%). Each removes part of the variation, not all of it.
- **The "@" failures rose in the first pass of both patches** (19 and 15, against 0–5 in every earlier arm tonight), and
  not in the second pass (1 and 2). One pass each does not say whether this is the patch or the session.
- **Costs against B0_a, the same session:** Q +0.0% (2.33 vs 2.33 s); P20 +4.3% / +4.7%, as for the poll in M9-24.

## Verification
| step | result |
|---|---|
| ran it | 5 arms, 500 calls, 38 failed ("@"); build and `hvx 6` checked in every lane log |
| self-tests | `bench.nd_probs` unchanged; the arm summary script reproduces M9-23's `result.json` exactly before use |
| independent re-derivation | prompts varying, by sha256 of each call's whole token, log-probability and top-alternative record (not the per-position share): Q 9 and 14, P20 13 and 15, B0 19 of 20. Ordered as the shares are |
| mutation check | not applicable (two small patches; presence checked by build hash and `--version`) |

## Direction checks
| claim | expected if it held | measured | |
|---|---|---|---|
| no overlap makes the default repeatable (H2b) | Q ≥ 0.99 | 0.539, 0.309 | rejected |
| the poll timed out (H2a) | P20 ≥ m_P + 0.5 s | 2.43, 2.44 s (m_P 2.465) | rejected |

## Disagreements recorded, not resolved
- **The Q and poll results agree with no single hypothesis**: Q and P20 together match H1's prediction, M9-24 does not.
  Recorded as unexplained.
- **The "@" rise in the first pass of both patches.** Unexplained; not tested.

## Blocked / needs a decision
None for this run. The mechanism is open; by the agreed time box no further mechanism run is planned without a new decision.

## What I could not verify
- **Whether laptop load mattered.** The Mac ran the FaultExplainer runs throughout; the same-session control B0_a (2.33 s)
  equals M9-23's and M9-24's pinned medians (2.32–2.36 s), so the effect on latency looks small.
- **The HMX store behaviour itself.** Nothing here observes VTCM contents directly.

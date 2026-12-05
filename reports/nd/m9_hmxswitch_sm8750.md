# nd module 9, amendment M9-37 / is it the HMX switch? Micro-batch 4 against 5, v79: report

## Status
DONE. Amendment M9-37 (`reports/nd/m9_cause_prereg.md`, fixed about 18:59 on 15 Nov, before any run; secondary measure
added about 20:45, before any M9-37 call).
- **When:** 2026-11-16, 02:15–04:15 laptop time. **Board:** SM8750 `1d9c8f40`, pinned 99b95488c, 6 HVX threads.
- **Reading: 1, "the HMX switch".** Both 4-row arms 1.000; both 5-row arms ≤ 0.004. As expected.

Synthetic plant data. Data: `results/nd/m9_hmxswitch_sm8750/`.

## Results
Llama 3.2 3B Q4_0, 20 prompts × 5, first 2 calls set aside. Every lane log reads `hwinfo: threads 6, hvx 6, hmx 1` and
the arm's `n_ubatch` (validity: pass, 4 / 4 arms).

| arm | `-ub` | bit-identical share (primary) | share, passes 1–4 (secondary) | odd calls (secondary) | prompts varying | reply pairs differing | failed calls | median call | chip °C |
|---|---|---|---|---|---|---|---|---|---|
| UB4_a | 4 | **1.000** | 1.000 | 0 | 0 / 20 | 0 / 192 | 0 | 16.81 s | 33.0 → 83.4 |
| UB5_a | 5 | **0.004** | 0.003 | 71 | 20 / 20 | 34 / 188 | 1 | 10.80 s | 33.4 → 88.4 |
| UB5_b | 5 | **0.000** | 0.000 | 72 | 20 / 20 | 24 / 192 | 0 | 10.77 s | 34.9 → 88.0 |
| UB4_b | 4 | **1.000** | 1.000 | 0 | 0 / 20 | 0 / 192 | 0 | 16.79 s | 34.6 → 83.4 |

Odd calls = calls whose full token record differs from the most common record of the same prompt (`bench.nd_tune odd`,
Shubham's counter from `de1289f`). Per-call listings: UB5_a first odd calls 4, 8, 9, 11, 13, …; UB5_b 2, 3, 4, 5, 6, …:
the differences start at once and run through the session, so this is per-call variation, not a late shift.

## Reading (as registered)
- **Reading 1, "the HMX switch":** UB4 ≥ 0.99 in both passes (1.000, 1.000) and UB5 < 0.95 in both (0.004, 0.000).
- **Expected:** 1. Met.

## What it means, in plain words
1. **One row decides it.** With everything else fixed (6 threads, same build, same prompts), batches of 4 rows are
   bit-identical in 200 calls and batches of 5 rows are not repeatable at all. In the pinned code a multiply uses HMX only
   above 4 rows (`HTP_MM_HMX_MIN_NROWS`). So the variation appears **exactly where HMX switches on**.
2. This adds to M9-33 (1 row 100%, 8 rows 0%) and the HVX-copy result (M9-22): the fault needs **HMX output plus more
   than one HVX thread**.
3. **HMX is what makes prompts fast:** 5-row batches took 10.8 s per call against 16.8 s for 4-row batches (HVX only).
   Turning HMX off is not a practical fix; fewer threads or the wait is.

## Post hoc, labelled
- **No "@" garbage in any arm** (the 8-row arms of M9-33 had 16 and 19). One UB5_a call failed (no tokens).

## Verification
| step | result |
|---|---|
| ran it | 4 arms, 400 calls, 1 failed (UB5_a) |
| self-tests | `bench.nd_probs` and `bench.nd_tune` tests unchanged (`tests/test_nd_tune.py` 11 pass) |
| independent re-derivation | odd calls counted by hashing full token records per prompt (`odd_calls`, not `analyse`): 0 in both UB4 arms, 71 / 72 in the UB5 arms; agrees with shares 1.000 and ≈ 0 |
| mutation check | not applicable (no new code) |

## Disagreements recorded, not resolved
- None with the registered expectation. The 5-row share (≈ 0%) is lower than the default `-ub` run of M9-8 at 6
  threads (0.5 / 0%); about the same.

## Blocked / needs a decision
- None from this run. **Open for the paper:** whether a single-op test at 5 rows reproduces it (single ops alone have
  not varied on this chip, M9-26 / M9-30).

## What I could not verify
- That the 4→5 change acts only through the HMX path. `-ub` also changes how the prompt is cut into batches; the code
  reading says the HMX threshold is the only kernel-side branch at 4/5 rows, not checked by instrumenting the kernel.

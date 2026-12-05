# nd module 9, amendment M9-36 (E2) / energy along the thread curve, fuel-gauge readings, v79: report

## Status
DONE. Amendment M9-36 (`reports/nd/m9_cause_prereg.md`, fixed before any run), from Shubham's handoff
(`paper_nd/HANDOFF_ENERGY_NEXT.md`, E2). Method of `reports/nd/energy_fuelgauge_prereg.md`, unchanged (as M9-34).
- **When:** 2026-11-16, 00:23–02:02 laptop time. **Board:** SM8750 `1d9c8f40`, pinned 99b95488c.
- **Label (registered):** every energy number below is a **fuel-gauge reading (failed validity probe)** on a dev board
  with an emulated battery. It is not the board's energy. Human decision (relayed from the TA): report as read.

Synthetic plant data. Data: `results/nd/m9_energy_threads_sm8750/` (`result.json` from
`energy_fuelgauge_sm8750/analysis.py --arms N1,N2,N3,N4,N5,N6,C`).

## Results
Llama 3.2 3B Q4_0; 20 prompts × 3 = 60 calls per arm; 2 warm-up calls, 30 s idle, calls, 30 s idle. One pass, arms
run in the order N4, N1, N6, C, N3, N5, N2. Each lane log's `hwinfo` matched the arm's thread count.

| arm | calls ok | bit-identical share | reply pairs differing | median call | time vs N6 | gross J per call | above-idle J per call | idle W | step W | chip °C |
|---|---|---|---|---|---|---|---|---|---|---|
| N1 | 60 | 1.000 | 0 / 56 | 4.80 s | 2.19× | −0.101 | −0.006 | −0.018 | −0.001 | 32.3 → 46.9 |
| N2 | 60 | 1.000 | 0 / 56 | 2.86 s | 1.31× | −0.062 | −0.011 | −0.016 | −0.004 | 34.2 → 53.0 |
| N3 | 60 | 1.000 | 0 / 56 | 2.40 s | 1.10× | −0.048 | +0.001 | −0.019 | +0.001 | 33.8 → 53.8 |
| N4 | 60 | 1.000 | 0 / 56 | 2.24 s | **1.03×** | −0.037 | +0.014 | −0.021 | +0.006 | 36.5 → 53.8 |
| N5 | 60 | 0.917 | 0 / 56 | 2.20 s | 1.01× | −0.043 | +0.011 | −0.023 | +0.005 | 34.9 → 53.8 |
| N6 (default) | **56** | 0.169 | 3 / 49 | 2.19 s | 1× | −0.055 | −0.015 | −0.016 | −0.006 | 32.6 → 53.4 |
| C (CPU lane) | 60 | 1.000 | 0 / 56 | 7.07 s | 3.23× | −0.127 | +0.040 | −0.023 | +0.006 | 33.0 → 56.1 |

**The registered analysis flags every arm as below the gauge's resolution** (the step between calls and idle is
under 0.01 W in every arm; idle noise 0.014–0.020 W).

**Ratios of gross J per call (signs dropped, as the handoff allows):** N1/N6 1.84, N2/N6 1.13, N3/N6 0.87, N4/N6 0.67,
N5/N6 0.78, C/N6 2.31; N1/C 0.80, N3/C 0.38. **Above-idle ratios change sign** (for example N4/N6 −0.93, C/N6 −2.71).

## Reading (as registered: reported, no pass/fail)
- **No energy claim is possible from these readings.** Every arm is below the gauge's resolution. Gross J per call is
  mostly idle-level draw times call duration, so it tracks the time column by construction (N1 and C are high because
  their calls are long).
- **The shares repeat the thread table** (M9-8: 100 / 100 / 100 / 96–100 / 57–67 / 0–0.5%): 1–4 threads 1.000,
  5 threads 0.917, default 0.169.

## What it means, in plain words
1. **The fuel gauge on these dev boards still cannot tell settings apart.** Seven more arms repeat M9-34.
2. **The time curve is real and measured:** on this chip, 4 threads are repeatable at about +3% per call, 3 threads
   +10%, 1 thread about 2.2×; the CPU lane 3.2×.
3. **The default (6 threads) had 4 failed calls of 60** in this arm, as N6_a in M9-34 (15 of 60).

## Verification
| step | result |
|---|---|
| ran it | 7 arms, 420 calls, 4 failed (all in N6); 1,790 gauge samples in the last arm |
| self-tests | `analysis.py --selftest`: 8 passed (unchanged since M9-34) |
| independent re-derivation | median call per arm recomputed from the raw `.jsonl` latencies by a separate script (scratchpad `read_arms.py`, calls after the first 2): N1 4.78 s against the analysis's 4.80 s (0.4%; the analysis uses the gauge window's calls), N6 2.19 against 2.19, C 7.07 against 7.07 |
| mutation check | not applicable (no new analysis code; the arm list only) |

## Disagreements recorded, not resolved
- **The TA's decision to report fuel-gauge readings against the validity probe's FAIL.** Both recorded; label kept.
- **N3 time here 1.10× against M9-34's 1.07×** (2.40 s in all three arms; the difference is the N6 median, 2.19 here
  against 2.23–2.26 in M9-34). Not explained; immaterial to any reading.

## Blocked / needs a decision
- **An instrument for energy** (external meter, or a retail phone with power counters), as M9-34.

## What I could not verify
- Whether any small difference in the readings reflects real power.
- The single pass: arm order and chip state are confounded with the setting (registered as one pass).

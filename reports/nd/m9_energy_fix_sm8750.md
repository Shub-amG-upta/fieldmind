# nd module 9, amendment M9-34 (E1) / the energy cost of the fix, fuel-gauge readings: report

## Status
DONE. Amendment M9-34 (`reports/nd/m9_cause_prereg.md`, fixed `850c933` before any run), from Shubham's handoff
(`paper_nd/HANDOFF_ENERGY_NEXT.md`, E1). Method of `reports/nd/energy_fuelgauge_prereg.md`, unchanged.
- **When:** 2026-11-15, 21:04–22:26 laptop time. **Board:** SM8750 `1d9c8f40`.
- **Label (registered):** every number below is a **fuel-gauge reading (failed validity probe)** on a dev board with an
  emulated battery. It is not the board's energy. Human decision (relayed from the TA): report the readings as read.

Synthetic plant data. Data: `results/nd/m9_energy_fix_sm8750/` (`result.json` from `energy_fuelgauge_sm8750/analysis.py`).

## Results
Llama 3.2 3B Q4_0; 20 prompts × 3 = 60 calls per arm; 2 warm-up calls, 30 s idle, calls, 30 s idle.

| arm | build / setting | calls ok | median call | gross J per call | above-idle J per call | idle W | step W | chip °C |
|---|---|---|---|---|---|---|---|---|
| N6_a | pinned, 6 threads | **45 / 60** | 2.26 s | −0.057 | −0.013 | −0.016 | −0.005 | 34.9 → 54.9 |
| W6_a | wait build, 6 threads | 60 | 2.72 s | −0.067 | −0.003 | −0.022 | −0.001 | 33.0 → 55.3 |
| N3_a | pinned, 3 threads | 60 | 2.40 s | −0.033 | +0.017 | −0.020 | +0.007 | 33.4 → 54.6 |
| N3_b | pinned, 3 threads | 60 | 2.42 s | −0.050 | −0.010 | −0.015 | −0.004 | 33.8 → 54.6 |
| W6_b | wait build, 6 threads | 60 | 2.74 s | −0.064 | −0.004 | −0.020 | −0.002 | 35.3 → 55.7 |
| N6_b | pinned, 6 threads | 60 | 2.23 s | −0.041 | −0.006 | −0.015 | −0.003 | 35.7 → 56.5 |

**The registered analysis flags every arm as below the gauge's resolution** (its readability rule; the step between
calls and idle is under 0.01 W in every arm, against about 0.5 W needed).

**Ratios of gross J per call (signs dropped, as the handoff allows), pass a / pass b:**

| ratio | pass a | pass b | both on the same side of 1? |
|---|---|---|---|
| W6 / N6 (the fix against the default) | 1.18 | 1.54 | yes (> 1) |
| N3 / N6 (the safe count against the default) | 0.58 | 1.20 | **no** |
| W6 / N3 (the fix against the safe count) | 2.04 | 1.28 | yes (> 1) |

## Reading (as registered: reported, no pass/fail)
- **W6/N6 and W6/N3 agree across passes (> 1); N3/N6 does not.**
- **These ratios cannot carry a claim.** Every arm is below the gauge's resolution by the registered rule. "Gross J per
  call" is mostly idle-level draw multiplied by the call's duration, so the wait build's longer calls (+21% median)
  produce a higher gross figure largely by construction. The "above idle" figures change sign from arm to arm.

## What it means, in plain words
1. **On these dev boards the fuel gauge cannot tell the settings apart.** This repeats the 14 Nov finding with six more
   arms.
2. **The time costs are real and measured:** the wait build is +21% per call (2.72–2.74 s against 2.23–2.26 s); 3
   threads +7% (2.40–2.42 s).
3. **An energy claim needs another instrument** (an external meter, or a retail phone with power counters).

## Post hoc, labelled
- **N6_a had 15 failed calls of 60** (default 6 threads, the race; the other arms had none). Its per-call figures use
  the 45 ok calls.

## Verification
| step | result |
|---|---|
| ran it | 6 arms, 360 calls, 15 failed (all in N6_a); 1,295–1,701 gauge samples per arm |
| self-tests | `analysis.py --selftest`: 8 passed; with the arm list as an argument it reproduces the committed 14 Nov `result.json` exactly |
| independent re-derivation | median call times recomputed from the raw `.jsonl` (not the analysis): as in the table |
| mutation check | not applicable (no new analysis code beyond the arm list, checked by reproduction) |

## Disagreements recorded, not resolved
- **The TA's decision to report fuel-gauge readings against the validity probe's FAIL.** Both are recorded; the label
  stays on every number.

## Blocked / needs a decision
- **An instrument for energy** (external meter, or a retail phone). Without it, the paper reports time costs and states
  that energy could not be measured on these boards.

## What I could not verify
- Whether any of the small differences reflects real power. The gauge's resolution does not allow it.

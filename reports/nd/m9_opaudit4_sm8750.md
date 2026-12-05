# nd module 9, amendment M9-40 / one multiply alone, either side of the HMX switch, 500 runs per case, v79: report

## Status
DONE. Amendment M9-40 (`reports/nd/m9_cause_prereg.md`, committed `b31e770` 09:55:38, before the first call at
09:55:50; time in the text corrected in `6491a57`).
- **When:** 2026-11-16, 09:55–10:27 laptop time. **Board:** SM8750 `1d9c8f40`, package `pin-6afix` (harness
  `63ec5dac9`), sha256 checked against the laptop copy before the first arm.
- **Reading: 2, "not in one op".** All four cases "very rare": **0 odd runs of 4,000.** As expected.

Data: `results/nd/m9_opaudit4_sm8750/` (`probe.txt`, the four arm files, `rates.json`).

## Results
Q4_0 × f32 MUL_MAT, m = 4096, k = 14336; validity probe 4 / 4 cases (pass). `bench.nd_opaudit rates`:

| n (rows) | HMX used? | odd runs, 6 threads (D_a + D_b) | odd runs, 1 thread (T1_a + T1_b) | p | reading |
|---|---|---|---|---|---|
| 3 | no | 0 / 500 | 0 / 500 | 1.0 | very rare |
| 4 | no | 0 / 500 | 0 / 500 | 1.0 | very rare |
| 5 | yes | 0 / 500 | 0 / 500 | 1.0 | very rare |
| 8 | yes | 0 / 500 | 0 / 500 | 1.0 | very rare |

Each arm took 15–28 s; the chip stayed at 31–45 °C.

## What it means, in plain words
1. **A single multiply that uses HMX, run alone 500 times at 6 threads, never varied.** In the full model, the same
   switch (4 → 5 rows, M9-37) takes the share from 1.000 to about 0.
2. So the fault **needs more than one multiply on HMX and HVX**: back-to-back work in a full graph. This repeats M9-30
   (10 runs per case, 0 of 5,250) at 50× the runs, now at both sides of the switch.
3. A single-op reproduction for the upstream issue is not available on this chip; the model-level test is.

## Verification
| step | result |
|---|---|
| ran it | probe + 4 arms, 16 REPEAT lines, every `GROUP_END rc=0` |
| self-tests | `bench.nd_opaudit` tests unchanged (M9-S6c3: 7 pass) |
| independent re-derivation | `differing_runs` read straight from the 16 raw REPEAT lines with grep (not `nd_opaudit`): 0 in all 16; `max_bytes_differing` 0 in all |
| mutation check | not applicable (no new code) |

## Disagreements recorded, not resolved
- None with the expectation. Against M9-S6c3 (SM8650: 11 / 4,000 pooled at default over K-quant and Q4_0 shapes),
  this chip shows 0 / 2,000 at default for Q4_0. Different chips, different case sets; not compared further.

## Blocked / needs a decision
- None.

## What I could not verify
- Whether a short sequence of HMX multiplies (two or more back to back) varies. The harness runs one op per graph. A
  test with a small chain would need a new harness mode and a new amendment.
- The harness pauses between runs (as in M9-S6c3); a fault that needs no pause cannot show here.

# Fuel-gauge readings on the SM8750 (the TA's method): report

## Status
DONE. Pre-registered in `reports/nd/energy_fuelgauge_prereg.md` (committed `436a431` before any run).
- **When:** 2026-11-14, 13:20–13:49 laptop time.
- **Board:** SM8750 `1d9c8f40`; pinned build 99b95488c; Llama 3.2 3B Q4_0.

**Every number below is a fuel-gauge reading from a gauge that failed its validity probe** (Shubham's probe, `fieldmind-bc`
`719a0da`: +0.030 W under full load on all 8 CPU cores). None of them is the board's energy.
- **HUMAN DECISION (14 Nov):** "just measure the energy using the given method. it's fine".

Synthetic plant data; only model calls run on the board. Data: `results/nd/energy_fuelgauge_sm8750/`.

## Method (as pre-registered)
- **Logger:** on the board as root (`su 0`), it reads `/proc/uptime`, `battery/current_now` and `voltage_now` in a loop
  with `sleep 0.1`. That gives about 7 samples per second; the gauge's own value changes about every 1.8 s.
- **Per setting:** 2 warm-up calls (not measured), 30 s idle, 20 calls back to back, 30 s idle.
- **Clock:** board uptime mapped to laptop time at the start and end of each setting. The two offsets agree within
  0.007–0.012 s, against a 0.2 s limit.
- **Power** = current × voltage, as reported (µA × µV × 10⁻¹² W), with no sign change.

## Results
| setting | calls | median call | call window | mean P in calls | idle P | idle noise | step | per call: total / above idle | reading |
|---|---|---|---|---|---|---|---|---|---|
| N6: NPU, 6 HVX threads | 20 / 20 | 2.10 s | 45.9 s | −0.029 W | −0.020 W | 0.020 W | **−0.009 W** | −0.066 J / −0.020 J | below the gauge's resolution |
| C: CPU lane | 20 / 20 | 6.78 s | 137.9 s | −0.018 W | −0.015 W | 0.016 W | **−0.003 W** | −0.125 J / −0.021 J | below the gauge's resolution |
| N3: NPU, 3 HVX threads | 20 / 20 | 2.22 s | 48.2 s | −0.021 W | −0.025 W | 0.018 W | **+0.004 W** | −0.050 J / +0.010 J | below the gauge's resolution |

- **Readable** would need a step ≥ 0.5 W and ≥ 5 × the idle noise. The largest step measured, in either direction, is
  0.009 W: 55× below the floor, and smaller than the idle noise in every setting.
- **Chip temperature, before → after:** N6 34.6 → 46.9 °C; C 35.3 → 53.8 °C; N3 34.9 → 47.6 °C. Lane logs confirm
  `hvx 6` (N6) and `hvx 3` (N3).

### Ratios (all printed with the pre-registered label)
| ratio | per call, total | per call, above idle | status |
|---|---|---|---|
| N6 / C | 0.53 | 0.96 | not meaningful: an arm is below the gauge's resolution |
| N3 / C | 0.40 | −0.46 | not meaningful: an arm is below the gauge's resolution |
| N3 / N6 | 0.76 | −0.48 | not meaningful: an arm is below the gauge's resolution |

**The above-idle ratios change sign between settings, which a real energy ratio cannot do.** They are ratios of noise.

## Pre-registered reading
**Every setting is "below the gauge's resolution", so no ratio is meaningful.**
- **Expected (stated before):** exactly this. **Held.**

## What it means, in plain words
1. **The TA's method gives no usable energy number on this board.** The gauge does not move when the NPU or the CPU
   works:
   - the CPU ran inference for 138 s and heated the chip by 18 °C, and the gauge read 0.003 W *below* idle;
   - the readings are negative throughout. The battery is an emulated "Debug_Board", and the board runs from an external
     supply, so this gauge is not in the board's power path.
2. **So "the NPU uses X× the energy of the CPU" cannot be said from this data.** Any ratio here is a ratio of noise. The
   one that looks plausible (N6/C 0.53) only *looks* plausible: the same data gives 0.96 by the other route, and the other
   ratios give negative values.
3. **The method itself is not at fault.** It works where the gauge measures the real current, as on a phone running on its
   own battery (the TA's 2.52× NPU vs CPU result comes from such a device). On this board energy needs an external meter
   on the DC input. `bench/energy.py` in `fieldmind-bc` is ready for one.
4. **For the paper: no energy claim.** The run is reported as a negative methods result, if at all: *"on-board fuel-gauge
   readings on the SM8750 development board do not follow load (step ≤ 0.009 W, against ≥ 0.5 W needed)"*.

## Verification
| step | result |
|---|---|
| ran it | 3 settings, 60 calls, 0 failed; 760 / 1,418 / 773 gauge samples; clock offsets within 0.012 s |
| self-tests | `analysis.py --selftest` 8 pass |
| independent re-derivation | mean power in the call window by the simple mean of the samples (no time weighting) against the trapezoid rule: N6 −0.0307 vs −0.0288 W (6.6%); C −0.0181 vs −0.0181 W (0%); N3 −0.0205 vs −0.0209 W (1.9%). Either way, every step is far below 0.5 W |
| mutation check | corrupting the µA × µV scale (10⁻¹² → 10⁻⁹) fails 4 of 8 self-tests (before the run; commit `baa8dfd`) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| mean P in calls ≥ idle, N6 | ≥ | −0.0288 vs −0.0202 W | **FAIL** |
| mean P in calls ≥ idle, C | ≥ | −0.0181 vs −0.0152 W | **FAIL** |
| mean P in calls ≥ idle, N3 | ≥ | −0.0209 vs −0.0248 W | OK (inside the noise) |
| NPU faster than CPU | N6 < C | 2.10 vs 6.78 s | OK |
| 3 threads slower than 6 | N3 > N6 | 2.22 vs 2.10 s | OK |

The two failed direction checks are what a gauge that does not see the load produces: up or down by chance. That is
the finding, not a fault in the code. Stop rule 3 is noted; nothing downstream depends on these values.

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| SCALE | 10⁻¹² | DERIVED: µA × µV → W | – | every power value |
| MAX_GAP_S | 5 s | DESIGN, as `fieldmind-bc` `bench/energy.py` | 1–10 s | which windows are refused; none was |
| SETTLE_S | 2 s | pre-registered | – | idle samples kept |
| FLOOR_W, K_NOISE | 0.5 W, 5 | pre-registered (the probe's floor) | – | readable or not |

## Disagreements recorded, not resolved
- **The TA's suggestion against this result:** the TA expected the fuel gauge to give energy ratios. On this board it
  cannot: shown here and by the probe. Both sides are recorded; no number is reported.

## Blocked / needs a decision
- **Energy for the paper** needs an external power meter on the board's DC input (human, 13 Nov: possibly in about 2
  weeks). Until then, no energy claim.

## What I could not verify
- **Whether another on-board sensor follows load:** the PMIC `iin` / `ichg_fb` channels read about 0.2 mA and −158 mA,
  and the board has no PowerStats service for Perfetto power rails. Not tested.

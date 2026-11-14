# Fuel-gauge energy readings on the SM8750 (the TA's method): pre-registration

Written 2026-11-14 12:45 laptop time, before any code for it is run on the board. Board SM8750 `1d9c8f40`.

## Why, and the human decision
- **The TA's method:** poll `/sys/class/power_supply/battery/current_now` and `voltage_now` on the board every 100 ms
  while inference runs; mark the inference window; integrate.
- **Known limit, measured before:** Shubham's power probe (`fieldmind-bc`, `results/power_probe/20261114_112709`, commit
  `719a0da`) gave **FAIL** on this board. Full load on all 8 CPU cores moved the gauge by only +0.030 W; idle noise is
  0.024 W; the gauge updates about every 2 s; Android reports the battery as `Debug_Board`.
- **HUMAN DECISION (2026-11-14, after being told the above):** "just measure the energy using the given method. it's fine".
- **So every number from this run is labelled "fuel-gauge reading (failed validity probe)".** It is not called the
  board's energy anywhere, and it does not go into the paper without that label.

## Arms (one pass, this order)
Llama 3.2 3B Q4_0 (`Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`), pinned build 99b95488c, the standard lane flags.

| arm | lane | setting |
|---|---|---|
| N6 | NPU | default (6 HVX threads) |
| C | CPU | the CPU lane as always (`--device none -ngl 0 -t 6`) |
| N3 | NPU | `GGML_HEXAGON_NHVX=3` (the repeatable setting, M9-8) |

## Each arm
1. **Cooling:** the queue's rule (at least 10 min since the last board job, `cpu_max_c` ≤ 36.0 °C).
2. **Start the lane.** Two warm-up calls: `reports/data/nd_m9_first3.json` × 1, kept apart, never scored, never
   measured (the cold-start effect, M9-9).
3. **Start the logger on the board** (root through `su 0`, not `adb root`):
   - one sample every 100 ms: `/proc/uptime`, `current_now`, `voltage_now`;
   - it stops on a stop file (the `kill` problem seen in the probe script).
4. **Phases:** 30 s idle (the lane loaded, no call), then 20 calls (`reports/data/nd_m9_first20.json` × 1 rep, one
   after another), then 30 s idle.
5. **Clock:** the board's uptime is mapped to laptop time by reading it over `adb`, between two laptop timestamps, at
   the start and at the end of each arm. The two offsets must agree within 0.2 s, or the arm gets no number.

## Quantities (fixed now)
- **Power of a sample:** P = `current_now` × `voltage_now` × 10⁻¹² W, as reported (µA × µV), with **no sign change**. In
  the probe, load moved the reading up.
- **Gross energy of the call window:** trapezoid over the samples, from the first call's start to the last call's end
  (laptop time). It refuses a gap of more than 5 s (as `bench/energy.py` in `fieldmind-bc`).
- **Idle level:** the mean of P over both idle windows, 2 s settling dropped after each phase change. **Idle noise:** the
  standard deviation of those idle samples.
- **Step:** the call window's mean P minus the idle level.
- **Energy above idle:** step × window length.
- **Per call:** both energies divided by the number of calls that returned.
- **Ratios:** N6 / C, N3 / C and N3 / N6, for gross per call and above-idle per call.

## Reading (fixed now)
- **Per arm, "readable":** step ≥ 0.5 W (the probe's floor) **and** step ≥ 5 × idle noise. Otherwise the arm is
  "**below the gauge's resolution**".
- **A ratio is reported as a ratio only when both of its arms are readable.** Otherwise it is printed with the label
  "**not meaningful: an arm is below the gauge's resolution**".
- **Expected (a guess, stated now):** every arm is below resolution (a step of about 0.03 W or less, as in the probe), so
  no ratio is meaningful.

## Direction checks (stated now)
- The call window's mean P ≥ the idle level, in each arm.
- NPU calls are faster than CPU calls (median call N6 < C).
- N3 calls are slower than N6 calls (M9-8: 2.5 s against 2.3 s).

## Data
`results/nd/energy_fuelgauge_sm8750/`. Driver `results/nd/run_energy_sm8750.sh`; analysis
`results/nd/energy_fuelgauge_sm8750/analysis.py`.
The run goes after M9-18 and before M9-17; M9-17's driver waits for it.

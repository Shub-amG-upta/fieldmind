# Fuel-gauge power and energy on the SM8650: plan and readings

**Instruction (advisor, 14 Nov 2026 12:18, relayed by Shubham):** "use that data itself as the power". So power here is
`/sys/class/power_supply/battery/current_now × voltage_now` (µA × µV × 10⁻¹² W), as read, with no sign change. This
follows the TA's method (Phase Matters §2.3) and Gagan's SM8750 run (nd-paper `9c814bb`).

## Plan (written before the run)
- **Board:** QIDK SM8650 `ab8f6592`, pinned llama.cpp `99b95488c`, Llama 3.2 3B. NPU lane at 2 HVX threads (as in the
  H5 runs); CPU lane default.
- **Per arm** (Gagan's method, unchanged):
  1. warm-up calls, not measured;
  2. the logger starts as root, about every 100 ms;
  3. 30 s idle, then the calls back to back, then 30 s idle;
  4. clocks synced (board uptime ↔ laptop) at the start and end.
- **Cooling:** at least 300 s between arms and CPU ≤ 35.6 °C (measured idle + 5), at most 900 s.
- **Arms:**

  | arm | lane | model | calls |
  |---|---|---|---|
  | W4 | NPU | 4-bit | one-word check, first 25 TEP requests (94 calls) |
  | W8 | NPU | 8-bit | the same 94 calls |
  | R4 | NPU | 4-bit | ranking call (original diagnostician prompt), first 15 set H requests |
  | R8 | NPU | 8-bit | the same 15 ranking calls |
  | CW4 | CPU | 4-bit | one-word check, first 8 TEP requests (30 calls) |

- **Figures per arm:** mean power during calls; idle power; step (calls minus idle); energy in the window; energy per
  call, gross and above idle; median call time. Ratios per call: W8/W4, R4/W4, R8/R4, CW4/W4.
- **Analysis:** `results/power_fg_sm8650/analysis.py`, Gagan's script with only the arm list changed. Its readability
  flag is kept and reported beside every number; it does not hide any number.
- **Tools:** driver `results/power_fg_sm8650/run.sh`, logger `fg_log.sh` (Gagan's, unchanged).
- **Checks:** analysis selftest 8 of 8 passed. Mutations caught: the units scale (4 tests fail) and a swapped ratio pair
  (error).

## Readings (run 2026-11-14 18:36–19:10, laptop time; analysed with `analysis.py`, unchanged after the run)
All 5 arms ran, every call ok, clock offsets agree within 0.003–0.010 s. Power = current_now × voltage_now as read (no sign
change). Full output: `results/power_fg_sm8650/result.json`; raw samples `results/power_fg_sm8650/<arm>.csv`.

| arm | what | calls | median call | mean power in calls | idle power | step | energy in window | energy per call (gross) | energy per call above idle |
|---|---|---|---|---|---|---|---|---|---|
| W4 | NPU 4-bit, one-word | 94 | 0.756 s | −0.0509 W | −0.0480 W | −0.0029 W | −3.60 J | −0.0382 J | −0.0022 J |
| W8 | NPU 8-bit, one-word | 94 | 0.728 s | −0.0504 W | −0.0500 W | −0.0004 W | −3.42 J | −0.0364 J | −0.0003 J |
| R4 | NPU 4-bit, ranking | 15 | 3.693 s | −0.0503 W | −0.0463 W | −0.0040 W | −3.12 J | −0.2080 J | −0.0166 J |
| R8 | NPU 8-bit, ranking | 15 | 3.927 s | −0.0537 W | −0.0451 W | −0.0086 W | −3.23 J | −0.2151 J | −0.0344 J |
| CW4 | CPU 4-bit, one-word | 30 | 3.781 s | −0.0540 W | −0.0490 W | −0.0050 W | −6.12 J | −0.2038 J | −0.0187 J |

Idle noise (SD) 0.0115–0.0133 W. `analysis.py` marks every arm "below the gauge's resolution" (its rule: step ≥ 0.5 W and
≥ 5× noise).

**Ratios per call (as computed):**

| ratio | gross | above idle |
|---|---|---|
| W8 / W4 (8-bit vs 4-bit, one-word) | 0.953 | 0.136 |
| R4 / W4 (ranking vs one-word) | 5.445 | 7.545 |
| R8 / R4 (8-bit vs 4-bit, ranking) | 1.034 | 2.072 |
| CW4 / W4 (CPU vs NPU, one-word) | 5.335 | 8.500 |

**Read alongside:**
- The power during calls (−0.050 to −0.054 W) is about the same as at idle (−0.045 to −0.050 W) in every arm. The
  gross energy per call therefore tracks call time: for example, R4 / W4 = 5.4 for energy against 4.9 for median time.
- **Gagan's SM8750 readings, same method** (nd-paper `reports/nd/energy_fuelgauge_sm8750.md`), gross energy per call:
  NPU 6 threads −0.066 J, CPU −0.125 J, NPU 3 threads −0.050 J; steps −0.009 / −0.003 / +0.004 W.

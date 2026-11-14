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

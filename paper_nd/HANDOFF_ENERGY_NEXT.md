# Energy: the next measurements (for Gagan's next energy run; Shubham's side does the SM8650 twins)

*Written 2026-11-15, about 17:40, on Shubham's request.*

**Human decision (15 Nov, Shubham relaying the TA):** energy is reported from the fuel-gauge readings **as read**
(`current_now × voltage_now`, TA's method), without re-arguing them. Use total energy per call; ratios are the same
whatever the sign. Method: **`reports/nd/energy_fuelgauge_prereg.md`, unchanged**:
- logger `results/nd/energy_fuelgauge_sm8750/fg_log.sh`, analysis `analysis.py`, driver `results/nd/run_energy_sm8750.sh`;
- 2 warm-up calls, 30 s idle, the calls, 30 s idle, clock sync at both ends.

## What the paper has now
| board | settings measured | per call |
|---|---|---|
| SM8750 | NPU 6 threads, NPU 3 threads, CPU (20 calls each) | 0.066 / 0.050 / 0.125 J |
| SM8650 | NPU 4-bit / 8-bit (one-word and ranking), CPU 4-bit | 0.036–0.215 J (`fe-baseline` 71293e3) |

## What is missing, in priority order

### E1 (SM8750, Gagan): the energy cost of the fix. Most important
The paper's fix is the 100 µs wait. Its time cost is known (18–23%, A10), its energy cost is not.

| arm | build | setting |
|---|---|---|
| N6 | pinned 99b95488c | default 6 HVX threads (the varying control) |
| W6 | wait build f7a381369 (`pin-swait`, already on the SM8750) | default 6 threads |
| N3 | pinned | `GGML_HEXAGON_NHVX=3` (the safe thread count) |

- **Order:** N6, W6, N3, N3, W6, N6 (two passes, palindromic, as the other runs).
- **Calls:** `reports/data/nd_m9_first20.json` × 3 reps = 60 calls per arm.
  - DESIGN, range 20–100: the window grows from about 46 s to about 2 min, so the gauge (one new value every ~1.8 s)
    updates about 70 times per arm instead of about 25.
- **Ratios to report:** W6 / N6 (energy cost of the fix), N3 / N6 (energy cost of the safe count), W6 / N3 (fix
  against safe count).
- **Time:** about 6 arms × (2 min calls + 1 min idle + start) + cooling ≈ **1.5 h**.

### E2 (SM8750, Gagan): energy along the thread curve (#14 as written)
The tuner idea (plan 8.1) picks the largest safe thread count. The paper should show what each count costs.

| arms | setting |
|---|---|
| N1, N2, N3, N4, N5, N6 | pinned, `GGML_HEXAGON_NHVX=k` |
| C | CPU lane (reference) |

- **Order:** N4, N1, N6, C, N3, N5, N2 (one pass; mixed so heat does not follow k).
- **Calls:** 60 per arm, as E1.
- **Report:** energy per call against k, with the bit-identical share at the same k from M9-8 beside it.
- **Time:** about **1.5 h**.

### E3 (optional, SM8750): Qwen3 1.7B thread curve, as E2
Only if time allows: a second model on the same curve.

## Shubham's side (SM8650, we register and run these ourselves)
| run | arms | why |
|---|---|---|
| S-E1 | pinned 4 threads, wait build 4 threads, pinned 1 thread | the fix's energy on the second chip |
| S-E2 | 1, 2, 3, 4 threads + CPU | thread curve on v75 |
| S-E3 | Genie against llama.cpp NPU, same 20 prompts | the vendor runtime's energy (Genie is repeatable, #8) |

Queued on the SM8650 after the operation-map rerun (M9-S6c2), each fixed by commit before it runs.

## For each run
1. Write the amendment before the first call. Take the next free number from the end of
   `reports/nd/m9_cause_prereg.md`, or use a new `energy_*` file.
2. Same measures and table as `energy_fuelgauge_sm8750.md`.
3. Push the raw folder; either side may score it, by the registered rule.

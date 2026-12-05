# M9-S95 (7.1 / B1, the agent on the SM8750) and M9-S98 (hot pauses) — report

## Status
DONE (two runs, 19–20 Nov).
- **M9-S95: registered reading 1, "with the fix the agent repeats itself":** F_a vs F_b differ on **0 of 3,560 aligned ticks
  at every level, reply text included**. At the default, D_a vs D_b replies differ on **73 / 3,555 aligned ticks (2.1 %)**,
  reply rank-1 on 9; published top cause 0, top 3 on 5 ticks (one other replayed rule: top cause 6, top 3 30); right vs wrong 0.
- **M9-S98: no reading ("heat not reached").** The CPU heater reached cpu_max_c ≥ 85 °C in 1–8 s at every pass, but that was
  a hot spot on the CPU cores, gone within seconds of stopping: the HP passes started at **46–84 °C, the same as B's**
  (35–84 °C). By the registered validity (≥ 12 / 15 passes starting at ≥ 85.0 °C) 0 / 15 qualify in both HP arms; the
  driver's "15" counted the heater's peak, not the pass-start reading (G's error). The test did not separate heat from rest.
  Corrected design: **M9-S98b** (registered after this report, before any of its calls).

## M9-S95 (agent, m6's system and 18 dev episodes, date pinned; D 6 threads, F 3 threads)
| pair | aligned ticks | reply differs | reply rank-1 | published top cause | top 3 | right vs wrong |
|---|---|---|---|---|---|---|
| D_a vs D_b | 3,555 | **73** | 9 | 0 | 5 | 0 |
| **F_a vs F_b** | 3,560 | **0** | **0** | **0** | **0** | **0** |
| D_a vs F_a (reported, not a reading) | 3,560 | 101 | 4 | 0 | 5 | 0 |

Unusable model calls: D_a 1, F_a 0, F_b 0, **D_b 6** (validity asked for 0 or a single rerun with `--again`; not rerun — recorded).

## M9-S98 (pin-swait 100 µs, 6 threads, 300 calls per arm, date pinned)
| arm | condition | odd (first 100 / after) | pass-start cpu °C (first → last) |
|---|---|---|---|
| HP_a | heater before every pass | 15 (0 / 15) | 46.1 → 84.2 |
| B_a | back to back | 16 (0 / 16) | 35.3 → 82.6 |
| B_b | back to back | 13 (0 / 13) | 34.9 → 81.9 |
| HP_b | heater before every pass | 5 (0 / 5) | 46.5 → 81.9 |

Post hoc (not a reading): with temperatures matched, HP and B vary alike (20 vs 29); none of the four arms varied in its first
100 calls, all of which started below ~77 °C. Today's B arms peaked at 82–84 °C and varied less than M9-S86's (85–87 °C):
13–16 vs 37–40 per arm, in line with M9-S86's temperature table.

## Verification
| step | result |
|---|---|
| ran the module | `run_m9_s95.sh` to "M9-S95 done" (05:41:24, after the 21:05 pause); `run_m9_s98.sh` to "M9-S98 done"; `bench.nd_decisions` for the three pairs |
| self-tests | `tests/test_board_env.py`, `tests/test_nd_probs.py` passed this session |
| independent re-derivation | M9-S98 pass-start temperatures re-read from `*.passes.tsv` (column 3, not the heater column 4): 0 / 15 ≥ 85 °C in both HP arms, which is what voids the reading |
| mutation check | `nd_probs.jitter` mutation fails `test_jitter_and_far_off_calls` (this session; code unchanged) |

## Disagreements recorded, not resolved
- M9-S95 was paused mid-F_b for ST-1 (note 1; the partial set aside) and resumed; D_b had 6 unusable calls.
- M9-S98's heater design was wrong (spike, not sustained heat), and its validity count used the wrong column (G's errors).

## Blocked / needs a decision
None. M9-S98b heats until the NPU zone reaches 80 °C.

## What I could not verify
- Whether a sustained CPU-side heater can hold the NPU hot at all without load during the calls.

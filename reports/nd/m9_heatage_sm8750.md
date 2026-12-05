# M9-S86 (heat vs session age, 100 µs build, SM8750) and M9-S97 phone cell (1B long, SM8550) — report

## Status
DONE (two runs).
- **M9-S86: registered reading 3, "both help".** Pooled odd calls: **b = 77** (back to back), **p = 0** (cooling pause to
  ≤ 36 °C before every pass), **r = 33** (server restart every 60 calls). p ≤ b / 4 but r = 33 is not ≥ b / 2 = 38.5, so not
  reading 1 ("heat"); r is not ≤ b / 4, so not 2 ("session age"); both ≤ b / 2: reading 3. Post hoc, odd calls follow chip
  temperature closely (table below), and the restarts helped only a little (restart segments cool by a few °C).
- **M9-S97, phone (SM8550, 1B, 300 calls back to back per arm): reading 4, "rare at the default"**: b = 1 (B_b, call 283,
  at ~60 °C), c = 0. The phone never passed 65.3 °C.

## M9-S86 results (Llama 3.2 3B, `pin-swait` f7a381369, 6 threads, 20 prompts × 15 passes = 300 calls per arm, date pinned)

| arm | condition | odd (first 2 after each start set aside) | calls 1–100 / 101–300 | failed | cpu °C at last pass |
|---|---|---|---|---|---|
| B_a | back to back | 40 / 298 | 0 / 40 | 0 | 87.2 |
| P_a | cooling pause | 0 / 298 | 0 / 0 | 0 | 36.1 |
| R_a | restart / 60 calls | 15 / 290 | 0 / 15 | 0 | 86.1 |
| R_b | restart / 60 calls | 18 / 290 | 0 / 18 | 0 | 85.7 |
| P_b | cooling pause | 0 / 298 | 0 / 0 | 0 | ≤ 36 (pauses) |
| B_b | back to back | 37 / 298 | 0 / 37 | 0 | hot |

**Odd calls by cpu °C at pass start (all six arms, post hoc):** < 75 °C **0 / 864**; 75–80 1 / 116; 80–83 3 / 134 (2.2 %);
83–85 17 / 178 (9.6 %); > 85 **89 / 480 (18.5 %)**. No odd call in any arm's first 100 calls.

## M9-S97 phone results (Llama 3.2 1B, 300 calls back to back per arm, date pinned)

| arm | build | odd | failed | cpu °C first pass / max |
|---|---|---|---|---|
| B_a | pinned, 4 threads | 0 | 0 | 52.9 / 60.9 |
| C_a | pin-hmxcap, HMX 1 | 0 | 0 | 43.4 / 56.3 |
| C_b | pin-hmxcap, HMX 1 | 0 | 0 | 41.6 / 65.3 |
| B_b | pinned, 4 threads | **1** (call 283) | 0 | 45.3 / 61.8 |

## Verification
| step | result |
|---|---|
| ran the module | `run_m9_s86.sh` to "M9-S86 done" (19:24:05, after two unplug breaks); `run_m9_s97.sh sm8550` to "M9-S97 done (sm8550)" (19:32:24) |
| self-tests | `tests/test_board_env.py`, `tests/test_nd_probs.py` passed this session (16:0x) |
| independent re-derivation | odd calls recomputed per arm from the rows with the per-server-start set-aside (my own loop, then `odd_calls`): 40 / 0 / 15 / 18 / 0 / 37 = the driver's lines; phone 0 / 0 / 0 / 1 = the driver's |
| mutation check | `nd_probs.jitter` mutation fails `test_jitter_and_far_off_calls` (this session; code unchanged) |

## Validity
M9-S86: `hwinfo: threads 6` and f7a381369 in every lane log (R: 5 segments each); b = 77 ≥ 10. Phone: `hwinfo: threads 4`;
"nd hmxcap: HMX matmuls use 1" in both C logs. All rows of both runs carry date "26 Jul 2024".

## Direction checks
| claim | expected | measured | OK/FAIL |
|---|---|---|---|
| M9-S86 (guess "2 or 3") | 2 or 3 | 3 | OK |
| phone 1B (guess "2 or 4") | 2 or 4 | 4 | OK |

## Constants introduced
None (phone cooling 45.0 °C as M9-S96).

## Numbers that changed
None registered. For the paper: with the 100 µs build, **cooling between passes removes the late variation entirely
(0 / 596)**; restarts halve it; heat is the strongest predictor (post hoc). The 1B on v73 varies once in 600 default calls
at ≤ 62 °C.

## Disagreements recorded, not resolved
- **Reading 3 vs the post hoc heat pattern:** the registered rule says "both help"; the temperature table says heat. P's
  pauses also idle the NPU (registered limit), and R's restarts also let the chip cool a little; not separated.
- **Deviations (G):** M9-S86 was split by two unplugs (P_b's first try kept as a partial; board rebooted, date pinned
  throughout); **B_b started at 19:08, after the registered 19:00 no-start time** (the driver checked the clock at 18:58,
  before its cooling wait). The rule guarded the board's midnight (~20:27), which B_b's end (19:24) did not reach, and the
  date was pinned. Recorded, not excluded.
- Phone cell: the phone never got hot (≤ 65 °C), unlike the SM8750 (85 °C+); "rare on v73" is for this temperature range.

## Blocked / needs a decision
None.

## What I could not verify
- Whether idle time or temperature is the active ingredient in P (needs a hot pause, e.g. a CPU load during the pause).
- Board clock wrong; laptop times.

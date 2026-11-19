# M9-S89, M9-S90 and M9-S88 (SM8750, 19 Nov 10:08–13:32) — report

## Status
DONE (three runs, one board session, between the morning unplug and the afternoon unplug).
- **M9-S90 (v79 HMX-only cap 1): registered reading 1, "fixes it, faster than 3 threads".** C 0 / 0 of 20 prompts
  varying (share 1.000 / 1.000); D 19 / 19; T 0 / 0. **Cost: C / D = 2.361 / 2.235 = 1.06×**, against T / D = 2.507 / 2.235
  = 1.12×. With S's M9-S85 (v75, cap 1, 1.06×), **one HMX thread is a race-free fix on both chips at about 6 %.**
- **M9-S89 (3-thread fix, 300 calls per arm, date pinned): registered reading 1, "the fix holds over 300 calls with the date
  pinned"**: 0 odd of 596 calls (95 % upper bound 0.5 % per call), 0 / 0 prompts varying, 0 failed.
- **M9-S88 (S's registration; `pin-readcap` 14a6d2363, every reading-pass op capped at 3) on the SM8750:** C 16 / 17 of 20
  prompts varying (share 0.222 / 0.183), so **capping the whole reading pass at 3 does not fix it on v79**, while capping
  only the HMX phase at 1 does (M9-S90). Raw pushed; the registered reading is S's to score (his amendment).

## Results (Llama 3.2 3B Q4_0, NPU lane, 20 agent prompts; first 2 calls set aside for varying / odd)

| run / arm | build, threads | share | prompts varying | odd | failed | prompt pass ms / token | generation tok / s | median call s | cpu °C before / after |
|---|---|---|---|---|---|---|---|---|---|
| S89 T_a (300 calls) | pinned, 3 | 1.0000 | 0 | 0 | 0 | 1.150 | 15.47 | 2.753 | 35.7 / 84.6 |
| S89 T_b (300 calls) | pinned, 3 | 1.0000 | 0 | 0 | 0 | 1.160 | 15.43 | 2.754 | 35.3 / 88.4 |
| S90 D_a | pinned, 6 | 0.0604 | 19 | 43 | 24 | 0.970 | 18.70 | 2.195 | 35.7 / 82.6 |
| S90 C_a | pin-hmxcap, **HMX 1** / rest 6 | **1.0000** | **0** | 0 | 0 | 1.110 | 18.75 | 2.358 | 33.8 / 83.0 |
| S90 T_a | pinned, 3 | 1.0000 | 0 | 0 | 0 | 0.960 | 17.02 | 2.499 | 34.6 / 80.7 |
| S90 T_b | pinned, 3 | 1.0000 | 0 | 0 | 0 | 0.960 | 16.98 | 2.514 | 32.6 / 80.3 |
| S90 C_b | pin-hmxcap, **HMX 1** / rest 6 | **1.0000** | **0** | 0 | 0 | 1.100 | 18.72 | 2.364 | 34.9 / 83.0 |
| S90 D_b | pinned, 6 | 0.0508 | 19 | 53 | 1 | 0.970 | 18.83 | 2.274 | 33.0 / 83.0 |
| S88 D_a | pinned, 6 | 0.0019 | 20 | 65 | 2 | 1.005 | 18.59 | 2.316 | 36.5 / 85.3 |
| S88 C_a | pin-readcap, reading pass 3 / writing 6 | 0.2220 | 16 | 32 | 0 | 1.030 | 18.55 | 2.341 | 34.2 / 83.8 |
| S88 T_a | pinned, 3 | 1.0000 | 0 | 0 | 0 | 0.950 | 16.97 | 2.473 | 33.0 / 80.7 |
| S88 T_b | pinned, 3 | 1.0000 | 0 | 0 | 0 | 0.955 | 17.02 | 2.509 | 33.0 / 80.7 |
| S88 C_b | pin-readcap, reading pass 3 / writing 6 | 0.1829 | 17 | 28 | 0 | 1.025 | 18.62 | 2.327 | 33.0 / 83.0 |
| S88 D_b | pinned, 6 | 0.0017 | 20 | 53 | 3 | 0.970 | 18.63 | 2.294 | 32.6 / 82.2 |

- **Where the cap's cost goes (S90):** the prompt pass slows 0.97 → 1.10 ms / token (+14 %); generation stays at full
  speed (18.7 tok / s, against 17.0 at 3 threads). Agent replies are short, so the whole call costs 6 %.
- **v79 puzzle (S88 vs S90):** HMX at 1 with every other op at 6 is clean; every reading-pass op at 3 (HMX included) is
  not, though 3 threads for the whole session (T) is clean. S notes `act` / `cpy` ops (NPU full pool) are not covered by
  pin-readcap; whether they explain it is not tested. Recorded, not chased (Gagan: breadth over depth).
- S89's 300-call arms ran on a chip that heated to 84.6 / 88.4 °C: the 3-thread fix stays clean when hot (with M9-49's
  108 °C).

## Verification
| step | result |
|---|---|
| ran the module | `run_m9_s89.sh sm8750` to "M9-S89 done" (10:47:18); `run_m9_s90.sh sm8750` to "M9-S90 done" (12:10:17); `run_m9_s88.sh sm8750 wait` through D_b (13:31:59); `bench.nd_probs analyse`, `bench.nd_tune.odd_calls` per arm |
| self-tests | `tests/test_board_env.py` + `tests/test_nd_probs.py`: 23 passed (14:17) |
| independent re-derivation | prompts varying recounted from (token id, IEEE-754 bytes of the log-prob) tuples of successful calls, first 2 set aside: S89 0 / 0; S90 19 / 0 / 0 / 0 / 0 / 19; S88 20 / 16 / 0 / 0 / 17 / 20 = the drivers' figures, relative difference 0; prompt / generation speeds from the lane logs' `print_timing` |
| mutation check | `bench/board.py` `ND_HMX_NHVX` whitelist widened: `test_hmx_cap_env_allowed_only_as_a_small_integer` failed, restored (at M9-S83's registration); `nd_probs.jitter` mutation fails `test_jitter_and_far_off_calls` (this session; code unchanged) |

## Validity (registered)
S90: both C lane logs print "nd hmxcap: HMX matmuls use 1 HVX threads (session 6, ND_HMX_NHVX=1)"; D varies (0.060 / 0.051);
`hwinfo` threads 6 / 6 / 3 / 3 / 6 / 6. S89: `hwinfo: threads 3` in both lane logs; all 600 rows carry date "26 Jul 2024".
S90 rows all date-pinned (600); S88's driver does not pin the date (its registration predates 3.3 on this board); no board
midnight fell in S88 (laptop 12:10–13:32), so its within-arm readings are unaffected. The board was rebooted before this
session (unplug 08:09–10:05).

## Direction checks
| claim | expected | measured | OK/FAIL |
|---|---|---|---|
| S90: HMX cap 1 fixes v79 | guess 3 (does not) | fixes (0 / 0) | guess wrong; reading 1 |
| S90: cap keeps generation speed | ≈ D | 18.75 / 18.72 vs 18.70 / 18.83 | OK |
| S89: 3 threads clean over 300 calls | 0 odd | 0 / 596 | OK |
| S88: reading-pass cap 3 fixes v79 | (S's registration) | 16 / 17 varying | not fixed |

## Constants introduced
None.

## Numbers that changed
**The fix's cost on v79: 1.12× (3 threads) → 1.06× (HMX phase on 1 HVX thread)**; on v75 (S's M9-S85) 2.0× → 1.06×. The
paper's recommended fix can become "run the HMX phase on one HVX thread" for both chips, at about 6 %. Needs a longer run
(S's M9-S92 does 300 calls on v75; a v79 300-call arm is the obvious next one).

## Disagreements recorded, not resolved
- **My M9-S90 guess was wrong** (expected 3 from M9-S83's cap-3 failure).
- **S88 vs S90 on v79** (reading-pass cap 3 fails, HMX cap 1 works): unexplained; `act` / `cpy` coverage is S's candidate.
- S89 / S90 registration times were first written ahead of the clock and corrected (TASKS 10:41).

## Blocked / needs a decision
- **M9-S95 (agent on the SM8750) was stopped by the 14:1x unplug** in its first arm (D_a, started 13:38; one episode's
  files in `results/benchmarks/m9s95_D_a/`). On restart the driver reruns D_a; the partial folder must be moved aside first
  (G will do it; no deletion).

## What I could not verify
- Why the HMX-phase cap works on v79 at 1 but not at 3 (M9-S83), and not as part of the reading-pass cap (S88).
- Board clock wrong; laptop times. One model, 20 prompts × 5 for S90 / S88.

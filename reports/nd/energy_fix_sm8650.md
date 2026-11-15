# nd module 9, amendment M9-S34 / the energy cost of the fix on the SM8650 (v75): report

## Status
DONE. Amendment M9-S34 (`reports/nd/m9_cause_prereg.md`, fixed `add856b` before any run). The SM8650 twin of M9-34.
- **When:** 2026-11-15, 21:14–22:47 laptop time.
- **Board:** SM8650 `ab8f6592`. Llama 3.2 3B Q4_0, NPU lane, 60 agent-prompt calls per arm
  (`reports/data/nd_m9_first20.json` × 3).
- **Method:** G's fuel-gauge method unchanged (`energy_fuelgauge_prereg.md`): logger `fg_log.sh` through `su 0`,
  2 warm-up calls, 30 s idle, the calls, 30 s idle, clock sync at both ends.
- **Wait build check:** its `libggml-htp-v75.so` on the board equals the laptop package (sha256 `362621a3…`).

**Every number is a fuel-gauge reading (failed validity probe), used as read by human decision (15 Nov, TA's method).**
The gauge reads negative; the table gives magnitudes, and the ratios are the same either way. It mostly follows call time.

## Results
| arm | build / setting | calls | median call | gross J per call | step W | readable |
|---|---|---|---|---|---|---|
| N4_a | pinned, 4 HVX threads (default) | 60 | 2.987 s | 0.1773 | −0.0077 | no |
| W4_a | wait build f7a381369, 4 threads | 60 | 3.496 s | 0.2001 | −0.0086 | no |
| N1_a | pinned, 1 thread | 60 | 5.874 s | 0.3288 | −0.0006 | no |
| N1_b | pinned, 1 thread | 60 | 5.867 s | 0.3304 | −0.0051 | no |
| W4_b | wait build, 4 threads | 60 | 3.496 s | 0.2018 | −0.0074 | no |
| N4_b | pinned, 4 threads | 60 | 3.007 s | 0.1737 | −0.0003 | no |

Clock offsets at the two ends agree within 0.010–0.024 s. Idle noise 0.012–0.015 W. Every arm is below the gauge's
resolution by the analysis's own rule.

**Ratios, gross J per call (pass a / pass b):**

| ratio | a | b | both on the same side of 1 |
|---|---|---|---|
| W4 / N4: the fix against the default | 1.129 | 1.162 | yes (> 1) |
| N1 / N4: the safe thread count against the default | 1.854 | 1.902 | yes (> 1) |
| W4 / N1: the fix against the safe thread count | 0.609 | 0.611 | yes (< 1) |

## Reading (as registered: reported, no pass/fail)
- **The 100 µs wait costs about 13–16% more energy per answer** on v75, in line with its calls taking about 17% longer
  (3.50 s against 2.99–3.01 s).
- **Running at the safe thread count (1 on v75 for Llama) costs about 1.9× per answer,** since its calls take twice as
  long.
- **So, as read, the wait is the cheaper way to repeatable answers:** 0.61× the energy of 1 thread.

## Verification
| step | result |
|---|---|
| ran it | 6 arms, 360 calls, 0 failed; logger samples 1,650–2,868 per arm |
| self-tests | G's analysis `--selftest`: 8 passed (run before the queue) |
| independent re-derivation | the gate's energy figure from these arms, recomputed by a separate one-line calculation: (0.1773 + 0.1737) / 2 × 2,035 = 357.142 J, equal to `bench/gate_step0b.py`'s |
| mutation check | not applicable (no new code; G's driver and analysis) |

## Disagreements recorded, not resolved
- **The gauge's validity:** it did not move with load in the 14 Nov probe. These are readings, not measured board
  energy. Kept by human decision, labelled.

## What I could not verify
- **That the energy differences are more than call-time differences.** The mean power in calls is close to idle in
  every arm.

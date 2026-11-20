# nd module 9, amendment M9-S36 / energy along the v75 thread curve (SM8650): report

## Status
DONE. Amendment M9-S36 (`reports/nd/m9_cause_prereg.md`, fixed `add856b` before any run). The SM8650 twin of M9-36.
- **When:** 2026-11-15 22:47 → 2026-11-16 00:06 laptop time.
- **Board:** SM8650 `ab8f6592`, pinned 99b95488c, Llama 3.2 3B Q4_0, 60 agent-prompt calls per arm.
- **Method:** G's method and driver; arms N3, N1, N4, C, N2 in that order.

**Every number is a fuel-gauge reading (failed validity probe), used as read** (human decision 15 Nov). Magnitudes are
shown; the gauge reads negative. The ratios follow call time.

## Results
| arm | setting | median call | gross J per call | per call / N4 | bit-identical at this setting (`m9_threads_sm8650.md`, A / B) |
|---|---|---|---|---|---|
| N1 | 1 HVX thread | 5.903 s | 0.3047 | 1.78 | 100 / 100% |
| N2 | 2 | 3.673 s | 0.2130 | 1.25 | 85.8 / 83.8% |
| N3 | 3 | 3.067 s | 0.1738 | 1.02 | 45.7 / 32.9% |
| N4 | 4 (default) | 2.974 s | 0.1711 | 1 | 0 / 0% |
| C | CPU lane | 9.281 s | 0.5301 | 3.10 | – |

- Every arm is below the gauge's resolution by the analysis's own rule. 60 of 60 calls in every arm. Clock offsets
  agree within 0.011–0.093 s.
- Nk / C: 0.575, 0.402, 0.328, 0.323 for k = 1 to 4.

## Reading (as registered: reported, no pass/fail)
- **Energy per answer falls with the thread count** as calls get shorter. Full repeatability (1 thread) costs about
  1.8× the default. With M9-S34 (the 100 µs wait at 4 threads: 1.13 / 1.16×), the wait is the cheaper way to
  repeatable answers on v75.
- **The NPU is cheaper than the board's CPU at every thread count** (CPU 3.1× the default NPU per answer).

## Verification
| step | result |
|---|---|
| ran it | 5 arms, 300 calls, 0 failed |
| self-tests | G's analysis `--selftest`: 8 passed |
| independent re-derivation | N4 here (0.1711 J) against M9-S34's two default arms run 1–1.5 h earlier (0.1773, 0.1737): within 4%, a separate measurement of the same setting |
| mutation check | not applicable (no new code) |

## What I could not verify
- **That the energy differences are more than call-time differences** (mean power in calls is close to idle in every
  arm).

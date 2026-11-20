# nd module 9, amendment M9-S42 / the 30–100 µs wait sweep on the SM8650 (v75), twin of M9-42: report

## Status
DONE. Amendment M9-S42 (`reports/nd/m9_cause_prereg.md`, fixed `848899b` before any run). Driver
`results/nd/run_m9_s42.sh` (Gagan's `run_m9_42.sh` with the SM8650's serial, cooling, v75 check and package folder).
- **When:** 2026-11-16, 17:57–21:09 laptop time. **Board:** SM8650 `ab8f6592`, default 4 HVX threads.
- **Reading (registered): 1, "a sharp threshold at w\* = 80 µs".** Every wait below 80 µs is not repeatable in both
  passes; 80 and 100 µs are repeatable in both, at the same w\* in both passes.

Llama 3.2 3B Q4_0, NPU lane, `reports/data/nd_m9_first20.json` × 5 = 100 calls per arm. Builds: Gagan's v75 packages
W30 `a0ed4b466`, W40 `c37f665a5`, W50 `9a8ee2dc4`, W60 `2cdd57685`, W80 `77c7f07ee`; W100 `pin-swait` (`f7a381369`).
Synthetic plant data is not used (text prompts only). Data: `results/nd/m9_sweep2_sm8650/`.

## Validity
| check | result |
|---|---|
| packages before any push | `SHA256SUMS` 5 / 5; every build 134 / 134 files against its `MANIFEST.sha256`; commit string and `libggml-htp-v75.so` present |
| each push | 9 pushes, 26 / 26 files equal by sha256 and `--version` the build's commit each time; W100's commit checked at start |
| lane logs | every arm `hwinfo: threads 4, hvx 4, hmx 1` and the arm's build number and commit |
| board files | the driver deleted only the 9 sweep folders it pushed itself; nothing else touched; 3.4–3.5 GB free throughout |
| calls | 12 × 100, 0 failed |
| cooling | ≤ 35.1 °C before every arm (31.0–35.1 °C) |
| shutdown guard | the laptop shutdown at ~21:20 did not touch the run (guard log: "finished before 21:15") |

## Results
| wait | pass A: prompts varying (of 20) | pass B | share A / B (primary) | odd calls A / B (of 98) | median call A / B | class (both passes) |
|---|---|---|---|---|---|---|
| 30 µs | 20 | 20 | 0.005 / 0.005 | 46 / 49 | 3.11 / 3.10 s | not repeatable |
| 40 µs | 18 | 17 | 0.125 / 0.162 | 26 / 27 | 3.15 / 3.15 s | not repeatable |
| 50 µs | 14 | 15 | 0.304 / 0.274 | 18 / 22 | 3.23 / 3.20 s | not repeatable |
| 60 µs | 10 | 11 | 0.558 / 0.481 | 13 / 13 | 3.22 / 3.24 s | not repeatable |
| **80 µs** | **0** | **0** | **1.000 / 1.000** | **0 / 0** | 3.40 / 3.38 s | **repeatable** |
| **100 µs** | **0** | **0** | **1.000 / 1.000** | **0 / 0** | 3.55 / 3.55 s | **repeatable** |

Classes as registered (M9-42's): repeatable ≤ 1 prompt varying; not repeatable ≥ 10; partial 2–9. No arm was partial.

## Reading (as registered)
**Reading 1, "a sharp threshold at w\*":** in both passes every arm below 80 µs is not repeatable and every arm at or above
80 µs is repeatable, with w\* = 80 µs in both. **Expected:** W100 repeatable (met); no guess was made for w\*.

## Side by side with the SM8750 (M9-42; no pooled reading, as registered)
| wait | 30 | 40 | 50 | 60 | 80 | 100 µs |
|---|---|---|---|---|---|---|
| SM8650 (4 threads), prompts varying A / B | 20 / 20 | 18 / 17 | 14 / 15 | 10 / 11 | **0 / 0** | **0 / 0** |
| SM8750 (6 threads), prompts varying A / B | 14 / 17 | 17 / 17 | 16 / 15 | 10 / 11 | 8 / 8 | 0 / 3 |
| reading | SM8650: **sharp threshold at 80 µs** | | | | SM8750: **gradual** | |

The two runs differ in chip **and** default thread count (4 against 6), so the difference is not attributed to the chip
alone (registered limit).

## What it means, in plain words
1. **On the SM8650, waiting 80 µs before the threaded copy of HMX output makes every answer identical,** in both passes;
   60 µs is not enough (10–11 of 20 prompts vary). The step between 60 and 80 µs is the whole effect.
2. **On the SM8750 the same waits give a gradual rise that does not settle,** even at 100 µs.
3. **What a threshold shows (registered):** on v75, after the kernel decides HMX is done, its output keeps changing for
   between 60 and 80 µs. It bounds that time; it does not name the mechanism.

## Post hoc, labelled (not in the rule)
- **Cost:** median call 3.40 s at 80 µs and 3.55 s at 100 µs, against 3.10 s for the pinned default (M9-S39's reference,
  same board, same prompts, another session): about **+10% at 80 µs** and +15% at 100 µs. So on the SM8650 an 80 µs wait
  is the cheapest repeatable setting measured so far (1 thread costs 1.9×, M9-S39).
- **Below the threshold the variation falls steadily** with the wait (odd calls 46–49 → 26–27 → 18–22 → 13), then drops to
  0 at 80 µs.

## Verification
| step | result |
|---|---|
| ran it | 12 arms × 100 calls, 0 failed; every push and version check passed |
| self-tests | `tests/test_nd_tune.py` (record hash, odd calls): 11 pass, unchanged |
| independent re-derivation | prompts varying (hash of each call's full token record per prompt) against odd calls (calls differing from their prompt's majority record, `odd_calls`): 0 ⇔ 0 in all four repeatable arms, both > 0 in all eight others; both agree with the primary share (1.000 ⇔ 0) |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| a longer wait is not less repeatable | prompts varying non-increasing with the wait | 20 → 18/17 → 14/15 → 10/11 → 0 → 0 | OK |
| a longer wait is slower | median call rises with the wait | 3.10 → 3.15 → 3.2 → 3.23 → 3.39 → 3.55 s | OK |

## Disagreements recorded, not resolved
- **The two chips disagree:** sharp at 80 µs on v75; gradual, not settled at 100 µs, on v79. Not explained (chip and
  thread count both differ).
- **M9-22 on this board read W100 as 100% / 99.85%** (one prompt varying once, with fused attention on); here W100 is
  100% / 100%. Different sessions; immaterial to the reading.

## Blocked / needs a decision
- None.

## What I could not verify
- **Why 60–80 µs.** The threshold bounds a time; nothing here says what takes that long.
- **Whether 80 µs holds at other thread counts or prompt lengths on v75.** One thread count, one prompt set.
- The cost figure compares with another session's default reference (post hoc).

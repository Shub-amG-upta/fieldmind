# M9-S73: the SM8750 twin of #34 (M9-S56): waits of 65 / 70 / 75 µs on v79 — report

## Status
DONE. Reading: **"not repeatable" at every wait**: 65 µs 220 / 596, 70 µs 161 / 595, 75 µs 155 / 596 odd calls (pooled
over two 300-call arms each), 19–20 of 20 prompts varying in every arm. **No w\*** (with M9-44's 100 µs also not
repeatable, there is no repeatable wait to anchor it). As registered, this was expected: M9-S56's condition (100 µs
repeatable over long arms) does not hold on this chip, so the twin ran as Shubham's filler. Run 18 Nov 15:22–18:41
(laptop time), palindromic W65_a W70_a W75_a W75_b W70_b W65_b, with a planned break after W65_a for Phi (M9-S74).

## Results (Llama 3.2 3B Q4_0, NPU lane, default 6 threads, 20 agent prompts × 15 = 300 calls per arm, first 2 set aside)

| wait | arm | build (commit) | odd calls | in calls 1–100 / 101–300 | prompts varying | failed |
|---|---|---|---|---|---|---|
| 65 µs | W65_a | fef8b6ab1 | 109 / 298 | 17 / 92 | 20 | 0 |
| 65 µs | W65_b | fef8b6ab1 | 111 / 298 | 25 / 86 | 20 | 0 |
| 70 µs | W70_a | 94e47de7d | 75 / 298 | 13 / 62 | 20 | 1 |
| 70 µs | W70_b | 94e47de7d | 86 / 298 | 12 / 74 | 20 | 0 |
| 75 µs | W75_a | 7822f2ca6 | 78 / 298 | 11 / 67 | 19 | 0 |
| 75 µs | W75_b | 7822f2ca6 | 77 / 298 | 13 / 64 | 19 | 0 |

| wait | pooled odd (two arms) | rate | reading |
|---|---|---|---|
| 65 µs | 220 / 596 | 36.9 % | not repeatable |
| 70 µs | 161 / 595 | 27.1 % | not repeatable |
| 75 µs | 155 / 596 | 26.0 % | not repeatable |
| 100 µs (M9-44, anchor) | 71 / 596 | 11.9 % | not repeatable |

- **Monotone:** the odd-call rate falls as the wait grows (37 → 27 → 26 → 12 %), consistent with M9-42's "gradual" on
  this chip (described, not a registered reading).
- **Late calls dominate:** in every arm about 80 % of odd calls fall after call 100 (62–92 of the 75–111), as with
  100 µs in M9-44 ("all after call 100"). Shorter waits also let some through early (11–25 in calls 1–100).

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s73.sh` ran to "M9-S73 done"; per-arm counts from `bench.nd_tune.odd_calls` (driver log) |
| self-tests | `tests/test_nd_tune.py` 11 passed |
| independent re-derivation | odd calls recounted per prompt from the full token records serialized as JSON strings (calls minus the modal record's count), not through `record_hash`: every arm equal (109 / 109, 111 / 111, 75 / 75, 86 / 86, 78 / 78, 77 / 77); relative difference 0 |
| mutation check | `odd_calls` changed to count only calls after 99: `test_odd_calls_counts_the_minority_record_per_prompt` failed; restored, 11 passed |

## Validity
Each build pushed one at a time, 26 files equal by sha256, `--version` commit as recorded in
`results/nd/m9_s56_builds.txt`; `hwinfo: threads 6` in every arm; the driver deleted only the folder it had pushed. W65_a
ran before Phi (M9-S74) took the board; the driver stopped before W70_a (flag) and resumed after Phi, so the palindrome
was split in time (W65_a at 15:22, the rest 16:49–18:41).

## Direction checks
| claim | expected (registered) | measured | OK/FAIL |
|---|---|---|---|
| 65–75 µs not repeatable on v79 | not repeatable | 26–37 % odd | OK |

## Constants introduced
None.

## Numbers that changed
None downstream. The fix-cost table (`m9_fix_summary.md` section 4) row "65 / 70 / 75 µs" can drop "raw, running".

## Disagreements recorded, not resolved
- **Chip contrast:** on the SM8650 the wait has a sharp threshold at 80 µs (M9-S42) and 65–75 µs is S's M9-S56
  (running); on the SM8750 every wait up to 100 µs leaks, more with shorter waits. Why the chips differ is not
  established (cause-hunting item (c) in S's handoff).
- **W65_a's time split** (run 1.5 h before the rest) is within the palindrome's purpose (W65_b at the end matches it:
  109 vs 111).

## Blocked / needs a decision
None.

## What I could not verify
- Board clock wrong; laptop times. One model, the 20 agent prompts.

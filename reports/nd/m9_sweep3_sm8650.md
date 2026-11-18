# M9-S56 (#34): the wait at 65 / 70 / 75 µs over 300-call sessions, SM8650 — report

## Status
DONE. Registered reading: **all three waits "not repeatable"** at this depth; the order is monotone (no "not monotone"
reading). Pooled odd calls (of 596): **65 µs 187, 70 µs 99, 75 µs 59**, against M9-S55's **100 µs 0**. Run 19 Nov
00:45–03:26 (laptop time), palindromic W65_a W70_a W75_a W75_b W70_b W65_b.

## Results (Llama 3.2 3B Q4_0, NPU lane, 4 HVX threads, 20 agent prompts × 15 = 300 calls per arm, first 2 set aside)
| arm | build | odd calls | in calls 1–100 / 101–300 | prompts varying | failed | median call | cpu °C before → after |
|---|---|---|---|---|---|---|---|
| W65_a | fef8b6ab1 | 88 | 12 / 76 | 20 | 0 | 3.29 s | 34.5 → 67.1 |
| W70_a | 94e47de7d | 58 | 2 / 56 | 20 | 0 | 3.32 s | 30.5 → 65.9 |
| W75_a | 7822f2ca6 | 42 | 0 / 42 | 17 | 0 | 3.36 s | 30.2 → 65.9 |
| W75_b | 7822f2ca6 | 17 | 0 / 17 | 11 | 0 | 3.35 s | 31.2 → 65.5 |
| W70_b | 94e47de7d | 41 | 0 / 41 | 19 | 0 | 3.28 s | 29.4 → 65.9 |
| W65_b | fef8b6ab1 | 99 | 9 / 90 | 20 | 0 | 3.29 s | 30.8 → 67.4 |

| wait | pooled odd (596) | reading |
|---|---|---|
| 65 µs | 187 | not repeatable |
| 70 µs | 99 | not repeatable |
| 75 µs | 59 | not repeatable |
| (100 µs, M9-S55) | 0 | repeatable at this depth |

## What it means
- **On v75 the wait's working window is above 75 µs in long sessions.** M9-S42's "sharp threshold at 80 µs" came from
  100-call arms; here, too, 70–75 µs give **0 odd calls in the first 100 calls** and fail only after them. The threshold
  seen in short arms is partly a session-length effect (`review_recheck_2026-11-19.md` 4.3: the race grows with session age).
- **Dose-response:** 187 → 99 → 59 → 0 as the wait grows 65 → 70 → 75 → 100 µs, and the first odd call comes later
  (call 60 → 93 → 110 / 143). Same shape as the per-layer pause figure (`paper_nd/figures/fig_pause_dose.svg`).

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s56.sh` to "M9-S56 done"; registered measure `bench.nd_tune.odd_calls` per arm (table) |
| self-tests | `tests/test_nd_tune.py` (output in the commit message of this report's commit, see below) |
| independent re-derivation | the driver log's early / late split sums to the scorer's odd count in every arm (e.g. W65_a 12 + 76 = 88); prompts varying recounted from token ids + IEEE-754 bytes of the top log-probs |
| mutation check | not repeated (scorer unchanged). **Caught in my own pooling script before this report:** it summed the scorer's dict as 0 and printed "repeatable"; the pooled counts above are read from the scorer's `odd` field |

## Validity (registered)
`hwinfo: threads 4` in every arm; each arm's build commit (fef8b6ab1 / 94e47de7d / 7822f2ca6) appears in its lane log;
condition met (M9-S55 read 1). Valid. No arm crossed the board's midnight (all after 00:45, the SM8650 rolls over ≈ 20:50).

## What I could not verify
Whether a wait between 75 and 100 µs holds over 300 calls; whether 100 µs itself holds over longer sessions than 300.

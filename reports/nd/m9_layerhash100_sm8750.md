# M9-S78: the #64 layer-hash build on 100 agent prompts, SM8750 — report

## Status
DONE. Registered reading **3, "partly"**: the hash build was repeatable in one pass and not in the other: **H_a 83 / 100
prompts varying (share 0.184), H_b 0 / 100 (share 1.000)**. The pinned build varied in both (97 / 100 each). So
M9-S75's "the tool's callback removes it in the server" (20 prompts, 5 calls each) **does not hold reliably** in a longer,
interleaved session on 100 prompts; the hash is not a fix, and not a settled mechanism. Run 18 Nov 22:17–23:59 (laptop
time), palindromic D_a H_a H_b D_b; D_b was run by an orphaned queue after its driver was stopped (below).

## Results (Llama 3.2 3B Q4_0, NPU lane, default 6 threads, `nd_requests.json` 100 prompts × 3, first 2 calls set aside)

| arm | build | share bit-identical | identical-prefix positions | prompts varying (of 100) | of them, the usual 20 | odd calls | failed | median call s | cpu °C before / after |
|---|---|---|---|---|---|---|---|---|---|
| D_a | pinned 99b95488c | 0.0474 | 2,846 | 97 | 18 | 170 / 285 | 13 | 2.497 | 32.6 / 86.1 |
| H_a | pin-layerhash 5887f3c45 | 0.1835 | 3,210 | **83** | **11** | 83 / 296 | 2 | 3.744 | 33.8 / 95.3 |
| H_b | pin-layerhash | **1.0000** | 3,380 | **0** | **0** | **0 / 298** | 0 | 3.828 | 36.1 / 72.6 |
| D_b | pinned | 0.0325 | 2,957 | 97 | 18 | 179 / 290 | 8 | 2.521 | 35.7 / 86.1 |

- **The two hash passes disagree completely.** H_a ran right after D_a in a hot chip (ended 95.3 °C); H_b ran next and
  ended at 72.6 °C. This fits S's full review (finding B/C, `review_full_2026-11-19.md`): the race grows within a session
  and delay-type fixes shift it rather than remove it. Not tested here which factor (session position, heat) matters.
- **Board date:** the chat template inserts the board's date; the board's midnight fell at ~20:27 laptop time, before this
  run, so every arm used the same date (17 Aug 2024 on the board); H_a's variation is not a date artifact.
- Cost: H / D = 3.786 / 2.509 = 1.51× (M9-S75: 1.61×).

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s78.sh` ran D_a, H_a, H_b; D_b ran from its queue after the driver was stopped (see Disagreements); `bench.nd_probs analyse` (D_b's run by G at 00:04), `bench.nd_stats` per arm |
| self-tests | `tests/test_nd_probs.py` 8 passed (this session) |
| independent re-derivation | share recomputed from IEEE-754 byte patterns: D_a 0.0474 / 0.0474, H_a 0.1835 / 0.1835, H_b 1.0 / 1.0, D_b 0.0325 / 0.0325 (same positions); relative difference 0 |
| mutation check | `nd_probs.jitter` `x == 0` → `x <= 1e-3` fails `test_jitter_and_far_off_calls` (run this session; code unchanged) |

## Validity (registered)
D varies in both (97 / 97 ≥ 10): OK. H lane logs print "nd layerhash": OK. Default threads in every arm.

## Direction checks
| claim | expected (registered guess "1 or 3") | measured | OK/FAIL |
|---|---|---|---|
| hash build on 100 prompts | repeatable or partly | partly (83 then 0) | consistent with the guess's "3" |

## Constants introduced
None.

## Numbers that changed
**M9-S75's interpretation:** "the hash step is what hides the race" is downgraded to "in some passes"; the paper must
not present the hash (or any per-layer delay) as a fix. The fix remains the thread count (M9-S76: 0 / 100 in both passes).

## Disagreements recorded, not resolved
- **M9-S75 (0 / 20, 0 / 20) vs M9-S78 H_a (11 / 20 on the same 20 prompts).** Differences: 3 calls per prompt
  interleaved with 80 other prompts (300 calls per arm vs 100), and session position. Which matters is not separated.
- **Run irregularity (G's error, recorded in TASKS 00:03):** M9-S80's driver stopped this driver at 23:30 but not its
  `nd_queue.sh`, which then ran D_b alone 23:46–23:59. No calls overlapped another arm (M9-S80's D_a ended 23:40; its next
  arm waited for the chip to cool). D_b is a valid single arm; its 10-minute cooling rule was met (35.7 °C at start).

## Blocked / needs a decision
None for this run. #66 (M9-S80) now asks the same question with a plain wait.

## What I could not verify
- Whether H_a's variation is session position or temperature (H_b started 2.3 °C warmer but ended 23 °C cooler).
- Board clock wrong; laptop times.

# nd module 9, amendment M9-25 / garbage at scale: do the "@" bursts on long prompts go away with the wait? report

## Status
DONE. Amendment M9-25 (`reports/nd/m9_cause_prereg.md`, fixed 2026-11-14 about 23:03, before any run). Task #5.
- **When:** B0 2026-11-15 00:20–03:00, W 03:10–04:53, laptop time.
- **Board:** SM8750 `1d9c8f40`.
- **Arms run:** B0 (pinned 99b95488c) and W (the 100 µs wait, f7a381369). **P was not run:** M9-24 read "no effect", and
  M9-25 runs P only if M9-24 reads 1.

Synthetic plant data (TEP requests from FaultExplainer's pipeline); only model calls run on the board; no energy figures.
Latency was measured under laptop load (from 03:02 the Mac also ran Shubham's FaultExplainer A4 runs). Data:
`results/nd/m9_garbage_sm8750/`.

## Design, as registered
Shubham's `fieldmind-bc` runner `bench/ext_faultexplainer.py run` with its request set: 9 requests × 3 forms × 4
orderings = 108 calls per arm, prompts of 2,471–2,642 tokens, `max_tokens` 1,400. Llama 3.2 3B Q4_0, the standard NPU
lane (`-c 4096 -np 1`), 6 HVX threads, a fresh server per arm. Garbage (Shubham's rule A2): a reply holding 20 or more
"@" in a row. Each lane log shows the arm's build and `hvx 6`.

## Results
| arm | build | garbage replies | errors | first garbage reply (0-based call index) | finish: stop / length | answer tokens min / median / max | median call | chip °C before → after |
|---|---|---|---|---|---|---|---|---|
| B0 | 99b95488c | **95 / 108 (88.0%)** | 0 | 8 | 13 / 95 | 381 / 1400 / 1400 | 93.7 s | 35.7 → 91.1 |
| W | f7a381369 | **0 / 108 (0.0%)** | 0 | none | 102 / 6 | 400 / 814 / 1400 | 56.8 s | 36.1 → 91.1 |

- **B0:** the first 8 calls are good; from call 8 on, almost every reply is "@" to the length cap, as in Shubham's 13 Nov
  run on this board (104 of 108).
- **W, the 6 replies that hit the length cap:** five are ordinary text cut off at 1,400 tokens. **One is a repetition
  loop ("01, 01, 01, …")**, not "@". By the registered rule it is not garbage, and it is reported here, not reclassified.
- **No "@" run of any length** appears in W's replies, nor in B0's 13 good ones.

## Pre-registered reading
**1, "the wait removes the garbage":** B0 garbage ≥ 5% (95 of 108) and W garbage = 0 of 108.
- **Expected (a guess):** 1 for W, low confidence. **Held.**

## What it means, in plain words
1. **On long prompts, the race does not just shift probabilities a little; it wrecks the reply.** Without the fix, 88% of
   FaultExplainer's calls on this board return "@" to the cap; with the 100 µs wait before the output copy, none do.
2. **The same intervention removes both symptoms:** the bit-level variation (M9-20, M9-22) and the "@" bursts (here).
   That ties the "@" bursts to the same race in the output copy.
3. **The wait is a test, not the fix** (it costs 17–23% per call). Call times here are not comparable between arms,
   because B0's replies are mostly length-capped garbage.

## Verification
| step | result |
|---|---|
| ran it | 2 arms × 108 calls, 0 errors; build and `hvx 6` checked in both lane logs |
| self-tests | runner and garbage rule are Shubham's (`fieldmind-bc`, unchanged); no new analysis code |
| independent re-derivation | garbage recounted from the raw `.jsonl` with a regular expression on each reply (`@{20,}`), not the runner's health line: B0 95, W 0; equal to the runner's counts |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| the wait removes the "@" bursts | W ≪ B0 | 0 vs 95 of 108 | OK |

## Disagreements recorded, not resolved
- **One W reply is a repetition loop** ("01, 01, …" to the cap). Whether that is a model behaviour on this prompt or a
  milder form of the same fault is not known; one call does not say.

## Blocked / needs a decision
None.

## What I could not verify
- **Whether the replies are correct.** Replies are not scored for content, as registered.
- **Why the bursts start at call 8** and not at call 0 (in both this run and Shubham's 13 Nov run). Not tested.

# M9-S75 (#64): the #49 tool's exact callback inside llama-server (sync + host copy + FNV-1a hash per layer), SM8650 — report

## Status
DONE (SM8650 twin; the SM8750 half is `m9_layerhash_sm8750.md`, reading 1). **Registered reading on the SM8650: 2,
"does not"** — H share 0.920 / 0.783, both below the registered 0.95 line. The variation is **strongly reduced but not
removed**: prompts varying fall from 20 / 20 (pinned) to **2 / 4** (H), odd calls from 73 / 68 to 2 / 4. Run 18 Nov
20:14–21:23 (laptop time), palindromic D_a H_a H_b D_b; D_b rerun once (see "Run note").

## Results (Llama 3.2 3B Q4_0, NPU lane, default 4 HVX threads, 20 agent prompts × 5, first 2 calls set aside)

| arm | build | share bit-identical | prompts varying | odd calls | failed | median call s | cpu °C before / after |
|---|---|---|---|---|---|---|---|
| D_a | pinned 99b95488c | 0.0000 | 20 | 73 | 0 | 3.074 | 35.6 / 64.7 |
| H_a | pin-layerhash 5887f3c45 | **0.9201** | **2** | **2** | 0 | 5.112 | 30.6 / 54.3 |
| H_b | pin-layerhash | **0.7827** | **4** | **4** | 0 | 5.011 | 30.1 / 54.6 |
| D_b | pinned (rerun) | 0.0020 | 20 | 68 | 0 | 2.993 | 33.7 / 66.3 |

- Cost: median call H / D = 5.06 / 3.03 = **1.67×** (SM8750: 1.61×).

**The step that matters, SM8650 (same chip, prompts, default threads):**

| run | what the server does after each layer | share (pass a / b) | prompts varying |
|---|---|---|---|
| M9-S67 | sync | 0.0018 / 0.0053 | 20 / 20 |
| M9-S69 | sync + full host copy | 0.0057 / 0.368 | 20 / 13 |
| **M9-S75** | **sync + full host copy + FNV-1a hash** | **0.920 / 0.783** | **2 / 4** |

**Both chips:** the hash step removes the variation on v79 (1.000 / 1.000, 0 / 0) and nearly removes it on v75 (2 / 4 of
20). Consistent with a timing explanation: the CPU-side work after each layer delays the next layer's start, and v75
needs a little more than this delay (on v75 the 100 µs kernel wait also has a sharp threshold at 80 µs, M9-S42).
Whether it is the delay itself or the reading of the bytes is #66's question (plain wait of the same length).

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s75.sh sm8650` to "M9-S75 done"; `bench.nd_probs analyse` (share) and `bench.nd_stats one` (varying, odd, failed) per arm |
| self-tests | scorers unchanged since their suites ran this session (`tests/test_nd_probs.py`, G 18 Nov) |
| independent re-derivation | prompts varying recounted from the exact IEEE-754 byte patterns (`struct.pack('<d')`) of every token's top log-probabilities plus the token ids, per prompt: 20 / 2 / 4 / 20 = scorer 20 / 2 / 4 / 20 (0 % difference) |
| mutation check | not repeated (scorer code unchanged; G's mutation check for M9-S74 / M9-S72 stands) |

## Validity (registered)
`hwinfo: threads 4` in every arm; "nd layerhash" in both H lane logs and absent from both D logs; D varies (share
0.000 / 0.002 < 0.95); `pin-layerhash` pushed with 26 files equal by sha256 and commit 5887f3c45 (both pushes).

## Run note (an operator error, recorded)
The first D_b was cut at call 28 by S's own `adb shell pkill -f llama-server`, meant for M9-S69, which had already finished;
73 of its 100 calls failed for that reason, not the build. Those files are kept as `killed_by_S_D_b.*`; D_b was rerun
21:17–21:23 with the same build and settings (D_a / H_a / H_b untouched). The rerun sits ~15 min after H_b instead of
straight after it; its result (0.002, 20 / 20) matches D_a, so the palindrome control holds.

## Disagreements recorded, not resolved
The SM8650 reading (2, "does not") differs from the SM8750's (1). By the registered rule the SM8650 result is "does not",
although 16 / 20 prompts became fully repeatable. Not re-read: the rule stands as written; the text above states both.

## What I could not verify
That the remaining 2 / 4 varying prompts are the longest ones (not checked); the hash's per-layer duration on v75 (not
measured; #66 will need it).

# nd module 9 / which fix, on which chip, at what cost: summary across the registered runs (17 Nov, interim)

## Status
PARTIAL (living summary). Built only from registered runs' reported numbers; each row cites its report. Rows marked
**interim** come from runs still in progress and are not readings. Written by S, 2026-11-17 ~13:00.

## 1. The fix per chip
| setting | SM8650 (v75, default 4 threads) | SM8750 (v79, default 6 threads) |
|---|---|---|
| **default** | varies: Llama 3.2 3B share 0.13–0.17 on agent prompts (M9-S44); 3 of 6 sweep models vary (M9-S46); long prompts vary from 110 tokens (M9-S50 D, interim) | varies: share 0.11–0.30 (M9-S44); 5 of 6 sweep models vary (M9-S46); every length from 110 tokens varies (M9-46) |
| **safe thread count** | **1 thread**: tuner's choice, 500 / 500, 0 odd (M9-S39); fixes 6 of 6 models (M9-S46); **long prompts not tested at 1 thread** (2 threads still varies on them, M9-S45b) | **3 threads**: tuner's choice, 500 / 500 (M9-39); fixes 6 of 6 models (M9-S46) and 7 models on prompts up to 2,500 tokens (M9-S45a, M9-S53); 0 odd in a 2,000-call session (M9-S54); GSM8K 72 % every pass (M9-41) |
| **its cost** | 1.7–2.0× time per call (M9-S46), about 1.85× energy (M9-S44) | +2–15 % time (M9-S46), +8 % on Llama 3B (M9-S44) |
| **100 µs wait** | agent prompts: repeatable in 100-call arms (M9-22, M9-S42, M9-S44) and in 300-call sessions, 0 / 596 (M9-S55); **long prompts: "partial"**, 4 and 1 of 30 long cells vary, clean up to 1,400 tokens (M9-S50) | **not a fix**: 71 / 596, all after call 100 (M9-44) |
| **80 µs wait** | agent prompts repeatable (M9-S42); **long prompts: "does not hold"**, 26 and 29 of 30 (M9-S50) | not repeatable in M9-42's sweep (gradual) |
| **wait cost** | +18 % time, +11–16 % energy (M9-S44) | – |
| **`-ub 4`** | repeatable, 7.8× time (M9-S44) | repeatable, 7.5× time (M9-S44) |
| **4 threads** | (the default) | M9-47 running (G): T4_a 1 odd of 598 |

**What the paper can say today:**
- SM8750: use **3 threads** (cheap and tested in every way we have).
- SM8650: **1 thread** is the safe fix on agent prompts and across models (about 2× time). **The 100 µs wait** is the cheap
  fix for prompts up to about 1,400 tokens, including long sessions (M9-S55); on prompts of 1,900–2,500 tokens it lets a
  little variation through (M9-S50 "partial": 5 of 60 long cells over two passes). **1 thread holds on long
  prompts** (M9-S57: 0 of 144 cells up to 2,500 tokens, 1.6–2.1× time). So: the wait up to ~1,400 tokens, 1 thread beyond.
- **Gap closed (M9-S57):** 1 thread on the SM8650 holds on long prompts. Remaining caveat: one prompt family (M9-S58, #45).

## 2. M9-S50 (#32) pass A by prompt length (both passes are in `m9_waitlong_sm8650.md`; readings: 100 µs "partial", 80 µs "does not hold")
Varying cells of 6 per length (first 2 calls set aside; full token records compared):

| tokens | 50 | 75 | 110 | 160 | 230 | 330 | 480 | 700 | 1000 | 1400 | 1900 | 2500 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| default, 4 threads (D_LA) | 1 | 0 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 6 | 6 |
| 80 µs wait (W80_LA) | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 4 | 5 | 5 | 6 | 6 |
| 100 µs wait (W100_LA) | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 3 |
| 2 threads (M9-S45b LA / LB) | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 0 | 0 / 0 | 2 / 2 | 6 / 5 | 4 / 5 | 6 / 5 | 6 / 5 | 6 / 6 |

**Post hoc, labelled (one pass, not tested):** the longest prompt a wait keeps clean grows with the wait: 80 µs is clean up
to 330 tokens, 100 µs up to about 1,400 (one cell at 480), and the default varies from 110. If pass B agrees, a wait long
enough for 2,500-token prompts would have to exceed 100 µs on this chip. Same-prompt caveat: up to 1,900 tokens each
length is one prompt (M9-S38's sources); M9-46 found the same length pattern with distinct prompts on the SM8750.

## 3. Genie against llama.cpp (#26)
| chip | Genie | llama.cpp on the same prompts | status |
|---|---|---|---|
| SM8650 | 3B: 0 of 396 reply pairs (agent prompts, M9-S8); 0 of 132 cells up to 1,900 tokens (M9-S52) | 20–24 of 24 long cells vary at 2–3 threads (M9-S45b, M9-S38) | done |
| SM8750 | bundle is Llama 3.2 **1B** W4A16, context 4,096 (G, 03:33) | llama.cpp 1B at 6 threads: 6 of 20 agent prompts vary (M9-S46 D); at 3 threads 0, and 0 on long prompts (M9-S53) | **to run** (spec in TASKS for G's Claude) |

## What I could not verify
- Pass B of M9-S50 (running): the post-hoc length pattern above is from one pass.
- 1 thread on long prompts on the SM8650 (never run).

## 4. Update 18 Nov (G): fix cost and repeatability from the runs since this summary (handoff item 2)
Every number is quoted from the cited report; nothing new is computed except the pooled 3-thread count, marked.
Times are median call time against the default in the same run (laptop-measured). **Energy: no claim on the SM8750**
(every fuel-gauge arm below the gauge's resolution, M9-34, M9-36); the only energy numbers are S's SM8650 gauge
readings (M9-S44), gross, as read.

| setting | chip | what it does | time vs default | energy | source |
|---|---|---|---|---|---|
| **3 threads** | SM8750 | repeatable on agent prompts with 7 models (6 Q4_0 sweep models, Phi-3.5-mini) and 8-bit Llama | 1.08–1.12× (agent diagnosis, 200 held-out prompts × 3), 1.10× (MMLU), 1.03× (Q8_0), 1.11× (Phi); thread curve 1.10× | no claim | M9-S68, M9-S65, M9-S72, M9-S74, M9-36 |
| 3 threads, decisions | SM8750 | 0 / 0 changed of 200 diagnoses; **598 / 598 decisions identical to 1 thread**; accuracy 0.6405 (best of all policies) | 58 % of 1 thread's time | no claim | M9-S68 |
| 3 threads, depth | SM8750 | 0 odd in a 2,000-call session (M9-S54); 0 / 596 under background CPU load (M9-49); 0 / 598 (M9-47). One odd call in a quiet arm (M9-49 Q_b, 1 / 298, reply unchanged) | – | – | M9-S54, M9-49, M9-47 |
| 3 threads, pooled (G, this table) | SM8750 | **1 odd of 3,490 calls** in those four arm sets (M9-S54 1,998 + M9-49 load 596 + M9-49 Q_b 298 + M9-47 598) = 0.03 %, Wilson 95 % 0.005–0.16 % | – | – | sum of the above |
| 4 threads | SM8750 | low rate: 1 / 1,196 (0.08 %), reply text unchanged | ~0.92× of 3 threads' time | – | M9-47 |
| **1 thread** | SM8650 | repeatable on agent prompts, 6 / 6 sweep models, prompts to 2,500 tokens | 1.7–2.1× | ~1.85× (gauge) | M9-S39, M9-S46, M9-S57, M9-S44 |
| **100 µs wait** | SM8650 | repeatable on agent prompts (0 / 596 over 300-call sessions) and GSM8K (0 / 1,000 pairs); "partial" above ~1,400 tokens | +14–18 % | +11–16 % (gauge) | M9-22, M9-S55, M9-S51, M9-S50, M9-S44 |
| 100 µs wait | SM8750 | **not a fix**: 71 / 596 odd, all after call 100 | +19–21 % | no claim | M9-44, M9-20, M9-34 |
| 65 / 70 / 75 µs | SM8750 | not repeatable (raw, M9-S73 running): W65_a 109, W70_a 75, W75_a 78, W75_b 77 odd of 298 | – | – | M9-S73 (unscored, in progress) |
| `-ub 4` | both | repeatable | 7.5× (v79), 7.8× (v75) | – | M9-S44 |
| per-layer sync / copy-out in the server | SM8750 | **not a fix** (M9-S67, M9-S69); as a policy base it still changes 1–2 decisions of 200 | +16–19 % | – | M9-S67, M9-S69, M9-S68 |
| re-ask on the safe setting when a check fires | SM8750 | removes failed calls, **not changed decisions** (1–6 remain) | +1–2 % | – | M9-S68 |

**What the paper can say (adds to section 1):**
- On the SM8750 the 3-thread fix is general (every model and weight type tested), deep (1 odd in 3,490 calls) and
  cheap (3–12 % time); it gives exactly the single-thread answers at about half the single-thread time.
- No detect-and-retry policy replaces it: changed answers pass every check (M9-S68).
- Energy stays unclaimed on the SM8750; on the SM8650 the wait costs +11–16 % and 1 thread about 1.85× by the gauge.

**Not yet in this table:** #57 on the SM8650 (S's, running), #34 (M9-S56) and M9-S73 readings, Phi's SM8650 twin.

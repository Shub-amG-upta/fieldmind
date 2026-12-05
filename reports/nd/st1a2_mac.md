# ST-1a2 / the Apple Neural Engine at maximum stress (ANEMLL Llama 3.2 3B and 1B, G's Mac M5): report

## Status
DONE. Amendment ST-1a2 (`reports/nd/m9_cause_prereg.md`; design S, fixed 2026-11-21 16:27, before any call) and its runner notes 1–7
(G, 16:57, before any counted call).
- **When:** 2026-11-21 17:05 to 2026-11-22 05:33, laptop time.
- **Where:** G's 24 GB Mac (Apple M5, macOS 27.2). No board.
- **Arms:** the 7 registered arms, then G's 4 extra arms (runner note 7, reported separately).

Synthetic plant data (the 20 agent prompts); no energy figures. Data: `results/nd/st1a2_mac/` (`result.json` holds every number below).

## Setup (from the runner notes)
- **3B model:** ANEMLL 0.2.0 Llama 3.2 3B, ctx 1024, LUT8, 4 FFN chunks, full logits; rev 018b2eac…; 114 file sha256s logged. No
  0.3.4 build of the 3B exists (runner note 1).
- **1B model:** ST-1a's ANEMLL 0.3.4 build (arms H1, X3_3).
- **Runner:** `bench/nd_ane_llm.py`, Core ML `CPU_AND_NE`, greedy, a fresh KV state per call. The record per token is
  `{id, logprob, top-20}` in float32, llama.cpp's `tokens` schema.
- **Prompts:** ST-1a's 20, 630–815 tokens; `prompt_ids.json` sha256 ed199444…, checked by the driver.
- **Heat ("hot"):** `yes` on all 10 CPU cores, plus a host llama.cpp Metal server (`-ngl 99`) generating 512-token answers non-stop;
  started 10 min before each hot arm and held to its end. 1,999 GPU completions were logged by the steady clients, and XB's bursty
  client made 48 more (counted from the server log).
- **Thermal:** `pmset -g therm` every 12 calls. `sudo powermetrics` was not available, so there is no temperature in °C (the
  registered fallback, "no thermal reading").

## Results
First 2 calls of each process set aside. "Odd" is counted at three levels (`bench.nd_audit_textlevel.levels`): the full record
(probabilities), the token ids, and the text.

**Registered arms**

| arm | design | calls | odd: record | odd: ids | odd: text | prompts varying | failed | garbage | median call |
|---|---|---|---|---|---|---|---|---|---|
| C_a | 3B cool, cap 60 | 300 | **0** | 0 | 0 | 0 / 20 | 0 | 0 | 4.79 s |
| H | 3B hot, cap 60 | 600 | **0** | 0 | 0 | 0 / 20 | 0 | 0 | 4.97 s |
| P_1 | 3B hot, two processes at once | 300 | **0** | 0 | 0 | 0 / 20 | 0 | 0 | 8.69 s |
| P_2 | (the second, list offset by 10) | 300 | **0** | 0 | 0 | 0 / 20 | 0 | 0 | 8.69 s |
| L | 3B hot, 1,500 back to back | 1,500 | **0** | 0 | 0 | 0 / 20 | 0 | 0 | 5.16 s |
| A | 3B hot, cap 209 | 300 | **0** | 0 | 0 | 0 / 20 | 0 | 0 | 16.08 s |
| H1 | 1B hot, cap 60 | 600 | **0** | 0 | 0 | 0 / 20 | 0 | 0 | 1.97 s |
| C_b | 3B cool, cap 60 (repeat of C_a) | 300 | **0** | 0 | 0 | 0 / 20 | 0 | 0 | 4.79 s |

**G's extra arms (after the registered seven)**

| arm | design | calls | odd: record | odd: ids | odd: text | failed | median call |
|---|---|---|---|---|---|---|---|
| X3_1 / X3_2 / X3_3 | three processes at once (3B, 3B, 1B), hot | 300 each | **0 / 0 / 0** | 0 | 0 | 0 | 8.77 / 8.78 / 4.58 s |
| X8 | 3B hot; GPU load from Llama 3.1 8B | 300 | **0** | 0 | 0 | 0 | 4.99 s |
| XB | 3B, bursty CPU + GPU load (30 s on / 30 s off) | 300 | **0** | 0 | 0 | 0 | 4.84 s |
| XM | 3B hot, plus 8 GB of memory held | 300 | **0** | 0 | 0 | 0 | 4.96 s |

- **Totals:** 0 odd at every level in 5,972 counted calls (4,184 registered, 1,788 extra); 0 failed; 0 garbage.
- **Zero-count bounds** (rule of three): one-sided 95 % upper bound 0.072 % of calls on the registered arms, 0.050 % on all arms.
- **P, across processes:** the two concurrent processes give the same record for all 20 of 20 prompts.
- **Across all arms:** each prompt has exactly one record:
  - 3B, cap 60: 4,800 calls, 20 / 20 prompts, over C_a, H, P, L, C_b, X3_1, X3_2, X8, XB and XM;
  - 1B, cap 60: 900 calls, 20 / 20 prompts, over H1 and X3_3. These are also **equal to ST-1a's 1B records** (cool Mac, the day
    before) for 20 / 20.
- **Thermal:** 500 `pmset` readings; **none** recorded a thermal or performance warning.

## Pre-registered reading
**1, "the ANE repeats even hot, bigger and concurrent":** 0 record-level odd calls in every arm. The extra arms give the same reading.
- **Expected (a guess):** 1. **Held.**

## What it means, in plain words
1. **Apple's Neural Engine, running a whole 3B language model, gave the same answer every time,** down to the last bit of every top-20
   probability. It held under every stress we could apply:
   - every CPU core and the GPU busy;
   - 1,500 calls back to back;
   - 209-token answers;
   - two and three model processes sharing the Neural Engine;
   - an 8B model loading the GPU;
   - bursty load;
   - 8 GB of memory taken.
2. **The answers do not depend on the session either:** the 1B gives today, hot, exactly the records it gave yesterday on a cool Mac.
3. **Concurrency only costs time** (8.7 s per call with two processes against 5.0 s alone). That contrasts with LiteRT on Qualcomm's
   NPU, whose answers changed only in its two-process tier (M9-S117, both chips).
4. **Limits** (as registered):
   - Core ML / ANEMLL, not llama.cpp, so the engine and the chip maker are still confounded;
   - LUT quantization, and an older (0.2.0) build for the 3B;
   - no temperature in °C (no sudo), so "hot" here means maximum CPU and GPU load, and macOS recorded no thermal warning;
   - one Mac;
   - ANE placement rests on the speed contrast (4.89 s with the Neural Engine against 33.6 s on CPU + GPU), not on power.

## Verification
| step | result |
|---|---|
| ran it | 11 arms, 6,000 calls, 0 failed; the driver checked the pre-registration, `prompt_ids.json`'s sha256 and every arm's row count |
| self-tests | `tests/test_nd_ane_llm.py` 7 pass; M9-52's `tests/test_nd_ane.py` 3 pass; the runner is unchanged since runner note 2 |
| independent re-derivation | a separate hash (sha1 over `repr` of id, log-probability and sorted top-20, all calls, first two included), pooled across arms: 1 distinct record per prompt (3B 20 / 20 over 4,800 calls; 1B 20 / 20 over 900, equal to ST-1a's). The per-arm audit (`record_hash`, first two set aside) agrees: 0 odd |
| mutation check | runner unchanged; ST-1a's checks stand (rounding log-probabilities fails 2 tests; a broken offset rotation is caught) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| longer answers take longer | A > H | 16.08 vs 4.97 s | OK |
| two processes share the Neural Engine | P ≈ 2 × H | 8.69 vs 4.97 s (1.75×) | OK |
| CPU + GPU load slows the ANE little | H ≈ C_a | 4.97 vs 4.79 s | OK |
| the 1B is faster than the 3B | H1 < H | 1.97 vs 4.97 s | OK |

## Disagreements recorded, not resolved
- **Model build:** the amendment names an ANEMLL 0.3.4 3B; none exists, so 0.2.0 was used (runner note 1, before any counted call).
- **Swap slowdown in H:** from call 471, 75 calls took over 10 s (up to 43 s); the median stayed 4.97 s. Heavy swapping while other
  apps (WebKit, about 11 GB) used memory. The records are unaffected (0 odd). The user's apps were not closed.
- **XB's load count:** the bursty client does not log its completions, so the driver's GPU count did not move during XB. The GPU
  server's own log shows 48 completions of 512 tokens across the arm, matching 30 s on / 30 s off.
- **The driver stalled for 38 min after XB:** stopping the loads waited on the GPU server, which stayed alive while one orphaned
  curl request was still attached. I ended both load processes (no data touched), and XM ran normally. This idle time is outside
  every arm.

## Blocked / needs a decision
None.

## What I could not verify
- **The chip temperature in °C and the ANE's power draw** (`powermetrics` needs sudo).
- **Whether a Q4_0-style quantization, or llama.cpp itself, on the ANE would behave the same:** no such path exists.

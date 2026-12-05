# nd module 2 / which setting moves the NPU jitter: pre-registration

**Fixed 2026-11-11 about 23:35 (laptop time), before any module 2 run.** Human request: "Change one thing at a time: grammar
off, shorter prompts, an 8-bit model, cool vs hot chip. Do this overnight." All prompts come from synthetic plant data
(except GSM8K, public). Only model calls run on the board. No energy figures.

## Fixed for every arm
- **Board:** QIDK `ab8f6592`, NPU lane, pinned build 99b95488c, standard lane flags, one lane at a time.
- **Boot:** the current one (boot 3, since the 15:42 reboot); no reboot during module 2.
- **Probe:** `bench/nd_probs.py`, top-20 log-probabilities, temperature 0, seed 0, `cache_prompt` false.
- **Pacing:** `bench/nd_queue.sh`, with a fresh server per arm and the m1 cooling rule before each arm (except the hot half of A4).

## Arms (one change each)
| arm | model | requests | grammar | cap | reps | compared with |
|---|---|---|---|---|---|---|
| A0 baseline | Llama 3.2 3B Q4_0 (`5aa3ece5…`) | `nd_requests.json`, 100 agent prompts (median 2,468 characters) | on | 60 | 5 | – |
| A1 grammar off | same | `nd_m2_nogrammar.json` (grammar null, otherwise byte-identical) | off | 60 | 5 | A0 |
| A2 short prompts | same | `nd_m2_gsm8k_short.json`, 100 GSM8K prompts (median 349 characters) | off | 60 | 5 | A1 |
| A3 8-bit | Llama 3.2 3B Q8_0 (`d91f61ab…`, same weights, built at the pinned commit) | `nd_requests.json` | on | 60 | 5 | A0 |
| A4 cool / hot | Q4_0 | `nd_m2_first50.json`, the first 50 agent prompts | on | 60 | 2 + 2 | cool vs hot, one server |
| A0b baseline again | as A0 | as A0 | on | 60 | 5 | A0 (night drift) |

**A4 procedure:**
1. Cool start (`cpu_max_c` ≤ 35.1 °C), then 2 passes over the 50 prompts.
2. On the same server, with no cooling, 3 warm-up passes over all 100 prompts, recorded but not scored.
3. 2 passes over the 50 prompts, hot.

Chip temperature is read before every pass.

**A2 is not a pure length change:** short and long prompts also differ in content. That is stated as a limit.

## Measures (`bench.nd_probs analyse`)
- **Main:** jitter, the spread of the chosen token's log-probability across calls at positions where all calls share the
  same tokens so far. Reported as the share bit-identical, plus the median and p90 of the spread when non-zero.
- **Also:**
  - differing reply pairs;
  - split-margin median;
  - far-off calls, at `FAR_OFF_NATS` = 1.0, unchanged.

## Decision rule (fixed now)
1. **Night drift = |A0 − A0b|** on the jitter median.
2. **A factor "moves the jitter"** when its jitter median differs from its comparison arm by more than **2 × night drift**
   **and** by more than **20%**. Otherwise it "does not move it on this evidence".
3. **"Bit-identical" (jitter = 0) under any arm** is reported as such: that setting removes the jitter.

## Expected direction, stated before running
| factor | expectation | reason |
|---|---|---|
| grammar off | **no change** | the probe reads raw log-probabilities before the grammar, so the arithmetic is the same |
| shorter prompts | **no stated direction** | the phone diagnosis put a v73 fault in multi-token matrix multiply; whether v75 jitter depends on prompt length is open |
| 8-bit | **no stated direction** | different kernels |
| hot vs cool | **no change** | if thermal throttling changed the arithmetic, hot would differ |

## Not changed
- No thresholds.
- No agent code.
- No episode.
- The m4 results from the other boots are not compared with these arms: the CPU result showed that a boot can change
  arithmetic, so only same-boot arms are compared.

## Amendment M2-1 (2026-11-12 about 01:45, POST HOC: added after seeing A2)
- **What A2 showed:** short GSM8K prompts nearly removed the jitter: 61.6% bit-identical, median 0.00038 nats, against
  A1's 0.25% and 0.0101.
- **The confound:** short and long prompts also differ in content.
- **Within the agent prompts:** jitter against prompt length gives Spearman rho 0.10. That range is too narrow (about
  25%) to decide.
- **Added arm A2b:** the A2 requests, each prefixed with neutral filler text to the agent prompts' median length (2,468
  characters); grammar off, cap 60 (`reports/data/nd_m2_gsm8k_padded.json`). **A2b against A2 changes the length only.**
- **Reading, fixed now:**
  - A2b jitter close to A1's (long prompts): length drives it;
  - close to A2's: content does;
  - in between: both.

  The decision rule above (2 × night drift and 20%) applies to A2b against A2.

Because the arm was added after seeing data, it is labelled post hoc in every report.

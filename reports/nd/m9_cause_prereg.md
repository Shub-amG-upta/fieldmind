# nd module 9 / which NPU backend setting carries the jitter: pre-registration

**Fixed 2026-11-12 about 18:00 (laptop time), before any m9 run.**

- **Human request:** "if there's anything you wish to run [on the] sm8650, keep doing it after this run" (board free until
  about 21:00).
- **Rank:** this is addition #1 of `paper_nd/PROGRESS.md` section 9 (find the cause), started on v75 instead of waiting for
  the SM8750.
- **Data:** all prompts come from synthetic plant data. Only model calls run on the board. No energy figures.

## Question
At temperature 0 and one request at a time, the NPU's chosen-token log-probabilities differ between identical calls
(about 0.01 nats; m4, m2). **Does changing one backend setting remove the difference (bit-identical calls) or shrink it?**

A setting that removes it locates the cause, for example the work split across HVX threads, or the HMX matrix unit.

## Fixed for every arm
- **Board:** QIDK `ab8f6592` (SM8650, v75), the current boot (rebooted about 17:13). No reboot during m9.
- **Server:** NPU lane, pinned build 99b95488c, standard lane command.
  - The arm's one change goes in through `bench.board` `ND_LANE_ENV` / `ND_LANE_ARGS` (whitelisted, tests in
    `tests/test_nd_board_knobs.py`).
  - Llama 3.2 3B Q4_0 (`5aa3ece5…`).
- **Requests:** `reports/data/nd_m9_first20.json`, the first 20 agent prompts of `nd_requests.json`, unchanged (grammar
  on, cap 60, median 2,423 characters). 5 repeats, so 100 calls per arm.
  - Fewer prompts than m2 because single-thread or vector-only arms may be several times slower.
  - At 20 prompts, m2's A0 and A0b together gave 453 identical-prefix positions, 0.0% bit-identical, median 0.0133. That
    is what the baseline is expected to show.
- **Probe:** `bench/nd_probs.py`, unchanged (top-20 log-probabilities, temperature 0, seed 0, `cache_prompt` false).
- **Pacing:** `bench/nd_queue.sh`, unchanged. A fresh server per arm, and the m1 cooling rule (at least 10 min and
  ≤ 35.1 °C) before each arm.
- **Deadline:** no arm starts after 20:30. Arms are listed in priority order; those not reached are reported as not run.

## Arms (one change each, priority order)
| arm | change | what it tests |
|---|---|---|
| B0 | none (baseline, this boot) | – |
| B1 | `GGML_HEXAGON_NHVX=1` (one HVX thread instead of all) | the work split across threads |
| B2 | `GGML_HEXAGON_NHMX=0` (no HMX matrix unit; matrix multiply and attention on HVX) | the HMX unit |
| B3 | `-fa off` (attention as separate operations instead of the fused FLASH_ATTN_EXT kernel) | the fused attention kernel (53 slight test-backend-ops failures on v75) |
| B0b | none (baseline again) | drift over the session |
| B4 | `GGML_HEXAGON_FA_SELECT=1` (fused attention on HVX, not HMX) | HMX in attention only |
| B5 | `GGML_HEXAGON_MM_SELECT=1` (matrix multiply on HVX, not HMX) | HMX in matrix multiply only |

**Startup check:** for every arm, the lane log must show all layers offloaded to HTP0. If an arm's setting moves layers or
operations to the CPU, the arm is reported, and that fact is stated. NPU threads reported by the log are recorded.

## Measures (`bench.nd_probs analyse`, per arm)
1. **Main:** `share_bit_identical` and `spread_median_when_nonzero` at identical-prefix positions.
2. **Also:** differing reply pairs (of 200), far-off calls, and the call latency median (cost of the setting).

## Decision rule (fixed now)
- **"Removes the jitter":** `share_bit_identical` ≥ 0.95 in that arm.
- **"Moves the jitter":** the spread median differs from B0 by more than 2 × |B0 − B0b| and by more than 20% (m2's rule).
  If B0b was not reached, the threshold is 20% only, and that is stated.
- **Otherwise:** "does not move it on this evidence".

## Expected, stated before running
| arm | expectation | reason |
|---|---|---|
| B0, B0b | about 0% bit-identical, median about 0.01 | m2 / m4 |
| B1 one thread | **no stated direction.** If the varying split across threads causes it, about 100% bit-identical | the leading hypothesis, untested |
| B2 no HMX | no stated direction | – |
| B3 `-fa off` | no stated direction | – |
| B4, B5 | no stated direction | – |

## Not changed
- No thresholds, no agent code, no episodes, no model files.
- Results from other boots are not compared with these arms (the CPU per-boot result: only same-boot arms are compared).

## Amendment M9-1: the same test on the SM8750 (fixed 2026-11-12 about 21:05, BEFORE any SM8750 m9 run)
The human connected an SM8750 board and asked for this idea to be run on it. The SM8650 results are known (see
`reports/nd/m9_cause.md`), so this is a **replication on a second chip generation**, with every rule above unchanged
except as listed here.

**Board:** serial `1d9c8f40`, `ro.soc.model` SM8750P, Hexagon **v79**.
- **Lane log:** `HTP0 hwinfo: threads 6, hvx 6, hmx 1, vtcm 8 MB`. The NPU has **6 threads** where the SM8650 had 4. The
  session loads `libggml-htp-v79.so`, with 29/29 layers on HTP0.
- **Package:** the same pinned build, 99b95488c: the Docker rebuild used in m3 (`~/nd-m3-build/pin-99b95488c/pkg`), whose
  lib folder has the v79 library.
  - The whole-package sha256 is equal on laptop and board (`88868556…`).
  - The model sha256 is equal (`5aa3ece5…`).
  - `--version` prints commit 99b95488c.
  - Smoke test: "The capital of France is" → " Paris…".
- **Disk:** the board had 2.7 GB free, with other users' Genie/QAIRT files that we did not touch. Only Llama 3B fits, so
  the Qwen3 arms are not possible yet.

**Cooling threshold:** this board idles at 34.6–35.7 °C (6 readings over 3 min at 20:57–20:59), so 35.1 °C may never be
met. `bench/nd_queue.sh` now takes `COOL_C` (default 35.1, unchanged for the SM8650). **For the SM8750, COOL_C = 36.0**:
the idle maximum, 35.7, rounded up. The 10-minute minimum gap is unchanged.

**Arms, in priority order** (requests, model, probe and reps as above). One arm is new, B6, fixed now and before any run:

| arm | change |
|---|---|
| B0 | none |
| B1 | `GGML_HEXAGON_NHVX=1` |
| B3 | `-fa off` |
| B0b | none (again) |
| B5 | `GGML_HEXAGON_MM_SELECT=1` (not reached on the SM8650) |
| **B6 (new)** | `GGML_HEXAGON_NHVX=2`: does a partial thread reduction suffice? No stated direction |
| B2 | `GGML_HEXAGON_NHMX=0` |
| B4 | `GGML_HEXAGON_FA_SELECT=1` |

**Deadline:** no arm starts after 2026-11-13 09:00.

**Decision rule:** the same, with drift = |B0 − B0b| on this board. SM8650 and SM8750 numbers are compared only as
"same verdict or not", never pooled.

**Expected (stated before running):**
- B0 varies (most of the replies are not bit-identical).
- **If the mechanism is the same on v79:** B1 is at least 95% bit-identical and B3 moves the jitter.
- Any other outcome is reported as a difference between the chips.

## Amendment M9-2 and M9-3: overnight on the SM8750 (fixed 2026-11-13 about 00:10, BEFORE any of these runs)
Human request: "do the board work qwen3 … keep doing work … overnight". The SM8750 results so far
(`reports/nd/m9_cause_sm8750.md`) are known. These are follow-ups, labelled as such, and are never pooled with M9-1.

**Board space:** 0.96 GB free; Qwen3 is 1.46 GB.
- Our own Llama 3B file on the board (pushed 12 Nov, laptop copy sha256 `5aa3ece5…`) is removed for M9-2 and pushed again
  for M9-3.
- Nothing else on the board is touched.
- Every push is checked by sha256 against `bench.board.CANDIDATES`.

**Fixed for both:** board `1d9c8f40`, the current boot, the pinned build, probe, 5 reps, `nd_queue.sh` with COOL_C = 36.0
and the 10-minute gap. No arm starts after 2026-11-13 09:00. Arms run in the order listed; those not reached are reported
as not run.

### M9-2: Qwen3-1.7B Q4_0 (`4a4ebf10…`), the other model that varies on the NPU (m1b: 10.7% of pairs on the SM8650)
Requests: `reports/data/nd_m9_first20.json`, the same 20 agent prompts as M9-1.

| arm | change |
|---|---|
| Q-B0 | none |
| Q-B1 | `NHVX=1` |
| Q-B6 | `NHVX=2` |
| Q-B0b | none (again) |
| Q-B5 | `MM_SELECT=1` |
| Q-B3 | `-fa off` |

**Expected, stated now:**
- Q-B0 varies (most positions not bit-identical).
- **If the mechanism is the same for this model:** Q-B1, Q-B6 and Q-B5 are at least 95% bit-identical, and Q-B3 does
  not move the jitter (as Llama on v79).
- Any other outcome is reported as a model difference.

### M9-3: Llama 3.2 3B on all 100 agent prompts, to firm up the 20-prompt result
Requests: `reports/data/nd_requests.json`, the 100 prompts of m1. This gives 500 calls per arm.

| arm | change |
|---|---|
| L-B0 | none |
| L-B6 | `NHVX=2` |
| L-B1 | `NHVX=1` |
| L-B0b | none (again) |

**Expected:** L-B6 and L-B1 at least 95% bit-identical, and L-B0 and L-B0b vary.

**Decision rule:** as above, with drift taken within each amendment's own pair of baselines.

### Amendment M9-4 (2026-11-13 about 00:40, before any M9-2 or M9-3 arm ran)
M9-2/M9-3 were paused at 00:10, during the first arm's cooling wait and with no data written, at the human's request:
Shubham's handoff (S1, S2, F3) runs first.
- **Resume:** they start automatically once that driver exits (expected about 06:30).
- **Deadline:** no arm starts after **2026-11-13 14:00**, instead of 09:00. Nothing else changes.
- **Board:** Llama 3B, Qwen3, gemma and Qwen2.5 are all on the board now, after the previous user's gemma-4 and Qwen3.5
  folders were deleted on the human's instruction. So no model swap is needed.
- **Boot:** the same boot as M9-1 (uptime about 13,500 s at 00:34).

### Amendment M9-5: temperature control on the SM8750 (fixed 2026-11-13 about 06:25, BEFORE these runs)
**Why:** on the SM8750, every arm that removed the jitter *ended* cooler (62–77 °C) than every arm that did not (81–95 °C),
for Llama and Qwen3 alike. So the thread and HMX settings are confounded with chip temperature there.

On the SM8650 the confound does not hold: baselines ended at 67 °C and varied on 20/20 prompts, while `-fa off` ended at
66 °C and varied on 2/20. These two arms separate the factors.
- **H-cool:** the default 6-thread lane, kept cool. The 20 prompts are run 5 times, **each pass as its own job with the
  cooling rule before it** (COOL_C = 36.0, at least 10 min). One pass takes about 46 s, so the chip should stay well below
  80 °C. Reps = 1 per job (m1: a server restart adds nothing on the NPU).
- **H-hot:**
  1. A warm-up job: the default lane, 20 prompts × 5, scored as a hot baseline, with the normal cooling before it.
  2. Then **immediately, with no cooling**, `NHVX=2`, 20 prompts × 5. The chip should be above 80 °C at its start.

**Model:** Llama 3B, the same requests (`nd_m9_first20.json`). Chip temperature is logged before and after every job.

**Reading, fixed now:**
- **H-cool varies** (< 95% bit-identical) **and H-hot is ≥ 95% bit-identical:** temperature does not decide it; the
  thread configuration does.
- **H-cool ≥ 95% bit-identical:** heat (or the clock state that goes with it) is involved. The m9 thread result must then
  be reported as confounded.
- **H-hot < 95%:** heat can break even the two-thread setting.
- **Anything else:** reported as is.

**Timing:** runs after M9-3. No job starts after 14:00.

### Amendment M9-6 (2026-11-13 about 07:00, after M9-3's first arm and before any M9-5 call)
**What happened:** M9-3's L-B0 (Llama, 100 prompts × 5, 06:18–06:50) had **34 of 500 calls fail** with HTTP 500.
- **The failure:** the model chose token "@" (id 31), which the reply grammar cannot continue. It is the same failure as
  F3 and as the B3/B4 failures.
- **The pattern:** bursts of 4–8 consecutive calls in passes 0, 2, 3 and 4, on different prompts in each pass.
- **Consequence:** `nd_queue.sh` stops on any client failure, so M9-3 stopped after L-B0. M9-5 was stopped during its first
  cooling wait, before any call.

**Change (applies to M9-5 and the rest of M9-3):**
- `nd_queue.sh` with `ALLOW_ERRORS=1` records a failed call as data and continues. The default is unchanged.
- Jitter is computed over `ok` calls only, as `bench.nd_probs analyse` already does.
- Each arm also reports its failure count and their burst positions.

**Added reading for M9-5:** compare the failure rate in H-cool with H-hot. More failures when hot would tie the "@" failure
to temperature.

**Order:** M9-5 first, then M9-3's remaining arms (L-B6, L-B1, L-B0b), to 14:00. L-B0 is kept as run.

### Amendment M9-7: the SM8750's operation checker, and the two stable models (fixed 2026-11-13 about 11:35, BEFORE these runs)
Human: "continue running for determinism paper" (Shubham's S3 paused). Same board and boot.

**A. Operation checker on v79.** `bin/test-backend-ops test -b HTP0 -o <op>`, pinned build, board idle, as the v75 check
(m2 addendum).
1. **The v75 list once:** MUL_MAT, FLASH_ATTN_EXT, ADD, MUL, RMS_NORM, ROPE, SOFT_MAX, CPY, GET_ROWS, SET_ROWS.
2. **Then MUL_MAT and FLASH_ATTN_EXT 3 times each at the default threads, and 3 times each with `GGML_HEXAGON_NHVX=2`.**

**Measure:** failure count and the set of failing cases per run.

**Reading, fixed now:** if the failing set changes between default runs (as in llama.cpp #26759) but not between
two-thread runs, the kernel-level variation matches the answer-level result. Anything else is reported as is.

**B. gemma-3-1b and Qwen2.5-0.5B** (on the SM8650 their NPU replies never varied, m1b).
1. Default threads, 20 agent prompts × 5 (`nd_m9_first20.json`), the probe and rules as M9-1.
2. Then, for each model whose default arm is under 95% bit-identical, `NHVX=2` on the same prompts.

**Expected (stated now):**
- their word probabilities may still vary (they had no near-ties on the SM8650, which would hide jitter);
- if they vary, two threads make them ≥ 95%.

**Failed calls** are recorded (M9-6). No job starts after 2026-11-13 20:00.

**M9-7 A, design flaw found after running (2026-11-13 11:40):** `test-backend-ops` draws its test tensors from
`std::random_device` on every run (`tests/test-backend-ops.cpp` line 66). So a failing set that changes between runs is
expected from the inputs alone. The repeat comparison cannot answer its question, and its pre-registered reading is not
applied.
- The single-run v79 results stand as a descriptive check: MUL_MAT 789/789 pass; FLASH_ATTN_EXT 2,565/2,595 (30 fail).
- The repeat counts are reported only as counts: default 44, 40, 39; NHVX=2 44, 39, 36 failures.

## Amendment M9-8: thread-count sweep on the SM8750 (fixed 2026-11-13 about 15:40, BEFORE any of these runs)
Human: "it will help if we are able to find some correlation [between number of threads and results]". So far the v79 data
has only 1, 2 and 6 HVX threads (M9-1), so it shows a switch, not a relation. 3, 4 and 5 were never run.

**Fixed for every arm:** Llama 3.2 3B Q4_0 (`Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`), NPU lane, the 20 agent prompts
× 5 (`reports/data/nd_m9_first20.json`), the probe, cooling (`COOL_C=36.0`, ≥10 min between arms) and failure rules as
M9-1/M9-6. One knob per arm: `GGML_HEXAGON_NHVX=N`. N=6 is set explicitly (it is the default, M9-1 lane logs).

**Arms:** N = 1…6, twice. Pass A order 4, 1, 6, 3, 5, 2; pass B the reverse (2, 5, 3, 6, 1, 4), so that time since boot and
chip heat are not lined up with N. 12 arms. Starts after M9-7 B ends. No arm starts after 2026-11-13 22:30.

**Validity:** an arm counts only if its lane log prints `hwinfo: threads N, hvx N`. Otherwise it is reported and excluded.

**Measures per arm:** share of identical-prefix positions with bit-identical log-probabilities; reply pairs that differ;
failed calls (incl. the "@" token); median call latency; chip temperature before and after.

**Reading, fixed now** (on the bit-identical share `s(N)`, both passes):
1. **Threshold at k:** for some k, every arm with N ≤ k has s ≥ 0.99 and every arm with N > k has s < 0.95, in both passes.
2. **Graded:** not a threshold, and Kendall's tau-b between N and s over all 12 arms is ≤ −0.6, and the per-pass taus have
   the same sign.
3. **Otherwise:** no consistent relation over N; reported as is.
- **Caveat on size:** the default (N=6) share was 0.002 in one arm and 0.119 in another on the same boot (M9-1 B0, B0b), so
  a difference between two N smaller than the two passes' spread at the same N is not read as a trend.
- **Speed:** median latency against N is reported with no decision rule.
- The M9-1 arms (1, 2, 6 threads, earlier boot) are shown beside it, not pooled.

**Expected (stated now):** N = 1 and 2 reach 100% again (replicating M9-1 on a new boot). For 3–5 there is no derived
prediction; the guess, recorded only so it can be wrong, is a threshold at k = 2.

## Amendment M9-9: which HMX matrix-multiply loop carries the v79 variation (fixed 2026-11-13 about 16:10, BEFORE these runs)
Human: "yes" to step 1 of the cause search (start after M9-8). The source reading is in `paper_nd/NOVELTY_REVIEW.md` §6b.

**What the pinned source says** (`htp/matmul-ops.h`, `ggml-hexagon.cpp`):
- A matrix multiply with m ≤ 4 rows (`HTP_MM_HMX_MIN_NROWS`) runs on HVX. That covers token-by-token generation.
- 4 < m ≤ 32 uses the HMX **synchronous** loop: dequantise, then HMX, then copy out, in turn.
- m > 32 (`htp_mm_hmx_pipeline`) uses the HMX **pipelined** loop: HVX threads dequantise the next weight chunk and copy out
  the previous result while the HMX unit computes.
- m is the prompt batch, set by the server's `-ub` (default 512; our prompts are 526–865 tokens).
- On v79, `MM_SELECT=1` (no HMX matrix multiply) removed the variation, and `-fa off` did not (M9-1).

**Fixed for every arm:** Llama 3.2 3B Q4_0, NPU lane, default 6 HVX threads, 20 agent prompts × 5, the probe, cooling and
failure rules as M9-1/M9-6.

**Arms, in this order** (one change each; a baseline at each end, because the default's share moves between arms):
| arm | setting | prompt matrix multiply | attention |
|---|---|---|---|
| U0 | none | HMX pipelined | default |
| U32F | `-ub 32 -fa off` | HMX synchronous | not fused |
| U32 | `-ub 32` | HMX synchronous | default |
| U64F | `-ub 64 -fa off` | HMX pipelined (smaller chunks) | not fused |
| U4F | `-ub 4 -fa off` | HVX (control: expected like `MM_SELECT=1`) | not fused |
| U0b | none | HMX pipelined | default |

No arm starts after 2026-11-14 01:00.

**Reading, fixed now** ("repeatable" = ≥ 0.99 bit-identical; "varies" = < 0.95):
1. **U32F repeatable and U64F varies:** the variation needs the pipelined HMX loop. The next step looks at the overlap of
   HVX threads and the HMX unit inside it.
2. **U32F and U64F both vary:** the variation does not need the pipeline. The next step looks at the HMX kernel or the
   activation staging, which both loops share.
3. **U32F and U64F both repeatable:** a smaller prompt batch alone removes it. The next step tests `-ub` sizes, not the
   loop type.
4. **U4F must be repeatable.** If it varies, the `MM_SELECT=1` result does not transfer to this route, and points 1–3
   are not read.
5. **Anything else:** reported as is.

U32 (fused attention on) is reported beside U32F. On v79 attention did not matter for Llama (M9-1), so it is not part of
the reading.

**Expected (stated now):** reading 1, on the guess that the HVX–HMX overlap matters. It is a guess, not derived.

## Amendment M9-10 (2026-11-13 about 17:10): the board is lent to Shubham's QIDK handoff between M9-8 pass A and pass B
Human (17:05): run Shubham's QIDK handoff (`HANDOFF_QIDK_RUNS.md` on `fe-baseline`, runs A and B, about 4.5–5 h) now.
- **The pause:** M9-8 stops after pass A (arm TA2), during the cooling wait before TB2, so no arm is cut.
- **Then:** pass B (TB2, TB5, TB3, TB6, TB1, TB4, the same order) and then M9-9 run after Shubham's driver ends.
- **Deadlines moved:** M9-8, no arm starts after 2026-11-14 07:00 (was 2026-11-13 22:30); M9-9, after 2026-11-14 10:00
  (was 2026-11-14 01:00).
- **Seen before this amendment:** pass A results TA4 0.960, TA1 1.000, TA6 0.005 and TA3 1.000, and TA5 running. The
  reading rules, arms and order are unchanged. Only the start times move.
- **New condition:** pass B runs hours after pass A, possibly on a warmer room and after other jobs. The reading still
  needs both passes. Any pass A vs pass B difference at the same N is reported, not adjusted.
- **Laptop load:** the 4-bit confirmation's laptop run (Shubham's `HANDOFF_4BIT.md` step 4, 10–12 h) may run on this
  laptop at the same time. Call latency is timed on the laptop, so latency in those hours is marked as taken under laptop
  load. Bit-identity is measured on the board's outputs and is not affected.

## Amendment M9-11: thread-count sweep on the SM8650 (fixed 2026-11-13 about 17:30, BEFORE any of these runs)
Human (17:30): the SM8750 goes to Shubham's laptop; the SM8650 is connected for our runs.
- **M9-8 status:** pass A is complete (TA4 0.960, TA1 1.000, TA6 0.005, TA3 1.000, TA5 0.669, TA2 1.000). Pass B waits
  for the SM8750 to be back, with the same order and rules, and its deadline is set then.
- **This amendment is the v75 counterpart.** Every pass A result above was seen before it was written. Its design copies
  M9-8, so nothing in it was chosen from those results except the decision to run it.

**Board:** QIDK SM8650 (serial `ab8f6592`, Hexagon v75, 4 HVX threads, 1 HMX). The pinned build 99b95488c with
`libggml-htp-v75.so`; `--version` must print commit 99b95488c, and the model sha256 must equal `bench.board.CANDIDATES`.

**Fixed for every arm:** as M9-8, except the chip:
- Llama 3.2 3B Q4_0, NPU lane, 20 agent prompts × 5 (`nd_m9_first20.json`);
- the probe and failure rules as M9-1/M9-6;
- the SM8650 cooling rule (`COOL_C` = 35.1 °C, the `nd_queue.sh` default, as M9-0, and ≥ 10 min between arms);
- one knob: `GGML_HEXAGON_NHVX=N`, N = 1…4, with 4 the default.

**Arms:** pass A in the order 3, 1, 4, 2; pass B in reverse, 2, 4, 1, 3. 8 arms. No arm starts after 2026-11-14 06:00.
- **Validity:** an arm counts only if its lane log prints `hwinfo: threads N, hvx N`.

**Reading:** the M9-8 rules unchanged (threshold at k / graded / none; incomplete if any of the 8 arms is missing), via
`results/nd/m9_threads_sm8750/analysis.py --nmax 4`.
- The v75 m9 arms (B0 0.21%, B0b 0.0%, B1 100%; earlier boot) are shown beside it, not pooled.

**Expected (stated now):**
- N = 1 reaches 100% again (replicating M9 B1).
- For N = 2 and 3 there is no derived prediction. v75's main site differs from v79's (fused attention, not matrix
  multiply), so v79's pass A pattern is not assumed to carry over.

## Amendment M9-12: the same thread sweep with Qwen3-1.7B on the SM8650 (fixed 2026-11-13 about 19:46, BEFORE these runs)
**Why:** M9-11 (Llama, SM8650) read "threshold at k = 1", and its share fell with every added thread. One model cannot
show that this is a property of the backend rather than of Llama's graph. Qwen3 is the other model whose replies vary on
the NPU (m1b: 10.7% of pairs on the SM8650).
- **Seen before this was written:** all of M9-11's results.
- **Design:** a copy of M9-11 with one change, the model.

**Fixed:** as M9-11, except the model: Qwen3-1.7B Q4_0 (`Qwen3-1.7B-Q4_0-pure-embq8.gguf`, sha256 `4a4ebf10…`). The
same 20 prompts (as M9-2), the same probe, cooling (35.1 °C, ≥ 10 min) and failure rules. NHVX = 1…4. Pass A in the
order 3, 1, 4, 2; pass B 2, 4, 1, 3. No arm starts after 2026-11-14 06:00.

**Reading:** the M9-8 rules via `analysis.py --nmax 4`, unchanged.

**Expected (stated now, from M9-11, not derived):** a threshold at k = 1, with the share falling as threads are added.
**A different k for Qwen3 is a finding, not a failure.**

## Amendment M9-13: does current llama.cpp still vary? (fixed 2026-11-13 about 22:05, BEFORE these runs)
**Why:** between our pin (99b95488c, 3 Oct) and master `adde94c11` (11 Nov) there are 54 Hexagon commits. They rewrite
about half of `htp/matmul-ops.c` and `work-queue.c`, and from 7 Nov (#31857) they set the HVX count separately from the
thread count: default `n_hvx = min(hw threads − 1, hw hvx)`. Every NPU result so far describes the pinned build.

**Build:** master `adde94c11`, the Docker build already used on the phone (m1c; toolchain v0.8 digest `e39e5e9c…`,
libraries v73–v85). Pushed to the SM8650 at `/data/local/tmp/llm/nd_m3/master-adde94c` on 2026-11-13 22:00: 141 of 141
files equal by sha256; `--version` prints `commit adde94c11`.

**Fixed for every arm:** SM8650 `ab8f6592`, Llama 3.2 3B Q4_0 (`5aa3ece5…`), NPU lane, the 20 agent prompts × 5, the probe,
the lane flags of `bench.board` (unchanged), the SM8650 cooling rule (35.1 °C, ≥ 10 min). One knob: `GGML_HEXAGON_NHVX`.

**Arms:**
- D (unset: master's default), and N = 1, 2, 3.
- Pass A in the order D, 1, 3, 2; pass B in the order 2, 3, 1, D. 8 arms.
- **Starts:** after Shubham's SM8650 runs end (`run_sm8650_6_1_2.sh`). No arm starts after 2026-11-14 14:00.
- **Validity:** the master lane log prints `hwinfo: threads <hardware threads>, hvx <n_hvx>`, so an arm counts only if
  `hvx N` matches. For D the logged `hvx` value is recorded, and that is master's default here.

**Measures:**
- **Primary, as M9-8 to M9-12:** bit-identical share over all calls; reply pairs differing; median latency; temperature.
- **Secondary, pre-registered now** because of the first-call effect (M9-12): the same share with each session's first
  call set aside.

**Reading (on the primary measure, both passes):**
1. **"Persists in current llama.cpp":** D < 0.95 in both passes.
2. **"Fixed upstream at the default":** D ≥ 0.99 in both passes.
3. **"Partly":** anything else.
- **Thread relation:** N = 1, 2, 3 are read with the M9-8 rules (`analysis.py --nmax 3`), and set beside pinned M9-11
  (100 / 85 / 33–46%). They are not pooled.

**Expected (stated now, not derived):** no prediction. **Any outcome is reported in the paper**, including "fixed
upstream", which reframes the paper as a measurement of a since-fixed problem.

## Amendments M9-14 and M9-15: current llama.cpp, and Qwen3's thread sweep, on the SM8750 (fixed 2026-11-14 about 00:02, BEFORE these runs)
Human (2026-11-14, about 00:00): "run 1 and 2 after these [M9-8 pass B and M9-9] will be done".
- **Seen before this was written:** M9-11 and M9-12 (SM8650, done) and M9-13's first arm on the SM8650 (master default
  0.0%, `hvx 4`). M9-8 pass B and M9-9 have not started any call.

**Common to both:** SM8750 `1d9c8f40`; the 20 agent prompts × 5; the probe; the SM8750 cooling rule (36.0 °C, ≥ 10 min);
failed calls recorded (M9-6). Both run after M9-9 ends.
- **Primary measure:** bit-identical share over all calls.
- **Secondary, pre-registered:** the share with each session's first call set aside (M9-13).

### M9-14: current llama.cpp master `adde94c11` on the SM8750
- **Build:** the same Docker build as M9-13 (it has `libggml-htp-v79.so`), pushed to
  `/data/local/tmp/llm/nd_m3/master-adde94c`. Every file must be equal by sha256 and `--version` must print `commit
  adde94c11`, or nothing runs.
- **Model and knob:** Llama 3.2 3B Q4_0. One knob: `GGML_HEXAGON_NHVX`, unset (D) or N = 1, 3, 6.
- **Arms:** pass A in the order D, 1, 6, 3; pass B in the order 3, 6, 1, D. 8 arms. No arm starts after 2026-11-14 12:00.
- **Validity:** the master log's `hvx` value must equal N. For D the logged value is recorded.
- **Reading:** as M9-13.
  - **"Persists":** D < 0.95 in both passes. **"Fixed at the default":** D ≥ 0.99 in both passes. **"Partly":**
    anything else.
  - N = 1, 3, 6 are set beside pinned M9-8 (100 / 100 / 0.5% in pass A), not pooled.
- **Expected:** no prediction.

### M9-15: Qwen3-1.7B thread sweep on the SM8750 (pinned build)
- **Design:** M9-8's design with the model changed to Qwen3-1.7B Q4_0 (`4a4ebf10…`). N = 1…6. Pass A in the order 4, 1, 6,
  3, 5, 2; pass B in reverse. 12 arms. No arm starts after 2026-11-14 18:00.
- **Reading:** `analysis.py --nmax 6`, the M9-8 rules unchanged, on the primary measure. The secondary measure is
  reported beside it.
- **Expected (from the earlier SM8750 Qwen3 arms, M9-2):** 1 and 2 threads at 100%, 6 threads varying. No prediction
  for 3–5.

## Amendment M9-16: patch P1, a full memory sync at every HVX↔HMX hand-off (fixed 2026-11-14 about 09:10, BEFORE any build or run)
Human (2026-11-14, about 09:05): "run A" (patched builds for the cause search).

**Why this patch:**
- On v79 the variation needs the HMX matrix multiply (M9-1 `MM_SELECT=1`; M9-9 U4F apart from cold start).
- It is present in both the synchronous and the pipelined HMX loop (M9-9).
- The order of additions is fixed in the code (`NOVELTY_REVIEW.md` §6b).
- **So the hypothesis tested is memory visibility at the hand-offs:** HVX threads write tiles into VTCM, then the HMX unit
  reads them; the HMX unit writes results, then HVX threads read them. The code signals these hand-offs only with C11
  atomics (`work-queue.c`, `hmx-queue.[ch]`).

**Patch P1** (to the pinned 99b95488c, nothing else): `asm volatile("syncht" ::: "memory")` (the instruction the codebase
uses in `htp-fence.h`) inserted at:
1. **thread pool, worker:** after `task->func(...)`, before the barrier decrement (`work-queue.c`);
2. **thread pool, main thread:** after its own share `func(n, 0, data)`, before its barrier decrement;
3. **HMX queue thread:** after `d->func(d->data)`, before `done` is incremented (`hmx-queue.c`);
4. **HMX queue push:** before the descriptor is written and `idx_write` published (`hmx-queue.h`).

**Build:** a separate clone, with the patch committed so `--version` prints its own hash, never 99b95488c.
- Built with the same image and preset as the pinned v79 package (`bench/nd_build_m3.sh`, default image digest
  `c012b817…`).
- Pushed to `/data/local/tmp/llm/nd_m3/pin-syncht`, every file checked by sha256.

**Arms** (SM8750, Llama 3.2 3B Q4_0, NPU lane, 20 agent prompts × 5, cooling 36.0 °C and ≥ 10 min, default 6 HVX
threads), in this order:
- P1A: patched;
- B0: pinned 99b95488c, the control, in the same window;
- P1B: patched again.

**Validity:** the lane log shows `hvx 6` and the expected `--version` hash.

**Measures:**
- **Primary (fixed now, because of the cold-start effect, M9-9 and M9-12):** the bit-identical share with **the first two
  calls of each session set aside**.
- **Secondary:** the share over all calls.
- **Also reported:** reply pairs differing; median latency against B0; failed calls.

**Reading (primary measure):**
1. **"P1 removes it":** P1A and P1B ≥ 0.99, and B0 < 0.95.
2. **"P1 does not remove it":** P1A and P1B < 0.95.
3. **"Partial":** anything else. B0 ≥ 0.95 makes the run uninformative, and that is reported.

**Expected (a guess, recorded so it can be wrong):** P1 removes it.
- **If it does not,** missing ordering for ordinary C11-visible memory is ruled out as the cause, and the next candidates
  are the HMX unit's own store completion (`HMX_STORE_AFTER`) and VTCM bank or allocation behaviour.
- **If it does,** a follow-up isolates which of the four points is needed. That is a new amendment.

## Amendment M9-17: which multithreaded HVX stage of the HMX matrix multiply carries it (fixed 2026-11-14 about 12:05, BEFORE any build or run)
Human (2026-11-14 about 11:55): "yes" to the stage-by-stage test.
- **Seen before:** M9-16 (P1 does not remove it) and all earlier results.

**Why:**
- **Remaining code-level candidates** inside the HMX matrix-multiply path (M9-9, M9-16) are the three stages run by HVX
  worker threads around each HMX job (`htp/matmul-ops.c`, pinned 99b95488c):
  - activation staging into VTCM tiles (`transfer_activation_chunk_threaded`);
  - weight dequantisation into fp16 tiles (`dequantize_tiled_weight_chunk_to_fp16_tiles`);
  - the output copy out of VTCM (`transfer_output_chunk_threaded`).
- **If none carries it,** the variation is inside the HMX job itself or its hardware or firmware.

**Builds** (each: 99b95488c plus one line, committed in its own clone, so `--version` prints its own hash; the same image
and preset as the pinned v79 package):
- **S-act:** `n_threads = 1;` at the top of `transfer_activation_chunk_threaded` (it then takes its one-task path; its
  scratch share stays within the original bounds);
- **S-deq:** `n_threads = 1;` at the top of `dequantize_tiled_weight_chunk_to_fp16_tiles` (it has a one-thread path);
- **S-out:** `n_threads = 1;` at the top of `transfer_output_chunk_threaded` (it has a one-thread path).

Every other operation keeps all 6 HVX threads.

**Arms** (SM8750, Llama 3.2 3B Q4_0, NPU lane, default 6 HVX threads, 20 prompts × 5, cooling 36.0 °C and ≥ 10 min), in
this palindromic order: S-act, S-deq, S-out, **B0** (pinned, control), S-out, S-deq, S-act. 7 arms. No arm starts after
2026-11-14 22:00.
- **Validity:** each lane log shows `hvx 6`, and the build hash matches the arm.

**Measures:**
- **Primary:** the bit-identical share with the first two calls of each session set aside (as M9-16).
- **Secondary:** all calls.
- **Also reported:** reply pairs differing; median latency against B0.

**Reading (primary measure):**
1. **"Stage X carries it":** both arms of X ≥ 0.99, both arms of each other stage < 0.95, and B0 < 0.95.
2. **"Several stages":** two or more stages have both arms ≥ 0.99.
3. **"No single HVX stage":** every stage arm < 0.95. The variation is then inside the HMX job or below the code.
4. **"Partial":** anything else. B0 ≥ 0.95 makes the run uninformative.

**Expected (a guess, recorded so it can be wrong):** "no single HVX stage".

## Amendment M9-18: is the cold-start effect real on the SM8750? (fixed 2026-11-14 about 12:20, BEFORE these runs)
Human (12:16): "yea sure run that" (a short run in the gap before M9-17's builds).
- **Seen before:** in M9-9 U4F (`-ub 4 -fa off`, 6 threads, SM8750), the session's first two calls differed from their
  prompts' later calls, with changed replies, and every other call was identical. One session only. Also on the SM8650:
  M9-12 (Qwen3, 1 thread, the first call) and m9 B2.

**Design:**
- **Setting:** SM8750, Llama 3.2 3B Q4_0, pinned build, U4F's settings (`-ub 4 -fa off`, default 6 HVX threads), where
  everything except cold start was repeatable.
- **Sessions:** 5 fresh server sessions (S1…S5), each with the first 3 requests of `nd_m9_first20.json`
  (`reports/data/nd_m9_first3.json`) × 3 passes, i.e. 9 calls.
- **Cooling:** 36.0 °C and ≥ 10 min between sessions.
- **No session starts after 13:25,** so that M9-17 is not delayed. M9-17's driver waits for this one.

**Measure, per session:**
- **"First-call outlier":** call 1 (prompt 0, pass 0) has a log-probability sequence different from that prompt's passes
  1 and 2, which agree with each other.
- **The same check for call 2** (prompt 1, pass 0).
- **Also:** whether the outlier is identical across sessions (as on the SM8650).

**Reading:**
1. **"Cold start replicates":** a call-1 or call-2 outlier in ≥ 3 of 5 sessions.
2. **"Absent":** none in 5.
3. **"Occasional":** 1–2 of 5.

**Expected:** no prediction.

## Amendment M9-19: hash test, do HMX's inputs or its outputs change between repeat calls? (fixed 2026-11-14 about 13:02, BEFORE any patch, build or run)
Human (2026-11-14 about 13:00): "yes prepare for hash test".
- **Seen before:** M9-16 (P1 does not remove it), M9-18 sessions 1–4. M9-17 is not finished.

**Why:**
- M9-17 tests the HVX stages indirectly, by forcing one stage to a single thread.
- This test measures directly where, inside one repeat call, the first bit differs from another repeat call. It records a
  32-bit hash of the data at each step.

**The probe build** (99b95488c plus a patch to the NPU library only, committed in its own clone; the same image and preset
as the pinned v79 package). The host library and the server are unchanged.
- **Hash:** FNV-1a over 32-bit words. A job's hash is folded into its operation's running hash in job order (the HMX queue
  thread runs jobs one at a time, in push order).
- **Per HMX matrix-multiply operation, six hashes:**

  | kind | taken on | what |
  |---|---|---|
  | 0 `act` | HMX queue thread, before each job | the activation tiles the job reads (`n_row_tiles × n_dot_tiles` tiles of 2,048 bytes) |
  | 1 `wt` | the same | the weight tiles (`n_col_tiles × n_dot_tiles` tiles) |
  | 2 `sc` | the same | the 256-byte column-scale block |
  | 3 `out_hmx` | HMX queue thread, after each job (after a `syncht`) | the output tiles as HMX left them |
  | 4 `out_used` | main thread, at entry to `transfer_output_chunk_threaded` | the output tiles the HVX copy then reads |
  | 6 `njobs` | | the number of HMX jobs (a check, not a hash) |
- **Per operation of every type:** kind 5 `dst`, the hash of each output tensor after the operation. The range is cache
  flushed and invalidated first, so DMA writes are seen.
- **Transport:** each hash is a trace event (new id 50, `info` = kind × 4096 + operation index in the batch; the 32-bit field
  holds the hash), returned through the existing `GGML_HEXAGON_PROFILE=3` trace buffers. Every other trace event is
  dropped in this build. The unchanged host prints these as `trace-evt UNKNOWN … info … start <hash>` at `-lv 4`.
- **Not covered:** the mixture-of-experts output path (`transfer_output_chunk_scattered_threaded`; Llama does not use it),
  and the inside of fused attention (its `dst` is covered).
- **Checks on the build:** the patch's functions appear in the compiled library; `--version` prints the probe commit.

**Arms** (SM8750, Llama 3.2 3B Q4_0, NPU lane, pinned settings plus `GGML_HEXAGON_PROFILE=3` and
`GGML_HEXAGON_OPTRACE=16384`; cooling 36.0 °C and ≥ 10 min; after M9-17):
- **H6:** the default 6 HVX threads.
- **H1:** `GGML_HEXAGON_NHVX=1` (known 100% bit-identical: the control).
- **Order:** H6, H1. One server session each, with `reports/data/nd_m9_first3.json` × 5 passes (15 calls).
- **Set aside:** the session's first 2 calls (the M9-16 rule).

**Matching events to calls:** the lane log is split at each request's start line. Within a call, events are in
execution order (batch, operation, kind). Calls of the same prompt run the same graph, so their sequences line up
position by position until the first difference.

**Validity (all must hold, or the arm is not read):**
- **V1, the control:** H1 has no differing event between the kept calls of any prompt. If it does, the probe itself is
  unreliable: reported, not read.
- **V2, sensitivity:** H6's kept calls differ in their bit-identical share as before (`bench.nd_probs`, < 0.95), and at
  least one event differs. If no event differs although the probabilities do, the probe misses it: "probe blind". If the
  probabilities stop varying, the probe changed the timing enough to hide it: "probe perturbs".
- **V3:** no trace buffer overflowed (the per-thread counts the host logs are below 16,384 in every batch).

**Measure (H6):** for each prompt, the first position, in execution order, where any kept call's event differs from the
first kept call's. The earliest such position over the 3 prompts is the **first divergence**. Report its batch, its
operation (name and shape from the profile lines), and its kind. The same is reported per prompt.

**Reading (at the first divergence; the operations before it are, by definition, identical):**
1. **"HMX inputs vary: activation staging"**: kind 0 differs.
2. **"HMX inputs vary: weight dequantisation"**: kind 1 differs (the weights themselves are constant).
3. **"HMX inputs vary: scales"**: kind 2 differs.
4. **"HMX result varies for identical inputs"**: kinds 0–2 equal, kind 3 differs, and kind 4 differs too.
5. **"HMX store not complete when read"**: kinds 0–2 equal and exactly one of kinds 3 and 4 differs.
6. **"Output copy or conversion"**: kinds 0–4 equal and kind 5 differs, in an HMX matrix multiply.
7. **"Outside the HMX matrix multiply: <operation>"**: the first differing event is the kind 5 of an operation with no
   HMX job.
8. **"No event differs before the replies split"**: only when V2 says "probe blind".

**Expected (a guess, recorded so it can be wrong):** 4, "HMX result varies for identical inputs".

**What it costs:** the probe slows prompt processing (hashing on the scalar core), so this build's latencies are not
reported as speeds. Board space: lane logs of about 3 MB per call, pulled to the laptop; deleting them from the board waits for the human's OK.

## Amendment M9-20: is it the timing of HMX's output store, or the column split of the output copy? (fixed 2026-11-14 about 16:29, BEFORE any build or run)
Human (about 16:25): "do B and C then".
- **Seen before:** M9-17 (S-out 100% / 93.8%, the other stages and B0 < 0.95) and the failed M9-19 setup check (no hash data).

**Why:**
- **The code reading:** the copy itself is fixed arithmetic (`Q6_Wqf32_vmpy_VhfVhf` by 1.0, then an optional `src2` add), and
  its threads write disjoint column bands.
- **Two explanations remain for why one copy thread removes the variation:**
  1. **Store timing:** HMX's `HMX_STORE_AFTER` output may not be complete when the job is marked done. With 6 threads, some
     thread reads the last-written tiles at once; one thread reaches them much later.
  2. **The column split** (`transfer_output_chunk_col_chunk_worker_fn`, used when `n_blocks ≥ n_threads`) is wrong in some
     other way, by thread count.

**Builds** (each: 99b95488c plus one change, committed in its own clone; the same image and preset as the pinned v79
package):
- **W (wait):** at the entry of `transfer_output_chunk_threaded`, before any read of the output tiles, a busy-wait of
  100 µs (`HAP_perf_get_time_us`). The copy then runs as usual on 6 threads with the column split.
  - **Why 100 µs:** about 10⁵ cycles, far longer than a plausible drain of the store pipeline. It costs time on each copy
    call, so W's latency is reported but not read as the cost of a fix.
- **R (row split):** the column-split branch is disabled (`if (0 && …)`). The copy uses the existing row-split path with
  6 threads, which the code already uses when there are fewer column blocks than threads.
  - Under explanation 1, R should still vary: the thread holding the last rows reads late-written tiles at once.

**Arms** (SM8750, Llama 3.2 3B Q4_0, NPU lane, default 6 HVX threads, 20 prompts × 5, cooling 36.0 °C and ≥ 10 min), in
this palindromic order: W, R, **B0** (pinned, control), R, W. 5 arms. No arm starts after 2026-11-14 23:00.
- **Validity:** each lane log shows `hvx 6` and the arm's build hash.

**Measures:** as M9-17.
- **Primary:** bit-identical share, the first two calls of each session set aside.
- **Secondary:** all calls.
- **Also reported:** prompts with any variation; reply pairs differing; median latency.

**Reading (primary):**
1. **"Store timing":** both W ≥ 0.99, both R < 0.95, B0 < 0.95.
2. **"Column split":** both R ≥ 0.99, both W < 0.95, B0 < 0.95.
3. **"Both remove it":** both W and both R ≥ 0.99, B0 < 0.95.
4. **"Neither":** all four < 0.95.
5. **"Partial":** anything else. B0 ≥ 0.95 makes the run uninformative.

**Expected (a guess, recorded so it can be wrong):** 1, "store timing".

## Amendment M9-21: wait sweep on the SM8750, how long must the copy wait? (fixed 2026-11-14 about 19:09, BEFORE any of these builds is run)
Human (about 19:05): "right now we have 8750, 8650 and this mac plan accordingly"; OK to delete our own sweep builds from
the SM8750 as needed.
- **Seen before:** M9-20 (W = 100 µs: 100% / 100%; pinned 2.2%).

**Builds:** 99b95488c plus the M9-20 W change with the wait set to **1, 5, 10 and 30 µs** (commits 644e7cef3, b62c3ca97,
bde0fa447, a0ed4b466). 100 µs is f7a381369 (M9-20). **0 µs is the pinned build.**

**Arms** (SM8750, Llama 3.2 3B Q4_0, NPU lane, 6 HVX threads, 20 prompts × 5; cooling 36.0 °C and ≥ 10 min):
- **Order (palindromic):** W0, W1, W5, W10, W30, W100, W100, W30, W10, W5, W1, W0. 12 arms.
- **Board space:** each build is pushed just before its arm and deleted from the board after its last arm (human OK).
  Every push is checked by sha256 and `--version`. No arm starts after 2026-11-15 06:00.

**Measures:** as M9-17 (primary: the first two calls set aside). Also reported: "@" failed calls per arm, median latency.

**Reading (primary; pass A is the first six arms, pass B the last six):**
1. **"Threshold at w\*":** w\* is the smallest wait with both passes ≥ 0.99, and every smaller wait is < 0.95 in both passes.
   The store needs between the next-smaller value and w\*.
2. **"Graded":** no threshold, but Kendall tau-b (share against wait, over all 12 arms) ≥ +0.6, and the two passes'
   signs agree.
3. **"No dose-response":** anything else with W100 ≥ 0.99 in both passes.
4. **"Not reproduced":** W100 < 0.99 in either pass (M9-20 not reproduced).

**Secondary (descriptive):** "@" calls at waits ≥ w\* against W0.

**Expected (a guess):** a threshold at 5 or 10 µs.

## Amendment M9-22: the wait test on the SM8650 (v75), run by Shubham (fixed 2026-11-14 about 19:09, BEFORE any run)
Human (about 19:05): "make a handoff to give to shubham so he can run it there".

**Why:** on v75 the carrier was mostly HMX fused attention (m9: `-fa off` 94%, `FA_SELECT=1` 89.5%). The W change
covers only the matrix-multiply output copy.

**Build:** W, f7a381369 (100 µs), its `libggml-htp-v75.so`. The pinned build is the control.

**Arms** (SM8650 `ab8f6592`, Llama 3.2 3B Q4_0, NPU lane, default HVX threads, 20 prompts × 5; the SM8650 cooling rule
35.1 °C and ≥ 10 min):
- **Order:** W, Bf, B0, Wf, Wf, B0, Bf, W. 8 arms.
  - **W:** wait build, fused attention on (the default).
  - **Wf:** wait build, `-fa off`.
  - **B0:** pinned.
  - **Bf:** pinned, `-fa off`.
- **Validity:** each lane log shows the arm's build and the expected flags.

**Measures:** as M9-17. Also reported: failed or far-off calls.

**Reading (primary):**
1. **"Same race, matrix-multiply part":** both Wf ≥ 0.99 and both Bf < 0.99. Then v75's remaining variation is in fused
   attention, which W does not cover.
2. **"The wait fixes v75 entirely":** both W ≥ 0.99.
3. **"No effect on v75":** both Wf < 0.99 and both W < 0.95.
4. **"Partial":** anything else. B0 ≥ 0.95 makes it uninformative.

**Expected (a guess):** 1.

**Afterwards on the same board:** the 7 pending M9-13 arms (master on v75), as pre-registered under M9-13, with a new
deadline.

## Amendment M9-23: a cheap fix, read back HMX's output before the job is marked done (fixed 2026-11-14 about 19:18, BEFORE any run)
Human (about 19:15): "why are we not doing realfix right now".
- **Seen before:** M9-20 (a 100 µs wait gives 100% / 100%); P1 (`syncht` on the HMX thread does nothing). M9-21 is running.

**Idea:** a load from an address that a pending store is writing normally waits for that store. If HMX's output stores obey
that ordering, the HMX queue thread can make them complete before it marks the job done, at almost no cost.

**Build F1** (cf06b19cf: 99b95488c plus 9 lines in `hmx_matmul_worker_fn`): after `core_dot_chunk_fp16`, a volatile load
of the last 32-bit word of every output tile the job stored, before the function returns (and the job is marked done).
Nothing else changes: 6 threads, the column split, no wait.

**Arms** (SM8750, Llama 3.2 3B Q4_0, 6 HVX threads, 20 prompts × 5; cooling 36.0 °C and ≥ 10 min; after M9-21):
F1_a, B0_a, F1_b, B0_b. No arm starts after 2026-11-15 08:00.

**Measures:** as M9-17. Also reported: "@" failed calls, and median latency of F1 against B0 (laptop load noted).

**Reading (primary):**
1. **"Read-back fixes it":** both F1 ≥ 0.99 and both B0 < 0.95.
2. **"No effect":** both F1 < 0.95.
3. **"Partial":** anything else. B0 ≥ 0.95 in both arms makes it uninformative.

**Expected (a guess):** 2, "no effect". HMX's store path probably isn't ordered with scalar loads, as P1's `syncht`
suggests. That would point the fix at a sized wait (M9-21's threshold) instead.

## Amendment M9-S8: does Qualcomm's own runtime (Genie / QNN HTP) vary on the same prompts? Task #8, Shubham's side (PROPOSED 2026-11-14 about 20:15, BEFORE any Genie call on these prompts)
**Why:** every M9 result so far is on llama.cpp's Hexagon backend. A reviewer's first question is whether the vendor
runtime shows the same symptom on the same chip. `paper_nd/TASKS.md` #8.

**What exists, found on the SM8650 (`ab8f6592`), not built by this amendment:**
- `/data/local/tmp/genie_bundle`, a Qualcomm AI Hub export of **Llama 3.2 3B Instruct** (3 context binaries for v75,
  sha256 `d9755b90…`, `3c1df5d6…`, `de1330c6…`), with `genie-t2t-run` (`403b4777…`), `libGenie.so` (`d5bb43e3…`) and
  the QNN HTP v75 libraries.
- The bundle ran on this board in Sept 2026 (FieldMind profiles: model load 1.25 s, prompt 440 tok/s, generation
  29 tok/s).
- **Config:** the bundle's own `genie_config_fieldmind.json`, greedy (top-k 1, temp 0.05, seed 42), context 2,048,
  QnnHtp backend. Its sha256 is recorded in every row.

**Runner:** `bench/nd_genie.py`.
- One `genie-t2t-run` process per call.
- The prompt is wrapped as one Llama 3 user turn (the same turn `bench.nd_probs` sends to the chat endpoint) and
  pushed as a file, with sha256 checked after every push.
- The reply is read between `[BEGIN]:` and `[END]`.
- Tests: `tests/test_nd_genie.py`, 4 pass; mutations caught 5 of 5 (END marker, pair count, failed push counted ok,
  resume, template).

**Arms:** `reports/data/nd_m9_first20.json` (20 prompts), 5 calls each, rep-major as in M9.
- Sessions: **G1**, cooling, **G2**. The SM8650 cooling rule: ≤ 35.1 °C and ≥ 10 min.
- Before G1: a pilot of 2 prompts × 1 call, not read for the reading. It checks that the runner works and that the
  replies end.

**Measure (text only).** Genie gives no log-probabilities and no grammar, so:
- the primary is the **reply-identical share**: prompts whose 5 calls return the same text;
- also: differing reply pairs (of 200 per session) and failed calls.

**Reading (primary):**
1. **"Genie is repeatable here":** both sessions 1.0 (0 differing pairs).
2. **"Genie also varies":** at least one prompt varies in **both** sessions.
3. **"Mixed":** anything else.

  More than 5% failed calls in a session makes that session uninformative.

**Also reported, not deciding:** the same text-level share computed from the saved reply text of llama.cpp's pinned
arms on this board (M9-11 default threads, M9-22 B0), for comparison.

**Expected (a guess):** 1. Qualcomm compiles the whole graph ahead of time with its own scheduling, and llama.cpp's
race sits in its own HVX output-copy code.

**Limits, stated now:**
- **Not like for like with llama.cpp:**
  - different weights (AI Hub's quantization, not our pure Q4_0 GGUF);
  - no grammar, so replies are free text;
  - context 2,048;
  - a new process per call, so every call is a cold start.
- **Text-level only.** Identical text can hide different probabilities; only differing text proves variation.
- One chip (v75); the bundle has no v79 binaries.

**When:** after task #7's queue on the SM8650 has ended (no other NPU job may run at the same time): M9-22, then
the M9-13 resume. Driver: `results/nd/run_m9_s8.sh`.

**Fixed** by commit `a29fc54` (pushed `614ce88`) before any Genie call, as every M9 amendment is. Started 2026-11-14 20:16 on Shubham's instruction ("start" for #8); this amendment follows Gagan's convention (commit before run), with no separate "agreed" line.

**Runner fix before any counted call (2026-11-15 00:20):** the pilot's second call failed because `genie-t2t-run` will
not overwrite its `--profile` output file. The runner now writes one profile file per call (`_nd_genie_profile_<session>_<rep>_<id>.json`); a test fails if a name is reused. The pilot is rerun; its first rows are kept as `pilot_try1_profilebug.jsonl`. No G1/G2 call had been made. Nothing else changed.

**Second fix before any counted call (2026-11-15 06:05):**
- **The problem:** the rerun pilot's second call failed ("Failed to query" after 57 s). With no length cap, the reply ran
  past Genie's 2,048-token context.
- **The cap:** the runner now uses `genie_config_nd_cap60.json` (sha256 `351760d6…`), which is the bundle's
  `genie_config_fieldmind.json` plus `dialog.max-num-tokens: 60`. That is the requests' own `max_tokens` (60), the cap
  every llama.cpp arm used.
- **Profile file names** now also carry a timestamp, so no name repeats across reruns.
- **The pilot was rerun** outside the driver, with the same code: 2 of 2 ok (4.2 s and 4.7 s; 698 / 709 prompt tokens,
  60 generated). Earlier pilot rows are kept as `pilot_try2_nocap.jsonl` and `pilot_try3_profilename.jsonl`.
- **No G1/G2 call had been made. Nothing else changed.**

## Amendment M9-S6c: operation-level determinism map on the SM8650 (v75), task #6c, Shubham's side (fixed 2026-11-14 about 20:45, BEFORE any run)
**Why:** M9-17 and M9-20 located the SM8750's variation in the matrix multiply's output copy. On v75 most of it came from
fused attention (m9). An operation map from G's #6a harness shows which NPU operations vary, op by op, without the model
around them.

**Tool:**
- G's #6a build: `test-backend-ops repeat`, patch `55dac3750` on 99b95488c. It builds each case once, fills its inputs
  once, runs it N times on one backend (restoring inputs each time), and compares the output bit for bit.
- It covers the eval cases plus the model-sized perf cases.

**Arms** (SM8650 `ab8f6592`, NPU backend `HTP0`, `-r 10`):
- **Order:** D_a, T1_a, T1_b, D_b (palindromic). **D** = default HVX threads; **T1** = `GGML_HEXAGON_NHVX=1`.
- **Changed before any run (2026-11-14 ~22:10), on G's advice** (TASKS #6a status: a long Metal run crashed): each arm
  runs in **operation groups**, one invocation each, capped at 45 min:
  1. `MUL_MAT`;
  2. `FLASH_ATTN_EXT`;
  3. `MUL_MAT_ID`;
  4. `ADD,MUL,RMS_NORM,ROPE,SOFT_MAX,GET_ROWS,CPY,CONT,SCALE,SILU,SWIGLU,SET_ROWS`.

  A group that crashes or is cut is reported as partial for that group only.
- Cooling: the SM8650 rule, ≤ 35.1 °C and ≥ 10 min.
- Driver `results/nd/run_6c_sm8650.sh`. It runs after the SM8650 queue (M9-22, M9-13 resume, M9-S8), with sha256
  checks on push.
- **Parser:** `bench/nd_opaudit.py`; tests `tests/test_nd_opaudit.py` (3 pass; mutations caught 5 of 5).

**Measures:** per operation, the cases run, the cases with any differing run, and the worst case (differing runs, bytes
differing). "Not supported" and failed cases are counted separately and never as identical. Only cases present in
every arm are compared.

**Reading (primary):**
1. **"Operation map":** the operations with at least one nondeterministic case in **both** D arms.
2. **"Threads explain it":** every operation in (1) is identical in **both** T1 arms.
3. **"Not only threads":** some operation in (1) also varies in both T1 arms.
4. **"No variation at operation level":** (1) is empty. This would mean the model-level variation needs the whole
   graph, not a single op.

**Expected (a guess):**
- (1) holds, with the matrix multiply (`MUL_MAT`) on model-sized shapes and fused attention (`FLASH_ATTN_EXT`) in the
  map, and element-wise operations identical;
- then (2): 1 thread made every model call identical on v75 (M9-11).

**Limits:**
- The test's random inputs are not model activations.
- Shapes are those in test-backend-ops (eval + perf), not every shape the model uses.
- "Identical" over 10 runs does not prove "never varies".

## Amendment M9-24: a poll fix, the job is marked done only when HMX has written its output (fixed 2026-11-14 about 22:44, BEFORE any run)
Started under task-board rule 8 (no idle machine).
- **Seen before:** M9-21 (1–30 µs no effect, 100 µs 100% / 93.5%; the wait's cost is hidden up to 30 µs); M9-23 F1_a
  (read-back) 12.8%. The rest of M9-23 is running.
- **Code reading (pinned `hmx-queue.c`):** the queue thread sets `done` as soon as `hmx_matmul_worker_fn` returns,
  and that function only *issues* the HMX instructions. **If HMX executes them asynchronously, the copy is released
  while HMX is still computing.** That fits 30 µs not being enough, and a read-back not helping (the loads return stale
  values instead of stalling).

**Build F3** (1897ac77c: 99b95488c plus ~15 lines in `hmx_matmul_worker_fn`):
- **Before the job:** write a marker (0xFFFFFFFF, two fp16 NaNs) into the last 32-bit word of every 128-byte vector of
  every output tile, then `syncht`.
- **After issuing the job:** spin until every marker has been overwritten, then return, so the job is marked done.
- **Guard:** a 2 ms timeout per job, counted in `nd_poll_timeouts` (not read on the board; a timeout would show as
  variation).
- Nothing else changes: 6 threads, the column split, no wait.

**Arms** (SM8750, Llama 3.2 3B Q4_0, 6 HVX threads, 20 prompts × 5; cooling 36.0 °C and ≥ 10 min; after M9-23):
P_a, B0_a, P_b, B0_b. No arm starts after 2026-11-15 09:00.

**Measures:** as M9-17. Also reported: "@" failed calls; median latency against B0 (laptop load noted).

**Reading (primary):**
1. **"The poll fixes it":** both P ≥ 0.99 and both B0 < 0.95.
2. **"No effect":** both P < 0.95.
3. **"Partial":** anything else. B0 ≥ 0.95 in both arms makes it uninformative.

**Also, a cost reading:** if reading 1 holds, "near-free" means P's median call within 5% of B0's.

**Expected (a guess):** 1, with a cost under 5%.

## Amendment M9-25: garbage at scale, do the "@" bursts on long prompts go away with the wait? (fixed 2026-11-14 about 23:03, BEFORE any run)
Human (about 23:05): "i give ok for garbage or any other thing just start working". Task #5.
- **Seen before:** Shubham's F1 FaultExplainer run on the SM8750 (13 Nov): 104 of 108 replies were "@" to the length cap,
  after 4 good calls. The "@" counts in M9-17, M9-20 and M9-21 (none at 100 µs in 400 calls; 1.9% of calls at the
  default; S-out 4.5%).

**Design:**
- **Runner:** Shubham's `fieldmind-bc` `bench/ext_faultexplainer.py run` with its request set
  (`reports/data/ext_faultexplainer_requests.json`): 9 requests × 3 forms × 4 orderings = 108 calls per arm, prompts of
  2,470–2,641 tokens, `max_tokens` 1,400. His garbage rule (A2): a reply holding 20 or more "@" in a row.
- **Model and lane:** Llama 3.2 3B Q4_0, the standard NPU lane (`-c 4096 -np 1`), 6 HVX threads, SM8750.

**Arms**, in this order (cooling 36.0 °C and ≥ 10 min; a fresh server each):
- **B0:** pinned 99b95488c.
- **W:** the 100 µs wait, f7a381369.
- **P:** the poll fix, 1897ac77c, **only if M9-24 reads 1** ("the poll fixes it"); otherwise not run.

No arm starts after 2026-11-15 08:00.

**Measures per arm:** garbage replies (count, share), errors, the index of the first garbage reply, finish reasons.
Replies are not scored for content.

**Reading:**
1. **"The wait removes the garbage":** B0 garbage ≥ 5% (≥ 6 of 108), and W garbage = 0 of 108. The same for P, if run.
2. **"No effect":** W garbage ≥ 5%.
3. **"Partial":** W garbage 1–5 of 108.
4. **B0 garbage < 5%:** uninformative (the effect did not appear).

**Expected (a guess):** 1 for W. Low confidence: S-out removed the jitter but not the "@".

## Amendment M9-26: operation-level determinism map on the SM8750 (v79), task #6b (fixed 2026-11-14 about 23:03, BEFORE any run)
The same design as Shubham's M9-S6c (the SM8650), so the two maps compare.
- **Tool:** the #6a repeat mode (patch 55dac3750, package `pin-6a-55dac3750`; checksums in `results/nd/m9_opaudit/`).
- **Arms:** D_a, T1_a, T1_b, D_b. **D** = default 6 HVX threads; **T1** = `GGML_HEXAGON_NHVX=1`.
- **Groups:** each arm runs `test-backend-ops repeat -b HTP0 -r 10` per operation group (MUL_MAT; FLASH_ATTN_EXT;
  MUL_MAT_ID; the common element-wise/normalisation group), each capped at 30 min.
- **Cooling:** 36.0 °C and ≥ 10 min between arms. After M9-25.
- **Reading:** M9-S6c's readings, **unchanged and in its exact words** (see M9-S6c above), applied to the v79 arms. Parser
  `bench/nd_opaudit.py`. (Corrected at the time of writing, before any run: an earlier paraphrase here is replaced by
  the reference.)
- **Expected:** MUL_MAT varies at D and not at T1.

## Amendment M9-27: does the copy go wrong because it overlaps the *next* HMX job? (fixed 2026-11-15 about 00:05, BEFORE any run)
Human (about 23:55): "yeah do it" (Q and P20 run after M9-24, ahead of M9-25 and M9-26; time-boxed: if Q fails, the
mechanism is written up as open).
- **Seen before:** M9-24 P_a (the poll) 15.3% against B0_a 4.2%; its other arms are still running when this is fixed.
- **Code reading (pinned `matmul-ops.c`, both pipelined loops):** each iteration submits HMX job C_i, *then* pops
  C_{i−1} and runs the 6-thread HVX copy of C_{i−1}'s output, so **that copy always runs while HMX computes C_i.** The
  queue's done flag, the pop and the worker pool's barrier look correct. Every other HMX matmul site is push-then-pop.
  In existing pinned data (M9-24 B0_a, M9-23 B0_b) the first token's distribution, which comes from prefill (the
  pipelined path), varies on 20 / 20 prompts.
- **Hypotheses (interpretations, not readings):**
  - **H1:** C_{i−1} is marked done before HMX has finished it (the one M9-23 and M9-24 tested).
  - **H2a:** HMX holds C_{i−1}'s last store until its next instruction (C_i's) runs.
  - **H2b:** an HMX job writing VTCM while HVX threads read VTCM gives wrong reads (a concurrency hazard).

**Build Q** (2df84d18b: 99b95488c plus a reorder in both pipelined loops): pop C_{i−1} and copy D_{i−1} **before**
submitting C_i. Nothing else changes: 6 threads, the column split, no wait. The dequantisation of A_{i+1} still overlaps C_i.

**Build P20** (08c2af20b: F3 1897ac77c with the poll's per-job timeout raised from 2 ms to 20 ms). Nothing else changes.

Both are built incrementally in a copy of pin-spoll's source tree and build folder (same image digest, same preset);
`--version` and sha256 are checked on the board as always.

**Arms** (SM8750, Llama 3.2 3B Q4_0, 6 HVX threads, 20 prompts × 5; cooling 36.0 °C and ≥ 10 min; after M9-24, before
M9-25): Q_a, P20_a, B0_a, Q_b, P20_b. No arm starts after 2026-11-15 08:00.

**Measures:** as M9-17 (primary bit-identical share, first 2 calls set aside). Also: "@" failed calls; median call.

**Reading Q (primary):**
1. **"No overlap fixes it":** both Q ≥ 0.99 and B0_a < 0.95.
2. **"No effect":** both Q < 0.95.
3. **"Partial":** anything else. B0_a ≥ 0.95 makes it uninformative.

**Reading P20 (timeouts):** against the mean of M9-24's P_a and P_b medians, call it m_P.
1. **"Timeouts fire":** both P20 medians ≥ m_P + 0.5 s.
2. **"No timeouts":** both P20 medians within 5% of m_P.
3. **"Unclear":** anything else.

**What each hypothesis predicts** (interpretation only): H1 → Q no effect, no timeouts. H2a → Q no effect (or worse),
timeouts fire. H2b → Q fixes it, no timeouts. Q's cost (its median against B0_a) is reported, not read.

**Expected (a guess):** Q reading 1, P20 "no timeouts" (H2b). Low confidence.
- **Correction to M9-27, 2026-11-15 00:50, BEFORE any M9-27 call:** M9-25 and M9-26 were not moved (the human did not
  stop their drivers), so M9-27 runs **after M9-26**. The "no arm starts after" time is moved from 08:00 to
  **2026-11-15 14:00** so the run can happen at all. Nothing else changes (builds, arms, measures, readings).

## Amendments M9-27, M9-28, M9-29 (fixed 2026-11-15 about 02:02, BEFORE any run)
**WITHDRAWN 2026-11-15 about 02:15, BEFORE any run.** This block was written by a second, parallel Claude session that
had not seen the other session's M9-27 (no-overlap test Q and P20, `ffe74fd`, fixed about 00:05). The numbers collide,
and its board run would have collided with that queue. Its driver was stopped before any board action. **None of these
arms ran.** The builds F4 (5d0ba8451, pin-srelock) and master+W100 (8ddbfd97e, master-swait) exist on the laptop only,
as spare candidates. If they are used later, they get new amendment numbers.
Started under Gagan's standing OK (2026-11-14 23:05) and rule 8.
- **Seen before:** M9-20/21/22 (a 100 µs wait works on both chips); M9-23 (read-back) and M9-24 (poll): no effect;
  M9-25 B0 so far 48 of 61 garbage.
- **Common settings:** SM8750, 6 HVX threads, 20 prompts × 5 (`nd_m9_first20.json`); cooling 36.0 °C and ≥ 10 min.
- **Order:** after M9-25 and before M9-26 (whose driver is made to wait for these). No arm starts after 2026-11-15 14:00.
- **Measures:** as M9-17. Also reported: "@" failed calls; median latency against the arm's control.
- **Board space:** our finished builds pin-syncht (P1), pin-sreadback (F1) and pin-spoll (F3) are deleted before the pushes
  (standing OK). Every push is checked by sha256 and `--version`.

### M9-27: F4, release and re-take HMX after each job
- **Build F4** (5d0ba8451: 99b95488c plus 2 lines in `hmx-queue.c`): `hmx_unlock(q); hmx_lock(q);` right after each job's
  `d->func`, before `done` is set. If releasing HMX makes it finish its outstanding work, the copy is released only
  after HMX is done.
- **Arms:** R_a, B0_a, R_b, B0_b (Llama 3.2 3B Q4_0; B0 = pinned).
- **Reading:**
  1. **"Relock fixes it":** both R ≥ 0.99, both B0 < 0.95.
  2. **"No effect":** both R < 0.95.
  3. **"Partial":** otherwise. Both B0 ≥ 0.95: uninformative.
- **Also:** the cost (R's median against B0's).
- **Expected (a guess):** 1, at a cost under 10%.

### M9-28: the 100 µs wait on current llama.cpp master
- **Builds:** master + W100 (8ddbfd97e: adde94c11 plus the same wait at the entry of `transfer_output_chunk_threaded`);
  control = master adde94c11 (already on the board).
- **Arms:** MW_a, M0_a, MW_b, M0_b (Llama 3.2 3B Q4_0).
- **Reading:**
  1. **"The wait works on master":** both MW ≥ 0.99, both M0 < 0.95.
  2. **"No effect on master":** both MW < 0.95.
  3. **"Partial":** otherwise. Both M0 ≥ 0.95: uninformative.
- **Expected (a guess):** 1.

### M9-29: the 100 µs wait with Qwen3-1.7B (pinned + W)
- **Builds:** W (f7a381369) against pinned.
- **Arms:** QW_a, Q0_a, QW_b, Q0_b (`Qwen3-1.7B-Q4_0-pure-embq8.gguf`).
- **Reading:**
  1. **"The wait works for Qwen3":** both QW ≥ 0.99, both Q0 < 0.95.
  2. **"No effect":** both QW < 0.95.
  3. **"Partial":** otherwise. Both Q0 ≥ 0.95: uninformative.
- **Expected (a guess):** 1.
- **Second order change to M9-27, 2026-11-15 02:10, BEFORE any M9-27 call (human: "move Q up, ahead of the M9-26
  audit"):** M9-27 runs **after M9-25 and before M9-26**; the M9-26 driver now waits for `run_m9_27.sh` (both drivers
  restarted at 02:08; neither had made a call). The 14:00 limit stays. Nothing else changes.

### Result M9-S8 (scored 2026-11-15 ~06:40 by the M9-S8 rule; nothing rerun, dropped or re-thresholded)
SM8650 `ab8f6592`, the Llama 3.2 3B Genie bundle (QNN HTP v75), `genie_config_nd_cap60.json`, 20 prompts × 5 calls per
session.
- **Calls:** G1 99 of 100 ok (one segmentation fault, G1 prompt 11 rep 0; 1% < 5%); G2 100 of 100 ok.
- Median call 4.4 s; 45–60 tokens generated.

| session | reply-identical prompts | differing reply pairs |
|---|---|---|
| G1 | 20 / 20 (1.0) | 0 / 196 |
| G2 | 20 / 20 (1.0) | 0 / 200 |

- **Reading: 1, "Genie is repeatable here"** (both sessions 1.0, 0 differing pairs). The expected reading.
- **Independent check:** the replies of each prompt are also identical **across** the two sessions (20 of 20 prompts:
  one reply over all 10 calls).
- **Also reported:** the same text-level measure on llama.cpp's saved runs on this board, same 20 prompts × 5, default
  threads (M9-22):

  | run | reply-identical prompts | differing pairs |
  |---|---|---|
  | pinned B0_a | 14 / 20 | 36 / 200 |
  | pinned B0_b | 13 / 20 | 36 / 200 |
  | wait W_a | 20 / 20 | 0 / 200 |
  | wait W_b | 19 / 20 | 4 / 200 |

- **Meaning:** on the same chip, with the same prompts and the same model family, **Qualcomm's own runtime gave the same
  text every time**, while llama.cpp's pinned build varied on 6–7 of 20 prompts. That fits the cause found in M9-20:
  the variation sits in llama.cpp's own Hexagon output-copy code, not in the chip.
- **Limits:** as stated in M9-S8.
  - Different weights (AI Hub's quantization).
  - Text only.
  - A 60-token cap without grammar.
  - A new process per call.
  - One chip.

## Amendment M9-30: operation-level map on the SM8750 with the fixed #6a harness, perf (model-sized) cases included (fixed 2026-11-15 about 07:55, BEFORE any run)
(M9-28 and M9-29 are taken by the withdrawn block above.) Under task-board rule 8; the SM8750 is idle.
- **Seen before:** M9-26 (eval cases only, 4,814 per arm, 0 nondeterministic in any arm; every group crashed with rc 139).
  Shubham's #6c note (TASKS 06:46). G's laptop debug (07:40): `eval_repeat` built the graph in a local variable, but some
  tests' `build_graph()` (e.g. `test_moe_reduce`, at the end of the eval list) build into the member `gf`, which was
  null. **No perf case had ever run.**
- **Fix** (63ec5dac9, on top of 55dac3750): create the member `gf` before `build_graph()`, as upstream's `eval_support`
  and `eval_perf` do, and use it. **Checked on the Mac CPU backend:** MUL_MAT runs 1,907 cases (1,689 eval + 218 perf),
  rc 0, summary printed; before the fix, 1,689 then rc 139. The perf list holds Q4_0 `m=4096 n=512 k=14336` (a
  prefill-sized shape that uses the pipelined HMX loop).

**Design:** M9-26's, unchanged, with the package built from 63ec5dac9 (same image digest and preset; pushed with sha256
checked). Arms D_a, T1_a, T1_b, D_b; groups MUL_MAT; FLASH_ATTN_EXT; MUL_MAT_ID; the element-wise group; `-r 10`; each group
capped at 30 min; cooling 36.0 °C and ≥ 10 min between arms. No arm starts after 2026-11-15 16:00.

**Measures and reading:** M9-S6c's, **unchanged and in its exact words**, parser `bench/nd_opaudit.py`. Also reported
apart: the same reading on the perf cases only (the cases M9-26 lacked).

**Expected (a guess):** MUL_MAT's prefill-sized Q4_0 case varies at D and not at T1 (reading 1 then 2). Low confidence:
the test's random inputs are not model activations.

### Result M9-S6c (scored 2026-11-15 ~07:45 by the M9-S6c rule; nothing rerun, dropped or re-thresholded)
SM8650 `ab8f6592`, G's #6a package (checksum confirmed by G). Arms D_a, T1_a, T1_b, D_b (`-r 10`).
- **Coverage:** 4,814 cases ran in every arm, plus 5,857 "not supported", 0 failed.
- **Every one of the 16 group runs ended with a segmentation fault (rc 139)** at the first model-sized perf case. This
  is the crash G saw on Metal at the same case count (TASKS log 06:44). The model-sized cases are therefore missing.
- Summary: `results/nd/m9_opaudit_sm8650/summary.json`.

**Reading by the rule: 4, "no variation at operation level".** No case was nondeterministic in any arm, at default
threads or at 1 thread. Covered:
- FLASH_ATTN_EXT 2,595 cases;
- MUL_MAT 904;
- MUL_MAT_ID 405;
- ROPE 287;
- CPY 138;
- SOFT_MAX 84;
- the element-wise ops.

**What it does and does not show (read with the coverage above):**
- **The largest MUL_MAT that ran is m = k = 2,880 with n = 32: a single 32-column block.** M9-20 located the race in
  the output copy across many 32-column blocks per thread, so these test shapes are too small to trigger it.
- So the map shows that **the NPU's operations are bit-repeatable at test-suite shapes** on v75 (4,814 cases × 10 runs
  × 4 arms). It is a clean negative control.
- It **says nothing about model-sized shapes**, which crashed. "No variation at operation level" must not be read as
  "the model's variation needs the whole graph": the decisive shapes were not run.
- **Next:** after G fixes the repeat mode for perf cases (or adds a per-shape filter), rerun only the model-sized
  MUL_MAT and FLASH_ATTN_EXT cases on both chips.

## Amendment M9-S6c2: the SM8650 map rerun with the fixed #6a harness, perf (model-sized) cases included, task #6c (fixed 2026-11-15 09:54 by commit 9675a47, BEFORE any run)
Shubham's side; the SM8650 is idle (task-board rule 8). The SM8650 twin of G's M9-30, so the two chips can be compared.
- **Seen before:** the M9-S6c result above (4,814 eval cases × 10 runs × 4 arms, 0 nondeterministic; every group run
  ended with rc 139 at the first perf case, so no perf case ran). G's fix and its Mac check, as written in M9-30. Nothing
  from M9-30's board run.
- **Package:** G's `pin-6afix-63ec5dac9-pkg.tar.gz` (63ec5dac9 on 55dac3750, on 99b95488c), sha256
  `95ee5545c197aa88a5c0a4535d8aa39d48eabba4dacce60daf845daff4436153`, 48,847,007 bytes (TASKS 08:05). Before any push,
  every file is checked against `results/nd/m9_opaudit2/6afix_package_files.sha256`; after the push, board against laptop.
  Board folder `/data/local/tmp/llm/nd_m3/pin-6afix` (new; nothing on the board is deleted or overwritten).

**Design:** M9-S6c's, unchanged except for the package:
- arms D_a, T1_a, T1_b, D_b;
- groups `MUL_MAT`; `FLASH_ATTN_EXT`; `MUL_MAT_ID`; the element-wise group;
- `-r 10`; each group capped at 45 min;
- cooling ≤ 35.1 °C and ≥ 10 min.

Driver `results/nd/run_6c2_sm8650.sh` (a copy of `run_6c_sm8650.sh` with the new package, board folder and output folder
`results/nd/m9_opaudit2_sm8650/`).

**Measures and reading:** M9-S6c's, **unchanged and in its exact words**, parser `bench/nd_opaudit.py`, on every case
present in all four arms.

**Also reported apart, by the same reading:** the **new cases only**, defined as the (operation, variables) pairs present
in all four arms here and in **no** M9-S6c arm (`results/nd/m9_opaudit_sm8650/`). These are the perf cases that never
ran before, plus any eval case that crashed before. Defined by that set difference, not by reading the case names.

**Expected (a guess, the same as M9-30's):** MUL_MAT's prefill-sized Q4_0 case varies at D and not at T1 (reading 1,
then 2). Low confidence: the test's random inputs are not model activations, and the M9-S6c eval cases were all
identical.

**Limits:** M9-S6c's. One more: on v75 most of the model-level variation came from fused attention (m9), so a clean
MUL_MAT here would not contradict M9-20 on the SM8750.

**Time (estimate, not measured):** at most 16 group runs × 45 min plus cooling, so under 14 h; likely much less (the
M9-S6c groups crashed within minutes, and the perf list adds 218 MUL_MAT cases on the Mac).

## Amendment M9-31: do op fusion or op batching carry the variation? (fixed 2026-11-15 about 10:44, BEFORE any run)
Human (about 10:40): keep finding the cause. Under the standing OK; the SM8750 is free after M9-30.
- **Seen before:** M9-26 and M9-30 so far (3 of 4 arms): no single operation varies in 10 runs, including the
  model-sized Q4_0 multiply at 6 threads, while every model call at 6 threads varies. M9-27: Q and the poll "no effect".
- **Code reading (pinned `ggml-hexagon.cpp`):** inside the model, operations are **fused** before they run
  (`GGML_HEXAGON_OPFUSION`, default 1 = all: multiply+add, multi-weight multiply, RMS norm+multiply, …) and sent to the
  NPU in **batches** of up to 1,280 operations (`GGML_HEXAGON_OPBATCH`). The single-operation test runs neither a fused
  kernel nor two operations back to back. Neither switch has been used in any report.

**Arms** (SM8750, Llama 3.2 3B Q4_0, pinned 99b95488c, 6 HVX threads, 20 prompts × 5; cooling 36.0 °C and ≥ 10 min),
in this order: **FU0_a** (`GGML_HEXAGON_OPFUSION=0`), **OB1_a** (`GGML_HEXAGON_OPBATCH=1`), **B0_a**, **B0_b**, **OB1_b**,
**FU0_b**. No arm starts after 2026-11-15 20:00.

**Validity:** OB1 counts only if the lane log prints `n-ops 1`. FU0 has no log line for the setting; the arm's
`start.txt` records the environment, and the report says so. An arm whose server does not start, or with more than 20
failed calls, is reported as failed, not read.

**Measures:** as M9-17 (primary bit-identical share, first 2 calls set aside). Also: failed calls; median call.

**Reading, for each switch separately:**
1. **"It fixes it":** both of its arms ≥ 0.99 and both B0 < 0.95.
2. **"No effect":** both of its arms < 0.95.
3. **"Partial":** anything else. B0 ≥ 0.95 in both arms makes the run uninformative.

**If a switch reads 1,** the follow-up (which fusion kind; which batch size) is a new amendment.

**Expected (a guess):** both "no effect" or "partial". Low confidence; this is a search, not a prediction.

## Amendment M9-32: can the v73 phone's battery counter measure power? A validity probe (fixed 2026-11-15 about 10:55, BEFORE any run)
Human (about 10:50): "yea sure" (try the energy method on the phone; it may run unplugged for a few hours).
- **Device:** vivo/iQOO I2405, SM8735 (v73), Android 16, not rooted, serial `10BF5N0RZK000ZA`.
- **Seen before:** no power-telemetry zones (`/sys/class/powercap` empty), no PowerStats HAL, battery sysfs blocked.
  `cmd battery get counter` (µAh) and `cmd battery get current_now` are readable. A 6 s all-core load while charging over
  USB did not move `current_now` (690 throughout): not a valid test (charging; value looks cached).
- **Probe** (`/data/local/tmp/nd_a4/power_probe.sh`, started over USB, runs by itself): wait for the USB cable to be
  pulled; 60 s settle; **idle 300 s; 8 busy loops 300 s; idle 300 s**; screen kept on (its timeout is set to 30 min and
  restored at the end); one row every 10 s (charge counter, `current_now`, voltage, temperature).
- **Power per window** = (charge counter at the window's start − at its end) × mean voltage ÷ 300 s.
- **PASS** (Shubham's rule, `bench/power_probe.py`): load − mean(idle) ≥ 0.5 W **and** ≥ 5 × |idle1 − idle2|. Also
  reported: the counter's step size, and whether `current_now` follows the load.
- **If it fails,** no energy number is taken from this phone. If it passes, the energy runs are a new amendment.

## Amendment M9-S31: the SM8650 twin of M9-31, op fusion and op batching on v75 (fixed 2026-11-15 by commit, BEFORE any run)
Shubham's side, claimed from TASKS 10:45 ("S: the SM8650 twin of M9-31 is free to claim (same arms, env only)"); the
SM8650 is idle while M9-S6c2 waits for its package (task-board rule 8).
- **Seen before:** M9-31's text; M9-30's report (no single operation varies on the SM8750); on the SM8650, M9-22's pinned
  control at default threads (B0 bit-identical share 0.0018 and 0.0, `hwinfo: threads 4, hvx 4, hmx 1`) and m9's
  finding that on v75 the variation is carried mostly by fused attention (`-fa off` 94%). **No M9-31 result** (none was
  pushed when this was written).
- **Note:** M9-31's op fusion (`GGML_HEXAGON_OPFUSION`) is the backend's fusing of operations before they run, which is
  not the same switch as fused attention (`-fa`). This twin tests M9-31's two switches only.

**Design: M9-31's, unchanged except for the board.**
- **Board:** SM8650 `ab8f6592` (v75), pinned 99b95488c, Llama 3.2 3B Q4_0 (`Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`),
  NPU lane at the default HVX threads (4 on this chip), 20 prompts × 5 (`reports/data/nd_m9_first20.json`).
- **Cooling:** the SM8650 rule, ≤ 35.1 °C and ≥ 10 min.
- **Arms, in this order:**
  - FU0_a (`GGML_HEXAGON_OPFUSION=0`);
  - OB1_a (`GGML_HEXAGON_OPBATCH=1`);
  - B0_a, B0_b;
  - OB1_b, FU0_b.
- **Deadline:** no arm starts after 2026-11-15 23:00.
- **Driver:** `results/nd/run_m9_s31.sh` (M9-31's driver with the SM8650 serial and cooling); output
  `results/nd/m9_fusion_sm8650/`.

**Validity, measures and reading: M9-31's, in its exact words:**
- **Validity:** OB1 counts only if the lane log prints `n-ops 1`. FU0 has no log line for the setting; the arm's
  `start.txt` records the environment, and the report says so. An arm whose server does not start, or with more than 20
  failed calls, is reported as failed, not read.
- **Measures:** as M9-17 (primary bit-identical share, first 2 calls set aside). Also: failed calls; median call.
- **Reading, for each switch separately:**
  1. **"It fixes it":** both of its arms ≥ 0.99 and both B0 < 0.95.
  2. **"No effect":** both of its arms < 0.95.
  3. **"Partial":** anything else. B0 ≥ 0.95 in both arms makes the run uninformative.

**Expected (a guess):** "no effect" for both. On v75 the carrier is fused attention, which neither switch turns off.
Low confidence.

**Afterwards on the same board:** M9-S6c2, unchanged (its driver waits for this one).

## Amendment M9-33: does the variation need many rows at once? The micro-batch size (fixed 2026-11-15 about 14:45, BEFORE any run)
Under the standing OK; the SM8750 has been idle since 13:01 (rule 8). (M9-32 is the phone's power probe.)
- **Seen before:** M9-30 (no single operation varies, including a 512-row multiply) and M9-31 (fusion off and batch 1:
  no effect). M9-9: `-ub 32` still varies (8.3%, with fused attention off). `-ub 1` has never been run on the SM8750.
  The v73 phone only gives correct answers with `-ub 1 -fa off`. A fork (cera, PR 540) calls the HMX path "racy below
  8" rows on v79.
- **Question:** with the prompt read 1 row at a time, every operation of a call is single-row (as in decoding). If that
  is repeatable, the fault needs the multi-row path; if not, it is also in the single-row path that every decode uses.

**Arms** (SM8750, Llama 3.2 3B Q4_0, pinned 99b95488c, 6 HVX threads, 20 prompts × 5; cooling 36.0 °C and ≥ 10 min),
in this order: **UB1_a** (`-ub 1`), **UB8_a** (`-ub 8`), **B0_a** (default, `-ub 512`), **UB8_b**, **UB1_b**.
Nothing else changes (fused attention stays on). No arm starts after 2026-11-16 02:00.

**Validity:** the lane log's `n_ubatch` equals the setting. An arm with more than 20 failed calls is reported, not read.

**Measures:** as M9-17 (primary bit-identical share, first 2 calls set aside); failed calls; median call.

**Reading, for each setting separately:**
1. **"Repeatable":** both of its arms ≥ 0.99 and B0_a < 0.95.
2. **"Varies":** both of its arms < 0.95.
3. **"Partial":** anything else. B0_a ≥ 0.95 makes the run uninformative.

**Expected (a guess):** UB1 "repeatable" (decoding alone has looked stable: one-token arithmetic), UB8 "varies". Low
confidence. UB1 is slow: about 35 s of prompt reading per call (722 tokens at about 21 per second), about 1 h per arm.
- **M9-33 paused, 2026-11-15 15:06 (human, 15:05: the SM8750 is being disconnected for a while):** the first arm, UB1_a,
  was stopped after 21 of its 100 calls; its files are kept unread in `results/nd/m9_ubatch_sm8750/aborted_UB1_a_1506/`.
  When the board is back, M9-33 restarts from UB1_a with nothing else changed; the aborted calls are not used. The
  "no arm starts after" time (2026-11-16 02:00) stays.

## Amendments M9-34, M9-35, M9-36: energy of the fix, the tuner on the board, energy along the thread curve (fixed 2026-11-15 about 17:41, BEFORE any run)
Human (about 17:45): "resume running stuff". M9-34 and M9-36 follow Shubham's handoff `paper_nd/HANDOFF_ENERGY_NEXT.md`
(E1, E2). M9-35 is the tuner of plan 8.1. All three run on the SM8750 after M9-33 and after Shubham's shape test
(`reports/nd/shape3_prereg.md`), in the order M9-34, M9-35, M9-36. No arm starts after 2026-11-16 10:00.

**Energy method (M9-34, M9-36): `reports/nd/energy_fuelgauge_prereg.md`, unchanged** (logger `fg_log.sh` through
`su 0`, 2 warm-up calls kept apart, 30 s idle, the calls, 30 s idle, clock sync at both ends; analysis
`results/nd/energy_fuelgauge_sm8750/analysis.py`, now taking the arm list as an argument, checked to reproduce the
committed `result.json` exactly). **Human decision (15 Nov, relayed by Shubham from the TA):** energy is reported from the
fuel-gauge readings as read. **Label kept from the 14 Nov pre-registration:** every number is a "fuel-gauge reading
(failed validity probe)" on a dev board whose battery is emulated; it is never called the board's energy without that label.
Calls per arm: `reports/data/nd_m9_first20.json` × 3 = 60. Cooling 36.0 °C and ≥ 10 min before each arm.

### M9-34 (E1): the energy cost of the fix
Llama 3.2 3B Q4_0. Arms, in this order: **N6_a** (pinned 99b95488c, default 6 HVX threads), **W6_a** (the 100 µs wait,
f7a381369, package `pin-swait`, 6 threads), **N3_a** (pinned, `GGML_HEXAGON_NHVX=3`), **N3_b**, **W6_b**, **N6_b**.
**Reported:** gross and above-idle J per call per arm, and the ratios W6/N6, N3/N6, W6/N3 in each pass. A ratio "agrees"
if both passes fall on the same side of 1. No pass/fail reading (as-read decision).

### M9-36 (E2): energy along the thread curve
Llama 3.2 3B Q4_0, pinned. Arms, one pass, in this order: **N4, N1, N6, C** (the CPU lane), **N3, N5, N2** (`Nk` =
`GGML_HEXAGON_NHVX=k`). **Reported:** J per call against k, beside the bit-identical share at the same k (M9-8), and each
Nk/N6 and Nk/C. No pass/fail reading.

### M9-35: the tuner on the board (`bench/nd_tune.py`, 7d9559d)
For **Llama 3.2 3B Q4_0**, then **Qwen3 1.7B Q4_0**, pinned build:
1. **Tune:** candidates 6, 5, 4, 3, 2, 1; 2 warm-up calls per start; 100 identical calls to accept; prompts
   `nd_m9_first20.json` in rotation. Record the chosen count and the wall time.
2. **Validate:** a fresh server at the chosen count, `nd_m9_first20.json` × 25 = 500 calls.
3. **Reference:** a fresh server at the default, `nd_m9_first20.json` × 5 = 100 calls (cost reference, same session).
Cooling 36.0 °C and ≥ 10 min before each of the three steps.

**Measures:** the validation's bit-identical share (M9-17 primary, first 2 calls set aside), failed ("@") calls, median
call against the reference's median.

**Reading, per model:**
1. **"The tuner works":** chosen count ≥ 2, validation share ≥ 0.99, and 0 failed calls in the validation.
2. **"The tuner's choice is unsafe":** validation share < 0.95.
3. **"Partial":** anything else (including a choice of 1, or none).

**Expected (from the offline replay, `7d9559d`):** Llama chosen 3 or 4, Qwen3 chosen 4; both reading 1; cost within
1.1× of the default.

## Amendments M9-S34, M9-S36: the SM8650 twins of M9-34 and M9-36 (energy of the fix; energy along the thread curve) (fixed 2026-11-15 by commit, BEFORE any run)
Shubham's side (handoff `paper_nd/HANDOFF_ENERGY_NEXT.md`, S-E1 and S-E2; Shubham ~18:00: "more energy details we get
the better"). They run on the SM8650 `ab8f6592` right after M9-S6c2, by `results/nd/queue_energy_sm8650.sh`. No arm
starts after 2026-11-16 10:00.
- **Seen before:** the SM8650 fuel-gauge run of 14 Nov (`fe-baseline` 71293e3); M9-34 and M9-36's text. No M9-34 or
  M9-36 result exists yet.
- **S-E3 (Genie) is not registered.** Our Genie runner starts a new process for every call, so a call's energy would
  include the model load. It is not comparable with a llama-server call.

**Energy method: M9-34's, unchanged.**
- `reports/nd/energy_fuelgauge_prereg.md`, Gagan's logger `fg_log.sh` through `su 0`.
- 2 warm-up calls kept apart; 30 s idle; the calls; 30 s idle; clock sync at both ends.
- Analysis `results/nd/energy_fuelgauge_sm8750/analysis.py` with `--arms`/`--pairs`.
- Driver `results/nd/run_energy2_sm8650.sh`: M9-34's driver with the SM8650 serial and the SM8650 cooling rule
  (35.1 °C and ≥ 10 min).
- Calls per arm: `reports/data/nd_m9_first20.json` × 3 = 60.
- **Human decision (15 Nov):** readings as read. **Label kept:** every number is a "fuel-gauge reading (failed
  validity probe)" from a dev board; never called the board's energy without that label.

### M9-S34 (S-E1): the energy cost of the fix on v75
Llama 3.2 3B Q4_0. Arms, in this order:
- **N4_a:** pinned 99b95488c, default 4 HVX threads.
- **W4_a:** the 100 µs wait, f7a381369, board package `/data/local/tmp/llm/nd_m3/pin-swait` pushed and checked in
  M9-22. Its `libggml-htp-v75.so` is checked by sha256 against the laptop package before the first arm.
- **N1_a:** pinned, `GGML_HEXAGON_NHVX=1`, the safe count for Llama on v75.
- **N1_b, W4_b, N4_b.**

**Reported:** gross and above-idle J per call per arm; the ratios W4/N4, N1/N4 and W4/N1 in each pass. A ratio "agrees"
if both passes fall on the same side of 1. No pass/fail reading (as-read decision).

### M9-S36 (S-E2): energy along the v75 thread curve
Llama 3.2 3B Q4_0, pinned. Arms, one pass, in this order: **N3, N1, N4, C** (the CPU lane), **N2** (`Nk` =
`GGML_HEXAGON_NHVX=k`; 4 is this chip's maximum).

**Reported:** J per call against k, beside the bit-identical share at the same k (`reports/nd/m9_threads_sm8650.md`:
100 / 100, 85.8 / 83.8, 45.7 / 32.9, 0 / 0%), and each Nk/N4 and Nk/C. No pass/fail reading.

**Time (estimate):** 11 arms × (start, 2 warm-up calls, 60 calls of 3–6 s, 1 min idle) + cooling ≈ **3–3.5 h**.

## Amendment M9-37: is it the HMX switch? Micro-batch 4 against 5 (fixed 2026-11-15 about 18:59, BEFORE any run)
Under the standing OK. Queued after tonight's chain (`results/nd/run_chain_1115.sh`).
- **Seen before:** M9-33 UB1_a 100% (0 of 20 prompts varying) and UB8_a 0.0% with 16 "@" failed calls; the rest of
  M9-33 is running. **Code reading (pinned `ggml-hexagon.cpp`):** a multiply goes to HMX only when it has more than
  `HTP_MM_HMX_MIN_NROWS` = 4 rows; at 4 rows or fewer it runs on HVX alone. So UB1 never used HMX.
- **Question:** with nothing else changed, does the variation appear exactly where HMX switches on?

**Arms** (SM8750, Llama 3.2 3B Q4_0, pinned 99b95488c, 6 HVX threads, 20 prompts × 5; cooling 36.0 °C and ≥ 10 min),
in this order: **UB4_a** (`-ub 4`), **UB5_a** (`-ub 5`), **UB5_b**, **UB4_b**. No arm starts after 2026-11-16 12:00.

**Validity:** the lane log's `n_ubatch` equals the setting.

**Measures:** as M9-17 (primary bit-identical share, first 2 calls set aside); failed ("@") calls; median call.

**Reading:**
1. **"The HMX switch":** both UB4 ≥ 0.99 and both UB5 < 0.95.
2. **"Not the switch":** both UB4 < 0.95, or both UB5 ≥ 0.99.
3. **"Partial":** anything else.

**Expected (a guess):** 1.
- **Addition to M9-37, 2026-11-15 about 20:45, BEFORE any M9-37 call:** M9-33 found a one-time shift late in a hot
  session (UB1_b, from call 82; as M9-22's Wf_a). The registered reading is unchanged. **Also reported for every M9-37
  arm, as a secondary measure fixed now:** the per-call listing of differences and the share over passes 1–4 alone, so a
  late shift is shown apart from per-call variation.

## Amendment M9-S6c3: do the SM8650's single-multiply differences repeat? 500 runs per case (fixed 2026-11-15 by commit, BEFORE any run)
Shubham's side, after M9-S6c2 (`reports/nd/m9_opaudit2_sm8650.md`).
- **Seen before:** M9-S6c2's three nondeterministic cases, each 1 of 10 runs in one D arm only:
  - q4_K and q5_K, n = 8, in D_a;
  - q2_K, n = 5, in D_b.

  Every other case at these shapes was identical in all four arms, Q4_0 included.

**Cases:** MUL_MAT, m = 4096, k = 14336, the 8 cases {Q4_0, q2_K, q4_K, q5_K} × {n = 5, n = 8}. They are the three that
varied, plus the format our models use (Q4_0) and the remaining grid at the same shapes.
- **Selected with `-p 'type_a=(q4_0|q2_K|q4_K|q5_K),type_b=f32,m=4096,n=(5|8),k=14336,'`.**
- **Validity probe before the arms:** one `-r 2` call at default threads. It must return exactly these 8 REPEAT lines.
  Otherwise the run stops and nothing is read (a new amendment would be needed).

**Arms:** D_a, T1_a, T1_b, D_b (D = default 4 HVX threads, T1 = `GGML_HEXAGON_NHVX=1`), `test-backend-ops repeat
-b HTP0 -r 250` each, so 500 runs per case per thread setting.
- Package `/data/local/tmp/llm/nd_m3/pin-6afix`, checked by sha256 (binary and `libggml-htp-v75.so`) against the laptop
  copy.
- Cooling ≤ 35.1 °C and ≥ 10 min between arms.
- Runs right after the SM8650 energy queue, **before** the gate stage 1 (Shubham ~21:30: "queue this new thing to top"; changed before any run). Driver `results/nd/run_6c3_sm8650.sh`. No arm starts after 2026-11-17 12:00.

**Measure, per case:**
- **odd runs** = min(k, runs − k), where k is the harness's `differing_runs`. The harness counts runs differing from run
  1, so if run 1 is the odd one every other run is counted.
- Summed over the two D arms and over the two T1 arms.
- One-sided Fisher exact p for "more odd runs at D than at T1".

**Reading, per case (`bench.nd_opaudit rates`; tests 7 pass; mutations caught 4 of 4):**

| reading | rule |
|---|---|
| **varies at 1 thread too** | T1 odd runs ≥ 3 |
| **reproducible at default threads** | T1 odd runs = 0 and p < 0.01 (at 500 runs a side, 7 or more odd runs at D) |
| **very rare** | D odd runs ≤ 2 |
| **undetermined** | anything else |

**Primary:** whether any case reads "reproducible at default threads". If one does, it is a single-operation test of the
race that others can run.

**Expected (a guess):** the three K-quant cases near 1 in 20 at D (about 25 of 500, "reproducible"); Q4_0 "very rare".
Low confidence.

**Limits:**
- The harness pauses between runs. A fault that needs back-to-back work may show less here.
- K-quants are not what our models use; Q4_0 is the control.

## Amendment M9-S38: does the bit-identical share change with prompt length (50 to 2,500 tokens)? (fixed 2026-11-16 by commit, BEFORE any run)
Shubham's side ("yes", 2026-11-16 ~00:50).
- **Why:** in #3 part 2 (SM8750, 75–215 tokens), prompt length tracked the bit-identical share (τ +0.36 / +0.45) better
  than the shape predictor did. That was seen after the fact, in a test not designed for it.
- **Seen before:** that observation; M9-25 (long FaultExplainer prompts give "@" garbage on the SM8750 at the pinned
  build); the four thread curves. **No call at these lengths and this setting.**

**Design:**
- **Board:** SM8650 `ab8f6592`, pinned 99b95488c, Llama 3.2 3B Q4_0.
  - NPU lane at `GGML_HEXAGON_NHVX=3`, where agent prompts are partly repeatable (45.7 / 32.9%, `m9_threads_sm8650`).
  - Validity: the lane log reads `hwinfo: threads 3`.
- **Prompts:**
  - The first 6 FaultExplainer TEP prompts (`eval_noleak`, about 2,600 tokens; `reports/data/nd_length_sources.json`),
    each wrapped by the server's chat template and tokenized by the server.
  - `prepare` refuses a source shorter than 2,500 tokens.
  - Each source is cut to its first T tokens.
- **Lengths T:** 50, 75, 110, 160, 230, 330, 480, 700, 1000, 1400, 1900, 2500.
  - Pass LA order: 700, 50, 1400, 160, 2500, 330, 75, 1000, 230, 1900, 110, 480. Pass LB: the reverse.
  - Each pass has its own server start.
- **Calls:** `/completion` with the token ids; temperature 0, no prompt cache, 16 answer tokens, top-20
  log-probabilities. 6 sources × 5 reps per length per pass = 360 calls per pass.
- **Cooling:** ≤ 35.1 °C and ≥ 10 min before each pass.
- **Order:** runs after the gate stage 1 drivers. No pass starts after 2026-11-17 12:00.
- **Tools:** `bench/nd_length_sweep.py` (tests `tests/test_nd_length_sweep.py`: 6 pass; mutations caught 6 of 6).
  Driver `results/nd/run_length_sm8650.sh`.

**Measure:** per pass and length, `bench.nd_probs`'s bit-identical share, pooled over the 6 sources. The session's
first 2 calls are set aside.

**Reading:** Kendall τ-b between length and share over the 12 lengths, per pass.

| reading | rule |
|---|---|
| **longer prompts are more repeatable** | τ ≥ +0.40 in both passes |
| **longer prompts are less repeatable** | τ ≤ −0.40 in both passes |
| **no length trend** | \|τ\| < 0.20 in both passes |
| **undetermined** | anything else |

Also reported:
- the share by length (a non-monotone shape is described, not tested);
- answers that are "@" garbage;
- failed calls.

**Expected (a guess):** "undetermined" or "longer prompts are more repeatable" up to a few hundred tokens. Low confidence.

**Limits:** one chip, one model, one thread count. Prompts cut mid-text. The FaultExplainer prompt family only.

## Amendments M9-S39 and M9-39: the tuner with a longer check, 300 identical calls to accept (fixed 2026-11-16 by commit, BEFORE any run)
Shubham (2026-11-16 ~02:50): "yeah do it", on registering a longer tuner check after M9-35's Qwen3 "partial".
- **Seen before:** M9-35's result (`reports/nd/m9_tuner_sm8750.md`): Llama chose 3, 500 / 500 identical ("works");
  Qwen3 chose 4, one odd call of 500 (call 438), share 0.978 ("partial"). The four thread curves (M9-8, M9-11, M9-12,
  M9-15). **No call with `--need 300`.**
- **Why:** with 100 calls, zero differences only bounds the per-call difference rate below about 3% (rule of three).
  300 calls bound it below about 1%. A 0.2% rate (one call in 500) is still caught only about 45% of the time
  (1 − 0.998^300); this amendment does not claim to catch it.
- **What changes from M9-35:** only `--need 300` (tuner code `bench/nd_tune.py` unchanged; `need` was already a
  parameter). **The reading rule is unchanged** (no rule that tolerates an odd call is added, because it would be fixed
  after seeing M9-35's odd call). M9-35's result is not re-read.

**Design (both boards):**
1. **Tune:** `bench.nd_tune run --need 300`, 2 warm-up calls per start, prompts `reports/data/nd_m9_first20.json` in
   rotation; candidates from the board's default thread count down to 1. Record the chosen count and the wall time.
2. **Validate:** a fresh server at the chosen count, `nd_m9_first20.json` × 25 = 500 calls.
3. **Reference:** a fresh server at the default, `nd_m9_first20.json` × 5 = 100 calls.
Cooling before each step (the board's rule, ≥ 10 min). Pinned build 99b95488c. Driver `results/nd/run_tune300.sh BOARD`.

| | M9-S39 (Shubham's side) | M9-39 (Gagan's side, request) |
|---|---|---|
| board | SM8650 `ab8f6592` (v75) | SM8750 `1d9c8f40` (v79) |
| candidates | 4, 3, 2, 1 | 6, 5, 4, 3, 2, 1 |
| model order | Qwen3 1.7B, then Llama 3.2 3B (both Q4_0) | Qwen3 1.7B, then Llama 3.2 3B |
| cooling | ≤ 35.1 °C | ≤ 36.0 °C |
| when | after M9-S38 on the SM8650; no step starts after 2026-11-17 12:00 | after M9-37, when Gagan chooses; no step starts after 2026-11-18 12:00 |

**Measures (as M9-35):** the validation's bit-identical share (M9-17 primary, first 2 calls set aside), failed ("@")
calls, median call against the reference's median. **Also reported, not gating (fixed now):** odd calls in the
validation, i.e. calls whose full token record differs from the most common record of the same prompt.

**Reading, per model (M9-35's, unchanged):**
1. **"The tuner works":** chosen count ≥ 2, validation share ≥ 0.99, and 0 failed calls in the validation.
2. **"The tuner's choice is unsafe":** validation share < 0.95.
3. **"Partial":** anything else (including a choice of 1, or none).

**Expected (guesses, from the thread curves):**
- SM8650: **Qwen3 chooses 3** (M9-12: 3 threads 100% / 100%, 4 threads 89 / 77%), reading 1. **Llama chooses 1**
  (M9-11: 2 threads 85.8 / 83.8%), so reading 3 "partial" by rule (a choice of 1), with a validation share near 1.
- SM8750: Qwen3 chooses 4 or 3; Llama 3. Whether Qwen3's validation has an odd call again: no guess.

**Limits:** one session per model per board; arm order fixed (no counterbalancing); 300 calls still cannot rule out a
rate near 0.2%.
- **Addition, 2026-11-16 ~03:05, before any M9-S39 or M9-39 call:** Shubham chose to run the 300-call tuner **on the
  SM8750 only** (M9-39, Gagan's board). **M9-S39 (SM8650) is withdrawn**; its driver was stopped while waiting, before
  any call. M9-39 is unchanged. **M9-S38** now starts from `fe-baseline`'s `results/gate/run_after_tep_sm8650.sh` (gate
  stage 1 amendment 5): after the gate's A/C arms, before A2 and B/D. Its design and cutoff (2026-11-17 12:00) are
  unchanged.

## Amendment M9-S38b: the prompt-length sweep on the SM8750, at 5 HVX threads (fixed 2026-11-16 by commit, BEFORE any run)
Shubham's side, run on Gagan's board in its idle time after M9-37 (Shubham ~03:45: "yes do it"; the SM8650 is booked
with the gate until about 18:00).
- **Why the SM8750:** #3 part 2 saw the length trend there (τ(length, share) +0.36 / +0.45, 75–215 tokens, 5 threads);
  this tests it over 50–2,500 tokens on the same chip and setting, beside M9-S38 on the SM8650.
- **Why 5 threads:** on v79 the share is partial only at 5 threads (M9-8: 57–67%; M9-36 N5: 0.917); 1–4 threads are
  repeatable and 6 threads gives "@" garbage on long prompts (M9-25). #3 part 2 ran at 5 threads with 0 failed calls.
- **Seen before:** #3 part 2's per-length shares (75–215 tokens, SM8750, 5 threads); M9-8, M9-25, M9-36. **No call at
  50 or above 215 tokens at this setting.** M9-S38 has not run.

**Design: M9-S38's, unchanged, except:**
- **Board:** SM8750 `1d9c8f40`, pinned 99b95488c, Llama 3.2 3B Q4_0, NPU lane at `GGML_HEXAGON_NHVX=5`. Validity: the
  lane log reads `hwinfo: threads 5`.
- **Cooling:** ≤ 36.0 °C and ≥ 10 min before each pass (the SM8750 rule).
- **Order:** after M9-37, then M9-39 (chain `results/nd/run_s_chain_sm8750.sh`). No pass starts after 2026-11-17 12:00.
- **Driver:** `results/nd/run_length_sm8750.sh` (M9-S38's driver with the board, thread count, cooling and output
  folder changed). Same sources, lengths, pass orders, calls, measure and reading table as M9-S38.

**Reading:** M9-S38's table (τ ≥ +0.40 in both passes: longer prompts more repeatable; ≤ −0.40: less; |τ| < 0.20 in
both: no trend; else undetermined), per board. **Both boards reported side by side; no pooled reading.**

**Expected (a guess):** "longer prompts are more repeatable" or "undetermined". Low confidence.

**Limits:** as M9-S38; one thread count per chip, and the two chips at different thread counts, so a difference
between the chips is not attributed to the chip.

## Amendment M9-40: one multiply alone, either side of the HMX switch, 500 runs per case on the SM8750 (fixed 2026-11-16 about 09:54, BEFORE any run)
Under the standing OK; Gagan 2026-11-16 ~09:55: "do both" (this and M9-41).
- **Seen before:** M9-37 (model level, 6 threads: `-ub 4` 1.000 / 1.000, `-ub 5` 0.004 / 0.000); M9-30 (single ops on
  this chip, 10 runs per case: 0 nondeterministic of 5,250, the perf MUL_MAT cases included); M9-S6c3 (SM8650: no case
  reproducible at 500 runs; pooled 11 / 4,000 at default against 0 / 4,000 at 1 thread). **No 500-run test on the SM8750.**
- **Question:** does a single Q4_0 multiply vary when it is large enough to use HMX (more than 4 rows) and not when it
  is not, with nothing else running?

**Cases:** `test-backend-ops` perf MUL_MAT, type_a Q4_0, type_b f32, m = 4096, k = 14336, **n = 3, 4, 5, 8** (n = rows;
HMX is used for n > 4, `HTP_MM_HMX_MIN_NROWS`). Selected with
`-p 'type_a=q4_0,type_b=f32,m=4096,n=(3|4|5|8),k=14336,'`.
- **Validity probe before the arms:** one `-r 2` call at default threads; it must return exactly 4 `REPEAT MUL_MAT`
  lines. Otherwise the run stops and nothing is read.

**Arms:** D_a, T1_a, T1_b, D_b (D = default 6 HVX threads, T1 = `GGML_HEXAGON_NHVX=1`), `test-backend-ops repeat
-b HTP0 -r 250` each, so 500 runs per case per setting.
- Package `/data/local/tmp/llm/nd_m3/pin-6afix` (the fixed #6a harness, `63ec5dac9`, pushed in M9-30), checked by
  sha256 (`bin/test-backend-ops`, `lib/libggml-htp-v79.so`, `lib/libggml-hexagon.so`) against
  `~/nd-m3-build/pin-repeatfix/pkg/llama.cpp` before the first arm.
- Cooling ≤ 36.0 °C and ≥ 10 min between arms. Driver `results/nd/run_m9_40.sh`. No arm starts after 2026-11-17 12:00.

**Measure and per-case reading:** M9-S6c3's, unchanged (`bench.nd_opaudit rates`): odd runs = min(k, runs − k), summed
over the two D and the two T1 arms; one-sided Fisher p; readings "varies at 1 thread too" (T1 ≥ 3), "reproducible at
default threads" (T1 = 0 and p < 0.01), "very rare" (D ≤ 2), "undetermined".

**Primary reading:**
1. **"The switch, in one op":** both n = 5 and n = 8 read "reproducible at default threads", and both n = 3 and n = 4
   read "very rare".
2. **"Not in one op":** all four cases read "very rare".
3. **"Other":** anything else (described, not interpreted further).

**Expected (a guess):** 2 (single ops have not varied on this chip at 10 runs). Low confidence.

**Limits:** a perf shape (4096 × 14336), not a Llama 3B shape; the harness pauses between runs.

## Amendment M9-41: GSM8K with the fix (3 HVX threads) against the default, on the SM8750 (fixed 2026-11-16 about 09:54, BEFORE any run)
- **Seen before:** M8b (SM8650, default 4 threads, 2026-11-10/11): 533 / 4,500 text-differing pairs on the NPU, 9
  questions whose final number changes, accuracy per pass 0.69–0.73. M9-35 / M9-39 / M9-36: 3 threads bit-identical
  on agent prompts on the SM8750 (500 / 500 calls, both models). **No GSM8K call on the SM8750.**
- **Question:** does the fix remove the run-to-run variation on long free-form maths replies, and with it the accuracy
  spread?

**Design:** M8b's, on the SM8750. Llama 3.2 3B Q4_0 (`Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`), pinned 99b95488c,
NPU lane, `reports/data/nd_gsm8k100_requests.json` (the same 100 questions, zero-shot, `#### <number>`, no grammar,
temperature 0, seed 0, no prompt cache, cap 256 tokens), `bench.nd_repeat run`, 5 passes per session.
- **Sessions, in this order:** **D_s1** (default 6 threads), **F_s1** (`GGML_HEXAGON_NHVX=3`), **F_s2**, **D_s2**. A
  fresh server per session (`bench/nd_queue.sh`, cooling ≤ 36.0 °C and ≥ 10 min).
- **Validity:** each lane log's `hwinfo: threads` equals 6 (D) or 3 (F).
- Driver `results/nd/run_m9_41.sh`; runs after M9-40. No session starts after 2026-11-17 12:00.

**Measures (M8b's scorer, `bench.nd_gsm8k score`, run separately on the two D files and the two F files):** pairs with
different text (within s1, within s2, all 45 pairs per question); questions with more than one reply; pairs with a
different final number; questions both right and wrong; accuracy per pass (10 passes per setting).

**Primary reading (within-session text-differing pairs):**
1. **"The fix makes GSM8K repeatable":** F has 0 within-session text-differing pairs in both sessions, and D has more
   than 0 in at least one session.
2. **"The fix is not enough":** F has more than 0 within-session text-differing pairs in both sessions.
3. **"Partial":** anything else (including D with 0 in both sessions: nothing to remove).

**Also reported (not gating):** cross-session F pairs (s1 against s2; a fresh server each); the accuracy range over the
10 passes per setting; replies cut at the cap; "@" garbage; failed calls; median call per setting.

**Expected (a guess):** 1, with F accuracy one value over all 10 passes.

**Limits:** one chip, one model, 100 questions; arm order D, F, F, D (counterbalanced once).
- **Addition, 2026-11-16 ~14:00: M9-S39 reinstated on the SM8650, design unchanged** (Shubham: "we choose 300 calls and
  add it in the 8650 queue"). Same tuner (`--need 300`), candidates 4, 3, 2, 1, Qwen3 then Llama, validation 500,
  reference 100, cooling ≤ 35.1 °C, reading rule and expectations as registered above; no step starts after
  2026-11-17 12:00. Starts after the gate's B/D (driver `results/nd/run_tune300.sh sm8650`, unchanged). **Seen
  before:** M9-39's SM8750 result (both models "works", 3 threads). No SM8650 tuner call has been made (the earlier
  start was stopped before any call). **Human decision recorded:** the 300-call tuner is the design the paper presents;
  M9-35 (100 calls) is reported as the reason.

## Amendment M9-42: the wait sweep between 30 and 100 µs on the SM8750 (written 2026-11-16 about 14:05, committed 16:12, BEFORE any run)
Gagan 2026-11-16 ~14:00: "yes" (queue the 30–100 µs sweep after GSM8K); ~16:12 "yes start running" (driver as proposed, deleting only our own sweep folders).
- **Seen before:** M9-21 (SM8750, same prompts): pinned 7.3 / 10.5%; 1 µs 5.2 / 0.35%; 5 µs 5.5 / 6.2%; 10 µs 0.55 /
  0.50%; **30 µs 15.4 / 12.4%** (17 / 18 prompts varying); **100 µs 100 / 93.5%** (0 / 1 prompts varying; the one was a
  single call). M9-22, M9-34: 100 µs repeatable. **No wait between 30 and 100 µs has been run.**
- **Question:** between 30 and 100 µs, does repeatability switch on at one wait (a threshold), or rise gradually?

**Builds:** each is M9-21's patch (one busy-wait before the multithreaded HVX copy of HMX output, `matmul-ops.c`,
`transfer_output_chunk_threaded`) on top of 99b95488c, with only the wait changed:
W40 `c37f665a5`, W50 `9a8ee2dc4`, W60 `2cdd57685`, W80 `77c7f07ee`; controls W30 `a0ed4b466` and W100 `f7a381369`
(M9-21's builds). Built by `bench/nd_build_m3.sh` (same image, preset and flags as the pinned package).
- Each push is checked by sha256 against the laptop package and by `llama-server --version` (the build's commit).
- At most one sweep build (W30–W80) on the board at a time: our own sweep folders `nd_m3/pin-swait<w>` are deleted
  after use (standing rule: only our own finished build folders). `pin-swait` (W100) stays.

**Arms** (Llama 3.2 3B Q4_0, NPU lane, default 6 HVX threads, `reports/data/nd_m9_first20.json` × 5, `bench.nd_probs`;
cooling ≤ 36.0 °C and ≥ 10 min), palindromic:
pass A **W30, W40, W50, W60, W80, W100**; pass B **W100, W80, W60, W50, W40, W30**. Driver `results/nd/run_m9_42.sh`,
after M9-41. No arm starts after 2026-11-17 12:00.

**Measures:** per arm, prompts varying (of 20, by full token record), the bit-identical share (M9-17 primary, first 2
calls set aside), failed ("@") calls, median call.
- An arm is **repeatable** if at most 1 of 20 prompts varies (M9-21's W100 B showed that one odd call can vary one
  prompt), and **not repeatable** if 10 or more vary.

**Reading:**
1. **"A sharp threshold at w\*":** in both passes, every arm below w\* is not repeatable and every arm at or above w\*
   is repeatable, with the same w\* in both passes.
2. **"A threshold that moves":** both passes split this way, at different waits.
3. **"Gradual or other":** anything else (an arm with 2–9 prompts varying in either pass, or no clean split). The shape
   is described, not interpreted further.

**Expected (a guess):** 1, with w\* at 50 or 60. Low confidence.

**What a threshold would and would not show:** it bounds how long, after the kernel decides HMX is done, its output
keeps changing (between the last non-repeatable and the first repeatable wait). It does not name the mechanism.

**Limits:** one chip, one model, 20 prompts per arm; the busy-wait also delays every copy, so the timing shifts the
whole graph, not only the copy.

## Amendment M9-43: what the wrong values are, a tile-level probe on the SM8750 (fixed 2026-11-16 about 16:20, BEFORE any run)
Gagan 2026-11-16 ~16:00: "can we find the mechanism as well?", then "yes start running … make full use of all the devices".
- **Seen before:** the variation needs HMX (M9-37: 4 rows 1.000, 5 rows ≈ 0), more than a few HVX threads (M9-8,
  M9-36), and a full graph (M9-40: one multiply alone 0 of 4,000). A 100 µs wait before the threaded copy of HMX
  output removes it (M9-21/22/25); read-back (M9-23), polling (M9-24) and no overlap (M9-27) each remove only part.
  **No test has looked at the wrong values themselves.**
- **Question:** when the output varies, does the threaded HVX copy write values that differ from what VTCM holds once it
  has returned, and if so, are they the buffer's old contents ("stale") or something else?

**Build `pin-probe` (`5b0004f4b`, on 99b95488c, no wait; `1a5096602` did not compile, fixed by dropping one `#include`, before any run):** `transfer_output_chunk_threaded` runs the unchanged copy,
then, on the calling thread, converts the same VTCM chunk again with the same kernel
(`transfer_output_chunk_fp16_to_fp32`, one thread) and compares it bit for bit with what the copy wrote. Each
differing element is classed **stale** (equal to what the same VTCM buffer gave at the end of its previous copy, same
geometry, through the same kernel), **other** (a shadow exists and it is not equal), or **no shadow**. Also recorded:
the HVX thread whose slice held it (mask). Counters per op go back in the op's profile slots; the host logs
`nd-probe` lines (ops with differences) and a cumulative `nd-probe-total` line per batch. The probe adds work after each
copy (single-threaded re-conversion and a copy of the chunk), so it changes the timing.
**Positive control build `pin-probectl` (`797fa6e27`, on `5b0004f4b`; `9a7afe556` was mistakenly made on the uncompilable `1a5096602` and failed to build, before any run):** the same, plus one flipped low bit in each chunk's first
copied element; the probe must count every chunk.

**Arms** (Llama 3.2 3B Q4_0, NPU lane, `reports/data/nd_m9_first20.json`, `bench.nd_probs`, cooling ≤ 36.0 °C and
≥ 10 min, pushed by sha256 and `--version`, no board deletions), in this order:
1. **CTL**: `pin-probectl`, 6 threads, 20 prompts × 1.
2. **P6_a**: `pin-probe`, 6 threads (default), 20 × 5.
3. **P3**: `pin-probe`, `GGML_HEXAGON_NHVX=3`, 20 × 5 (negative control).
4. **P6_b**: `pin-probe`, 6 threads, 20 × 5.
Driver `results/nd/run_m9_43.sh`, after M9-42. No arm starts after 2026-11-17 12:00.

**Validity:** each arm's lane log has an `nd-probe-total` line with checked > 0, and `hwinfo` shows the arm's thread
count. **CTL passes** if its differing chunks equal its checked chunks. If CTL fails, the probe is broken and no P arm is
read.

**Measures:** per arm, from the last `nd-probe-total`: chunks checked, chunks differing, elements differing, stale /
other / no shadow, thread mask; and the bit-identical share (M9-17 primary, first 2 calls set aside), prompts varying,
failed ("@") calls, median call.

**Reading (P6_a and P6_b; "classified" = stale + other):**
1. **"The copy reads stale data":** elements differ in both arms, and stale ≥ 80% of classified in both.
2. **"Something else is written":** elements differ in both arms, and other ≥ 80% of classified in both.
3. **"The copy is faithful":** 0 differing elements in both arms while the share is < 0.95 in both: the variation is
   already in VTCM when it is copied (HMX's inputs or HMX itself), not made by the copy.
4. **"The probe hides it":** share ≥ 0.99 in both arms (the probe's own timing removes the variation; undetermined).
5. **"Mixed":** anything else.
P3 is expected to show 0 differing elements and share ≥ 0.99; if it does not, that is reported first.

**Expected (a guess):** 1 or 4. Low confidence.

**Limits:** one chip, one model; the probe compares against VTCM **after** the copy has returned, so a value that is
still changing later is not seen; "stale" needs the same buffer and geometry on its previous use; only this one copy
function is probed (not the scattered or other output paths).

## Amendment M9-S42: the 30–100 µs wait sweep on the SM8650 (v75), the twin of M9-42 (fixed 2026-11-16 by commit, BEFORE any run)
Shubham's side, at Gagan's request (TASKS 16:14, "if you have a gap on the SM8650, the 30–100 µs sweep on v75 would be
the twin"); Shubham 2026-11-16 ~17:30: "move them in project folder and start working".
- **Seen before:** M9-42's design and its first two SM8750 arms, raw (A_W30 share 0.293 on 58 calls, 14 / 20 prompts
  varying; A_W40 0.165, 17 / 20); M9-22 on this board (W100: 100% / 99.85%, pinned 0.0–0.18%); M9-21 (SM8750, 1–30 µs
  no effect). **No wait between 30 and 100 µs has been run on the SM8650.**
- **Builds:** Gagan's five v75 packages (`share_m9_42`, received 17:30): W30 `a0ed4b466`, W40 `c37f665a5`, W50
  `9a8ee2dc4`, W60 `2cdd57685`, W80 `77c7f07ee`; W100 = `pin-swait` (`f7a381369`), already on the board. Checked on the
  laptop before any push: every tarball against the zip's `SHA256SUMS` (5 / 5 OK); every unpacked file against the
  build's `MANIFEST.sha256` (134 / 134 per build); the commit string inside each build; `libggml-htp-v75.so` present.
  (The abbreviated W40 and W80 hashes in Gagan's 16:47 TASKS line differ from the files by a character or two; the full
  `SHA256SUMS` matches. Recorded for Gagan to confirm.) Local copies: `device/nd_pkgs/m9_42/` (not committed).
- **Design: M9-42's, unchanged, except:** SM8650 `ab8f6592`; default **4** HVX threads; cooling ≤ **35.1 °C** and
  ≥ 10 min; arms palindromic A: W30 W40 W50 W60 W80 W100, B: W100 W80 W60 W50 W40 W30; Llama 3.2 3B Q4_0, 20 prompts
  × 5 (`reports/data/nd_m9_first20.json`); each push checked by sha256 against the laptop package and by `--version`.
- **Board space:** 264 MB free, each build ~180 MB. One sweep build on the board at a time; before the next push the
  driver deletes **only the sweep folder it pushed itself** (`nd_m3/pin-swait<w>`, a verified copy stays on the
  laptop). Nothing that was on the board before this run is touched; `pin-swait` (W100) stays. Push only if ≥ 230 MB free.
- **Order:** after M9-S39 (driver `results/nd/run_m9_s42.sh`, waits for `run_tune300.sh`). No arm starts after
  2026-11-17 12:00.

**Measures and reading: M9-42's, unchanged** (repeatable: ≤ 1 of 20 prompts varying; not repeatable: ≥ 10; readings
"a sharp threshold at w\*" / "a threshold that moves" / "gradual or other"). **Both boards are reported side by side; no
pooled reading.** The two chips run at their own default thread counts (4 and 6), so a different w\* is not attributed
to the chip alone.

**Expected (a guess):** W100 repeatable (as M9-22). Where the threshold falls on v75: no guess.

## Amendment M9-S44 (#29): `-ub 4` as a fix, repeatability, time and energy per answer, both chips (fixed 2026-11-16 by commit, BEFORE any run)
Shubham 2026-11-16 ~18:15 (queue plan §2c: "#29 chained tonight after M9-S42 and M9-43"), ~18:20 "check with his plan
and do accordingly". Driver `results/nd/run_m9_s44.sh BOARD` (S runs the SM8650 part, G the SM8750 part).
- **Seen before:** M9-37 (SM8750, 6 threads): `-ub 4` 1.000 / 1.000 with 16.8 s per call, `-ub 5` 0.004 / 0.000 with
  10.8 s; M9-36 (SM8750 thread curve, 60-call arms, fuel gauge): default 2.19 s, 3 threads 1.10×; M9-S39 (SM8650):
  1 thread 1.9×; M9-22 / M9-S34 (SM8650): the 100 µs wait +14–18%. **No `-ub 4` call on the SM8650.**
- **Question:** is a micro-batch of 4 rows (HMX never used in prompt processing) a cheaper repeatable setting than the
  thread fix or the wait, per answer, in time and in fuel-gauge energy?

**Arms (per board; Llama 3.2 3B Q4_0, pinned 99b95488c except W):**
| arm | setting | SM8650 | SM8750 |
|---|---|---|---|
| D | default | 4 threads | 6 threads |
| U4 | `-ub 4`, default threads | `ND_LANE_ARGS="-ub 4"` | same |
| T | the tuner's safe thread count (M9-S39 / M9-39) | `GGML_HEXAGON_NHVX=1` | `GGML_HEXAGON_NHVX=3` |
| W | the 100 µs wait build `pin-swait` (f7a381369), default threads | yes | yes |
Order, palindromic: **D, U4, T, W, W, T, U4, D** (suffix _a / _b).

**Calls and energy: M9-S34 / M9-36's method, unchanged** (`reports/nd/energy_fuelgauge_prereg.md`): 2 warm-up calls kept
apart, 30 s idle, `reports/data/nd_m9_first20.json` × 3 = 60 calls, 30 s idle; fuel-gauge logger through `su 0`; clock
sync at both ends; analysis `results/nd/energy_fuelgauge_sm8750/analysis.py --arms`. Cooling: SM8650 ≤ 35.1 °C, SM8750
≤ 36.0 °C, ≥ 10 min before each arm. **Energy figures are fuel-gauge readings, reported as read** (TA's method).
**Validity:** each lane log shows the arm's thread count; U4's shows `n_ubatch = 4`; W's server prints commit f7a381369.

**Measures per arm:** bit-identical share (M9-17 primary, first 2 calls set aside), prompts varying (of 20, by full token
record), failed ("@") calls, median call, gross J per call (as read).

**Reading, per board (U4 against T and W, both passes):**
1. **"`-ub 4` is a cheaper fix":** U4 share ≥ 0.99 with 0 failed calls in both passes, and U4's median call is below
   both T's and W's in both passes.
2. **"`-ub 4` fixes it, at a higher cost":** U4 share ≥ 0.99 with 0 failed in both passes, not reading 1.
3. **"`-ub 4` does not fix it":** U4 share < 0.95 in both passes.
4. **"Partial":** anything else.
Energy is reported beside the reading, as read; it does not decide it.

**Expected (a guess):** reading 2 on both chips (M9-37's 16.8 s per call at `-ub 4` on the SM8750). Low confidence on
the SM8650.

**Order and cutoff:** SM8650 after M9-S42; SM8750 after M9-43. No arm starts after 2026-11-18 12:00.
**Limits:** one model, 60 calls per arm, one pass pair; energy below the gauge's resolution in earlier arms (as read).

## Amendment M9-S45 (#25): is the length effect the chip or the thread count? (fixed 2026-11-16 by commit, BEFORE any run)
Same request as M9-S44. Follows M9-S38 (SM8650, 3 threads: "longer prompts are less repeatable", τ −0.87 / −0.89) and
M9-S38b (SM8750, 5 threads: "no length trend", τ −0.18 / 0.00), which differ in chip **and** thread count.
- **Design decision (recorded):** no single thread count is partly repeatable on both chips (SM8650 has at most 4
  threads; the SM8750 is repeatable at 1–3 threads on agent prompts), so "one shared thread count" alone cannot separate
  the two. Two runs instead, each changing one thing:
  - **M9-S45a, chip at equal threads:** the SM8750 at **3 threads**, the count of M9-S38 (G runs; long prompts may vary
    there even though agent prompts do not).
  - **M9-S45b, thread count on the same chip:** the SM8650 at **2 threads** (S runs).
- **Seen before:** M9-S38, M9-S38b, the thread curves (M9-8, M9-11). **No length-sweep call at these settings.**
- **Design: M9-S38's, unchanged** (12 lengths 50–2,500 tokens, 6 FaultExplainer sources, 5 reps, passes LA and LB in
  reversed order, first 2 calls of a session set aside), except the board and thread count. Validity: the lane log reads
  `hwinfo: threads 3` (S45a) or `threads 2` (S45b). Cooling as M9-S44. Driver `results/nd/run_m9_s45.sh BOARD NHVX`.
- **Reading, per run: M9-S38's table** (τ ≥ +0.40 both passes: more repeatable; ≤ −0.40: less; |τ| < 0.20: no trend;
  else undetermined). **Comparison (descriptive, fixed now):** if S45a reads "less repeatable" like M9-S38, the length
  effect follows the **thread count**, not the chip; if S45a reads "no trend" like M9-S38b, it follows the **chip**. S45b
  shows whether the SM8650's effect holds at 2 threads. Anything else is described, not interpreted.
- **Expected (a guess):** none. **Order:** SM8650 after M9-S44; SM8750 when G chooses. No pass after 2026-11-18 12:00.

## Amendment M9-S46 (#27): the model sweep, how widespread is it? Six more models, default vs safe threads, both chips (fixed 2026-11-16 by commit, BEFORE any run)
Shubham 2026-11-16 ~18:25: "yes do it and all the scripts or anything needed to build take it and start building".
- **Seen before:** m1b (SM8650: Qwen3 varies, Gemma 3 1B and Qwen2.5 0.5B 0 pairs), M9-7 (SM8750: Gemma varies at 6
  threads, Qwen2.5 0.5B does not), the thread curves and tuners for Llama 3B and Qwen3 (M9-8/11/12/15, M9-39, M9-S39).
  **No call with any of the six models below.**
- **Models (common, open on Hugging Face, ≤ 3B so they fit the boards; revision pinned):** Qwen3-0.6B (`c1899de289a0`),
  Llama-3.2-1B-Instruct (unsloth mirror, `5a8abab4a5d6`), Qwen2.5-1.5B-Instruct (`989aa7980e4c`), SmolLM2-1.7B-Instruct
  (`31b70e2e869a`), gemma-2-2b-it (unsloth mirror, `457f2e15bf55`), Qwen2.5-3B-Instruct (`aa8e72537993`). Built by
  `bench/build_sweep_models.sh` with the Phase 0b recipe (every matrix Q4_0, token embedding and output Q8_0, from the
  16-bit weights, host llama.cpp 99b95488c); each file's size, sha256 and type counts in
  `results/nd/m9_sweep_models/<name>.json`. A model whose build fails, or which does not load fully on the NPU, is
  reported as such and not replaced.
- **Arms per model and board:** **D** (default threads: 4 on the SM8650, 6 on the SM8750) and **T** (the tuner's safe count:
  1 on the SM8650, 3 on the SM8750), pinned 99b95488c, NPU lane, `reports/data/nd_m9_first20.json` × 5 = 100 calls, the
  server's own chat template. Order D, T for models 1, 3, 5 and T, D for 2, 4, 6. Cooling as M9-S44.
- **Validity:** each lane log shows the arm's thread count and all layers offloaded; the board file's sha256 equals the
  build's. The six names are added to `bench.board.CANDIDATES` with the builds' sha256 (mechanical; no other change).
- **Board space:** one sweep model on a board at a time; the driver deletes only the model file it pushed itself after its
  two arms. **The SM8650 has 0.26 GB free and the largest model is about 1.9 GB: its part waits for Shubham's OK on what
  may be removed from the board** (rule 5). The SM8750 part runs when G has space.

**Measures per arm:** prompts varying (of 20, by full token record), bit-identical share (M9-17 primary, first 2 calls set
aside), failed ("@") calls, median call. Classes (M9-42's): **repeatable** ≤ 1 prompt varying; **not repeatable** ≥ 10;
**partial** 2–9.

**Readings, per board:**
- **A, how widespread:** k = number of the six models that are not repeatable or partial at **D**. "Widespread" if k ≥ 3;
  "limited" if k is 1 or 2; "none" if k = 0.
- **B, does the safe setting generalise:** "the safe thread count fixes every model" if all six are repeatable at **T**;
  "fixes most" if 4–5; "does not generalise" if ≤ 3.
Both boards reported side by side; no pooled reading.

**Expected (a guess):** A "widespread" on both chips; B "fixes every model". Low confidence.
**Order and cutoff:** SM8650 after M9-S45 and after space is freed; SM8750 when G chooses. No arm after 2026-11-19 12:00.
**Limits:** one prompt set, 100 calls per arm, models ≤ 3B, Q4_0 only.

## Amendment M9-S48 (#28): is it the HMX switch on the SM8650 too? Micro-batch 4 against 5, twin of M9-37 (fixed 2026-11-16 by commit, BEFORE any run)
Shubham's side, queue plan §2c ("#28 4 vs 5 rows" on the SM8650); chained after M9-S46 so the board does not idle.
- **Seen before:** M9-37 (SM8750, 6 threads): `-ub 4` 1.000 / 1.000, `-ub 5` 0.004 / 0.000. M9-S44 on this board, arm
  U4_a (60 calls): `-ub 4` 1.000, 0 of 20 prompts varying, 23.3 s per call. **No `-ub 5` call on the SM8650.**
- **Design: M9-37's, unchanged, except the board:** SM8650 `ab8f6592`, pinned 99b95488c, default **4** HVX threads,
  Llama 3.2 3B Q4_0, `reports/data/nd_m9_first20.json` × 5 = 100 calls per arm, arms in this order **UB4_a** (`-ub 4`),
  **UB5_a** (`-ub 5`), **UB5_b**, **UB4_b**; cooling ≤ 35.1 °C and ≥ 10 min. Validity: each lane log's `n_ubatch` equals
  the arm's setting and `hwinfo` shows 4 threads. Driver `results/nd/run_m9_s48.sh` (Gagan's `run_m9_37.sh` with the
  SM8650's serial, cooling and wait list). No arm starts after 2026-11-18 12:00.
- **Measures and reading: M9-37's, unchanged** (primary bit-identical share, first 2 calls set aside; per-call listing
  and passes 1–4 share as secondaries): **1 "the HMX switch"** both UB4 ≥ 0.99 and both UB5 < 0.95; **2 "not the
  switch"** both UB4 < 0.95, or both UB5 ≥ 0.99; **3 "partial"** anything else. Both chips reported side by side.
- **Expected (a guess):** 1, as on the SM8750. Low-to-medium confidence (M9-S44's U4 arm is already 1.000 here).

## Amendment M9-44: how often the 100 µs wait still varies on the SM8750 (fixed 2026-11-17 about 01:04, committed in 28b3b33, BEFORE any run)
G's side (TASKS #35), started without a question under Gagan's standing rule (2026-11-16 22:40, "keep running
something … don't keep the board idle"); the SM8750 has no other registered item after M9-S46.
- **Seen before:** on v79 the 100 µs wait (`pin-swait`, `f7a381369`) gave 1 prompt varying in M9-21 W100 B, 0 / 3 in
  M9-42 (A / B, 3 odd calls of 98 in B_W100), 0 "@" of 108 long prompts in M9-25. 3 threads: 0 differences in 800+ calls
  per model (M9-39, M9-41). **The rate at 100 µs is not known**; M9-42's report leaves the paper wording ("lowers the
  rate, not removes it") open for G + S. This run measures the rate on more calls; it does not change any setting.
- **Arms** (Llama 3.2 3B Q4_0, NPU lane, `reports/data/nd_m9_first20.json`, `bench.nd_probs`, 20 prompts × **15** = 300
  calls per arm, cooling ≤ 36.0 °C and ≥ 10 min, no pushes, no board deletions), in this order:
  1. **W100_a**: `pin-swait` (`f7a381369`, already on the board), 6 threads.
  2. **T3**: pinned 99b95488c, `GGML_HEXAGON_NHVX=3` (control, expected 0 odd calls).
  3. **W100_b**: as W100_a.
  Driver `results/nd/run_m9_44.sh`, after M9-S46 on the SM8750. No arm starts after 2026-11-18 12:00.
- **Validity:** each lane log shows `hwinfo` with the arm's thread count (6, 3, 6) and W arms the commit `f7a381369`.
- **Primary measure:** odd calls (`bench.nd_tune.odd_calls`, first 2 calls set aside) per arm, pooled over W100_a and
  W100_b (596 calls). Also: prompts varying, bit-identical share (M9-17), failed and "@" calls, median call, chip °C.
- **Reading (pooled W100 odd calls):**
  1. **"Repeatable at this depth":** 0 in both W arms (rate < 0.5 %, 95 %, rule of three on 596 calls).
  2. **"Low but nonzero rate":** 1–30 pooled (up to about 5 %).
  3. **"Not a fix on this chip":** more than 30 pooled.
  If T3 has any odd call, that is reported first and the reading is given with that caveat.
- **Expected (a guess):** 2. Low-to-medium confidence (M9-42 B_W100 3 / 98).
- **Limits:** one chip, one model, the 20 agent prompts (~700 tokens); 15 repeats of the same 20 prompts, so calls of a
  prompt are not independent; one session per arm.

## Amendment M9-S49 (#24): does a short chain of multiplies reproduce it? MUL_MAT_CHAIN, 500 runs per case, both chips (fixed 2026-11-17 by commit, BEFORE any run)
Shubham's side, idea and code (TASKS #24; Shubham: "claim it as our idea and code"); G supplies only the repeat-mode
patch (`paper_nd/patches/6a_repeat/`) and the board build `pin-s24chain` (our patch applied as `e5b5ecbc0`).
- **Seen before:**
  - one multiply alone does not reproduce it: M9-S6c3 (SM8650, 4096 × 14336, 500 runs per case: no case reproducible;
    pooled 11 / 4,000 odd runs at default against 0 / 4,000 at 1 thread) and M9-40 (SM8750, n = 3, 4, 5, 8: 0 odd runs of
    4,000, "not in one op");
  - the whole model does (M9-17 onward), and only above 4 rows (M9-37, M9-S48 pending on the SM8650);
  - the patch's Metal check on S's Mac (20 / 20 pass against CPU; repeat mode 20 / 20 identical at `-r 3`). **No chain
    case has run on either board.**
- **Question:** is the smallest graph that varies bigger than one multiply but much smaller than the model? Two or three
  Q4_0 multiplies back to back at Llama 3.2 3B layer sizes is the next step up.

**Cases:** the patch's 20 eval cases, op `MUL_MAT_CHAIN` (selected with `-o MUL_MAT_CHAIN`, no `-p` filter): Q4_0,
k0 = 3072, m1 = 8192, m2 = 3072; dep ∈ {1 (each output feeds the next, like ffn_up → ffn_down), 0 (multiplies share the
input, outputs added)} × depth ∈ {2, 3} × n ∈ {4, 5, 8, 64, 512}. n = 4 is the HVX-only control (below the HMX switch).
- **Validity probe before the arms:** one `-r 2` call at default threads. It must return exactly 20 `REPEAT
  MUL_MAT_CHAIN` lines, none "not supported" or failed, and `GROUP_END rc=0`. Otherwise the run stops and nothing is
  read (a new amendment would be needed).

**Arms, per board:** D_a, T1_a, T1_b, D_b (D = default threads: 4 on the SM8650, 6 on the SM8750; T1 =
`GGML_HEXAGON_NHVX=1`), `test-backend-ops repeat -b HTP0 -r 250 -o MUL_MAT_CHAIN` each, so 500 runs per case per thread
setting per board.
- Package `/data/local/tmp/llm/nd_m3/pin-s24chain` (G's build of `e5b5ecbc0`), checked by sha256 before any arm
  (`bin/test-backend-ops`, `lib/libggml-hexagon.so` and the board's `libggml-htp-v75.so` / `-v79.so`) against
  `results/nd/pin-s24chain.sha256`, which G commits with the build.
- Cooling between arms: ≤ 35.1 °C (SM8650) / ≤ 36.0 °C (SM8750) and ≥ 10 min.
- Each arm has a 5,400 s time limit. An arm that does not end with `GROUP_END rc=0` is incomplete; that board's reading is
  then "incomplete" and the completed cases are described only.
- Order: SM8650 after M9-S48; SM8750 after M9-44. Driver `results/nd/run_m9_s49.sh sm8650|sm8750`. No arm starts after
  2026-11-20 12:00.

**Measure and per-case reading:** M9-S6c3's, unchanged (`bench.nd_opaudit rates`): odd runs = min(k, runs − k), summed
over the two D arms and over the two T1 arms; one-sided Fisher exact p for "more odd runs at D"; per case "varies at
1 thread too" (T1 ≥ 3), "reproducible at default threads" (T1 = 0 and p < 0.01, i.e. 7 or more odd runs at D),
"very rare" (D ≤ 2), "undetermined" otherwise.

**Reading, per board (primary):**

| reading | rule |
|---|---|
| **1 "a short chain reproduces it"** | at least one case with n ≥ 5 reads "reproducible at default threads" |
| **2 "not in a short chain"** | 0 odd runs at default over all 20 cases (both D arms) |
| **3 "rare in a short chain"** | anything else |

Computed by `bench.nd_opaudit chain` (`chain_reading`; tests `tests/test_nd_opaudit.py`, 12 pass, the 5 new ones caught 5 of 5
mutations). Checked on a Metal dry run of the same 20 cases (`-r 3`): 20 cases, 16 HMX, reading 2.

- Reported first, before the reading, if they occur: any case "varies at 1 thread too"; any odd run in an n = 4 case
  (the HVX-only control, expected 0).
- Secondary: pooled odd runs D vs T1 over the 16 HMX cases with the one-sided Fisher p; dep = 1 against dep = 0 and
  depth 2 against 3, described only.
- The two chips are reported side by side; no reading is drawn from a difference between them (different thread counts).

**Expected (a guess):** 2 on the SM8750 (M9-40's 0 / 4,000), 3 on the SM8650 (M9-S6c3's 11 / 4,000). Low confidence:
a chain is still far smaller than the 28-layer graph that varies.

**Limits:**
- The repeat mode re-writes every input and weight tensor before each run (patch 0001, `ggml_backend_tensor_set` in the
  run loop), so runs are not back-to-back graph calls as in the model; a fault that needs back-to-back token steps, the
  KV cache or attention would not show here. Reading 2 says only that these chains do not reproduce it.
- Q4_0 only, one weight layout; random inputs, not model activations.

## Amendment M9-S50 (#32): does the wait hold on long prompts on v75? 80 and 100 µs, prompts up to 2,500 tokens, SM8650 (fixed 2026-11-17 by commit, BEFORE any run)
Shubham's side (TASKS #32; Shubham 2026-11-17 ~03:30: "ok start writing the code").
- **Seen before:** M9-S42 (SM8650, ~700-token agent prompts): 80 and 100 µs repeatable in both passes, every wait below
  80 µs not ("a sharp threshold at 80 µs"); M9-22 (100 µs fixes v75 on agent prompts). M9-S38 / M9-S45b (SM8650, pinned,
  3 and 2 threads): prompts of 700 tokens or more vary in almost every source (28 / 26 of 30 long cells at 2 threads).
  **No call with a wait build on a prompt longer than ~700 tokens on this chip.**
- **Question:** the wait is v75's cheapest fix, but it was tested only on ~700-token prompts, and long prompts are where
  this chip varies most. Does it still give identical answers on prompts up to 2,500 tokens?
- **Design decision (recorded):** TASKS #32 named M9-25's design (FaultExplainer replies, "@" garbage). The question is
  repeatability, and M9-S38's length sweep is the test where v75's long-prompt variation was measured, so its design is
  used instead, unchanged except the build. Garbage is not measured (16-token answers).

**Design: M9-S38's** (`bench/nd_length_sweep.py`; the same 6 FaultExplainer TEP sources cut to the 12 lengths 50–2,500
tokens, 5 reps, 16 answer tokens, temperature 0, no prompt cache; first 2 calls of a session set aside), on the SM8650
`ab8f6592`, Llama 3.2 3B Q4_0, NPU lane, **default 4 HVX threads in every arm**. One pass = 360 calls, a fresh server.
- **Settings:** **D** pinned 99b95488c; **W80** `77c7f07ee` (`pin-swait80`, Gagan's v75 build from M9-S42, unpacked from
  the zip and checked against its manifest, pushed by the driver, sha256 and `--version` checked); **W100** `f7a381369`
  (`pin-swait`, on the board, `--version` checked).
- **Passes, in this order:** D_LA, W80_LA, W100_LA (length order A), then W100_LB, W80_LB, D_LB (order B, reversed).
  Cooling ≤ 35.1 °C and ≥ 10 min before each.
- **Validity:** each lane log `hwinfo: threads 4` and 29/29 layers offloaded; each build's `--version` commit as above.
- Driver `results/nd/run_m9_s50.sh`, after M9-S49 on the SM8650. The driver deletes only the W80 folder it pushed. No pass
  starts after 2026-11-20 12:00.

**Primary measure:** varying long cells per pass: cells (length ≥ 700 tokens, source), 5 lengths × 6 sources = 30 per
pass, whose kept calls have more than one full token record (`bench.nd_length_sweep waitlong`, function `varying_cells`).

**Reading, per wait setting (W80 and W100 separately; `wait_long_reading`):**

| reading | rule |
|---|---|
| **"the wait holds on long prompts"** | 0 varying long cells in both of its passes |
| **"the wait does not hold on long prompts"** | ≥ 5 varying long cells (one sixth) in both of its passes |
| **"partial"** | anything else |
| **"uninformative"** | D has fewer than 5 varying long cells in both passes (nothing to fix); reported first |

Tests `tests/test_nd_length_sweep.py` (10 pass; the 4 new ones caught 6 of 6 mutations); on M9-S45b's data the
function gives 28 / 26, equal to that report's independent recount.

**Also reported (not gating):** share by length per pass (`analyse`); varying cells below 700 tokens; failed calls;
median call per setting; chip °C.

**Expected (a guess):** W100 and W80 "hold on long prompts". Low-to-medium confidence (the wait was tested only on
~700-token prompts; M9-S42's threshold was sharp).

**Limits:** one model, one prompt family (6 sources), 16 answer tokens; one session per pass.
- **Added 2026-11-17 before any M9-S50 call (found while preparing M9-S52):** the 6 sources share their first 2,196
  tokens (the TEP process description; they differ only in the fault data at the end). So every cell at 50–1,900 tokens
  is **one prompt per length** asked in 6 interleaved groups of 5; only the 2,500-token cells are 6 different prompts.
  The long cells are therefore 4 prompts × 6 groups + 6 prompts. Design and reading unchanged (they stay comparable with
  M9-S38 / S45b, which have the same property); the report states it.

## Amendment M9-S51 (#33): GSM8K with the wait on v75, twin of M9-41 (fixed 2026-11-17 by commit, BEFORE any run)
Shubham's side (TASKS #33; same request as M9-S50).
- **Seen before:** M8b (SM8650, pinned, default 4 threads, 10–11 Nov): within-session pairs with different text 125 and
  120 / 1,000, accuracy 0.69–0.73 per pass. M9-41 (SM8750): 3 threads 0 / 4,500 pairs differ, 72% on every pass; the
  default 13–63%. M9-22, M9-S42: 100 µs repeatable on v75 agent prompts. **No GSM8K call with a wait build.**
- **Question:** on v75, does the wait (the chip's cheapest fix) remove the run-to-run variation on long free-form maths
  replies, and the accuracy spread with it?
- **Design decision (recorded):** the fix arm uses **100 µs** (`f7a381369`), the setting with the most evidence on v75
  (M9-22 and M9-S42), not the threshold value 80 µs.

**Design: M9-41's, unchanged except the board and the fix:** SM8650 `ab8f6592`, Llama 3.2 3B Q4_0, NPU lane, default 4 HVX
threads in every session, `reports/data/nd_gsm8k100_requests.json` (the same 100 questions, zero-shot, `#### <number>`,
no grammar, temperature 0, seed 0, no prompt cache, cap 256 tokens), `bench.nd_repeat run`, 5 passes per session.
- **Sessions, in this order:** **D_s1** (pinned 99b95488c), **W_s1** (`pin-swait`, `f7a381369`), **W_s2**, **D_s2**. A fresh
  server per session (`bench/nd_queue.sh`, cooling ≤ 35.1 °C and ≥ 10 min).
- **Validity:** each lane log `hwinfo: threads 4`; W sessions' build `f7a381369` (`--version` checked before D_s1).
- Driver `results/nd/run_m9_s51.sh`, after M9-S50 on the SM8650. No session starts after 2026-11-20 12:00.

**Measures (M8b's scorer `bench.nd_gsm8k score`, run separately on the two D files and the two W files), primary reading
M9-41's with F replaced by W:**
1. **"The wait makes GSM8K repeatable":** W has 0 within-session text-differing pairs in both sessions, and D has more
   than 0 in at least one session.
2. **"The wait is not enough":** W has more than 0 within-session text-differing pairs in both sessions.
3. **"Partial":** anything else (including D with 0 in both sessions: nothing to remove).

**Also reported (not gating):** cross-session W pairs; accuracy range over the 10 passes per setting; replies cut at the
cap; "@" garbage; failed calls; median call per setting (the wait's time cost on long replies).

**Expected (a guess):** 1, with W accuracy one value over all 10 passes.

**Limits:** one chip, one model, 100 questions; session order D, W, W, D (counterbalanced once).

## Amendment M9-S52 (#26, length part): does Qualcomm's Genie vary on long prompts? Prompts up to 1,900 tokens, SM8650 (fixed 2026-11-17 by commit, BEFORE any run)
Shubham's side (TASKS #26; Shubham 2026-11-17: "Up to ~1,900 tokens" for the Genie length test).
- **Seen before:** M9-S8 (SM8650, the same Genie bundle, the 20 agent prompts of ~700 tokens): 0 of 396 reply pairs
  differ. M9-S38 / M9-S45b (llama.cpp on this chip, pinned, 3 and 2 threads): prompts of 700 tokens or more vary.
  **No Genie call on a prompt longer than ~700 tokens.**
- **Question:** is Qualcomm's own runtime repeatable on the long prompts where llama.cpp's NPU backend varies most? If
  yes, the variation is specific to llama.cpp's backend, not a property of the NPU.
- **Why not 2,500 tokens:** the bundle's context is 2,048 tokens (`genie_config_nd_cap60.json`, `context.size`), and
  answers are capped at 60 tokens, so 1,900 is the longest M9-S38 length that fits.

**Design:**
- **Runtime:** the M9-S8 bundle (`/data/local/tmp/genie_bundle`, Llama 3.2 3B Instruct, AI Hub v75 export), config
  `genie_config_nd_cap60.json` (greedy, top-k 1, 60-token cap; sha256 `351760d6…`, recorded per row and checked by the
  driver), one `genie-t2t-run` process per call, prompt pushed as a file and checked by sha256 (`bench/nd_genie.py`).
- **Prompts:** M9-S38's token ids (the S45b `ids.json`: the 6 FaultExplainer TEP sources wrapped by the server's chat
  template, tokenized by the pinned build) cut to **11 lengths: 50, 75, 110, 160, 230, 330, 480, 700, 1000, 1400, 1900**
  and turned back into text by the pinned build's own server on the laptop (same model file); every cut is refused unless
  tokenizing the text gives back exactly the same ids (66 / 66 exact; `reports/data/nd_genie_length_requests.json`,
  sha256 `99b3e144…`). Each text is sent unchanged (no second template).
- **Same-prompt property (recorded):** the 6 sources share their first 2,196 tokens, so at every length here the 6 sources
  are **the same prompt**: 11 distinct prompts, each asked 30 times per pass in 6 interleaved groups of 5.
- **Passes:** **GA** (length order 700, 50, 1400, 160, 330, 75, 1000, 230, 1900, 110, 480) and **GB** (reversed), each 11 ×
  6 × 5 = 330 calls (rep-major). Cooling ≤ 35.1 °C and ≥ 10 min before each. No llama-server or test-backend-ops runs
  meanwhile (the driver waits).
- Driver `results/nd/run_m9_s52.sh`, after M9-S51 on the SM8650. No pass starts after 2026-11-20 12:00.

**Measure (`bench.nd_genie analyse-lengths`):** a cell (length, source) varies when its ok calls in a pass return more
than one reply text (Genie gives no log-probabilities). Per pass: varying cells over all 66 and over the 24 long cells
(≥ 700 tokens); failed calls; the largest gap between Genie's own prompt-token count and the cell's length.

**Reading (`genie_long_reading`; tests `tests/test_nd_genie.py`, 9 pass, the 5 new ones caught 7 of 7 mutations):**

| reading | rule |
|---|---|
| **"Genie is repeatable up to 1,900 tokens"** | 0 varying cells (all lengths) in both passes |
| **"Genie varies on long prompts"** | ≥ 4 varying long cells (one sixth of 24) in both passes |
| **"partial"** | anything else |

**Also reported:** failed calls, median call per length, the prompt-token gap (expected 0), chip °C. Compared descriptively
with llama.cpp's cells at the same lengths on this chip (M9-S38, S45b, and M9-S50's default arm).

**Expected (a guess):** "Genie is repeatable up to 1,900 tokens". Medium confidence (M9-S8: 0 / 396 at ~700 tokens).

**Limits:** one chip, one bundle, 11 distinct prompts from one prompt family; reply text only (60 tokens), so a
difference below the text cannot be seen; Genie reloads the model on every call (llama.cpp's server does not).
- **Order changed 2026-11-17 ~03:45, before any M9-S50, M9-S51 or M9-S52 call (Shubham: "yeah do it", to get the Genie
  result sooner):** on the SM8650 the order is now M9-S49 → **M9-S52** → M9-S50 → M9-S51 (was M9-S49 → S50 → S51 →
  S52). Designs, measures and readings unchanged; only the drivers' wait lists changed.

## Amendment M9-S54 (#37): how rare are odd calls with the 3-thread fix? A 2,000-call session, SM8750 (fixed 2026-11-17 by commit, BEFORE any run)
Shubham's side, for G's board (Shubham 2026-11-17: "add things in gagan's queue why is it empty after 7-8").
- **Seen before:** 3 threads on the SM8750: 0 odd calls in M9-39's 500-call validation (both models), 0 prompts varying in
  every M9-S46 T arm (6 models × 100), 0 of 4,500 GSM8K pairs (M9-41). M9-44's first 100 µs arm: 30 odd calls of 298,
  all after call 125 (a late start, not explained). **No 3-thread session longer than 500 calls.**
- **Question:** the paper's fix for this chip is 3 threads. Over a long session, does it stay at zero odd calls, and how
  small a rate can we state?

**Design:** SM8750 `1d9c8f40`, Llama 3.2 3B Q4_0, pinned 99b95488c, NPU lane, `GGML_HEXAGON_NHVX=3`,
`reports/data/nd_m9_first20.json` × 100 = **2,000 calls in one session** (`bench.nd_probs run`, `bench/nd_queue.sh`, a
fresh server, cooling ≤ 36.0 °C and ≥ 10 min before). Validity: lane log `hwinfo: threads 3` and all layers offloaded.
Driver `results/nd/run_m9_s54.sh` (G runs), after M9-S49 on the SM8750. No start after 2026-11-20 12:00.

**Primary measure:** odd calls (`bench.nd_tune odd_calls`, first 2 calls set aside: calls whose full token record differs
from the most common record of the same prompt).

**Reading:**
1. **"No odd call in 1,998"**: 0 odd calls (rate below 0.15 %, 95 %, rule of three).
2. **"Rare"**: 1–5 odd calls.
3. **"Not clean at this depth"**: more than 5.

**Also reported:** prompts varying; odd calls in the first and second 1,000 calls (descriptive, after M9-44's late start);
failed calls; "@" replies; median call; chip °C before and after.

**Expected (a guess):** 1. Medium confidence.

**Limits:** one model, the 20 agent prompts repeated 100 times (calls of a prompt are not independent), one session.

## Amendment M9-S53 (#36): does the 3-thread fix hold on long prompts for the six sweep models? SM8750 (fixed 2026-11-17 by commit, BEFORE any run)
Same request as M9-S54.
- **Seen before:** M9-S46 (SM8750): all six models repeatable at 3 threads on the ~700-token agent prompts, 5 of 6 vary
  at the default. M9-S45a: Llama 3.2 3B at 3 threads identical at every length up to 2,500 tokens. **No sweep model on
  prompts longer than ~700 tokens.** M9-S46's report lists this as not verified.
- **Question:** does the fix that works for every model on agent prompts also hold on long prompts for those models?

**Design: M9-S45a's (M9-S38's length sweep) per model**, at `GGML_HEXAGON_NHVX=3`, on the SM8750: the six M9-S46 models
(Qwen3-0.6B, Llama-3.2-1B-Instruct, Qwen2.5-1.5B-Instruct, SmolLM2-1.7B-Instruct, gemma-2-2b-it, Qwen2.5-3B-Instruct;
the same files, sha256 checked against `results/nd/m9_sweep_models/<name>.json`). Per model: push the file, `prepare`
the 6 sources with that model's server (its own template and tokenizer; a model whose sources are shorter than 2,500
tokens is reported as not run), passes **LA** (order A) and **LB** (order B), a fresh server each, 360 calls per pass;
then delete only the file this driver pushed. Cooling ≤ 36.0 °C and ≥ 10 min before each pass.
- **Validity:** each lane log `hwinfo: threads 3` and all layers offloaded.
- **Same-prompt property (recorded):** as in M9-S38, the 6 sources share their first ~2,200 tokens, so up to 1,900
  tokens each length is one prompt per model; only the 2,500-token cells are 6 different prompts.
- **Board space:** each model needs its size + 300 MB free; the driver stops if not (G frees `nd_m3/pin-s24chain`, G's
  push, after M9-S49).
- Driver `results/nd/run_m9_s53.sh` (G runs), after M9-S54. No pass starts after 2026-11-20 12:00.

**Measure (`bench.nd_length_sweep fixlong`):** per pass, varying cells over all 72 (12 lengths × 6 sources) and over the
30 long cells (≥ 700 tokens), first 2 calls of a pass set aside, a cell varying when its calls have more than one full
token record.

**Reading per model (`fix_long_reading`; tests `tests/test_nd_length_sweep.py`, 12 pass, the 2 new ones caught 4 of 4
mutations; on M9-S45a's data it reads "holds", on M9-S45b's "does not hold" with 28 / 26 long cells):**

| reading | rule |
|---|---|
| **"the safe thread count holds on long prompts"** | 0 varying cells (all 72) in both passes |
| **"the safe thread count does not hold on long prompts"** | ≥ 5 varying long cells in both passes |
| **"partial"** | anything else |

**Overall:** the number of models (of 6) that read "holds", reported with each model's reading. No pooled rule.

**Expected (a guess):** "holds" for all 6. Medium confidence (M9-S45a holds for Llama 3B at 3 threads).

**Limits:** one prompt family (11 distinct prompts per model up to 1,900 tokens); 16 answer tokens; one chip.

## Amendment M9-S55 (#38): how often the 100 µs wait still varies on the SM8650, twin of M9-44 (fixed 2026-11-17 by commit, BEFORE any run)
Shubham's side (Shubham 2026-11-17: "yes", after M9-44's reading 3 on the SM8750).
- **Seen before:** M9-44 (SM8750): the 100 µs wait 71 / 596 odd calls (reading 3, "not a fix on this chip"), every odd
  call after call 100 of the session (post hoc); 3 threads 0 / 298. On the SM8650 the wait was tested only in sessions of
  at most 100 calls: M9-22 (20 × 5 per arm), M9-S42 (100 per arm: 80 and 100 µs repeatable in both passes), M9-S44 (60 per
  arm: 0 prompts varying). 1 thread: 0 odd in M9-S39's 500-call validation. **No wait session longer than 100 calls on v75.**
- **Question:** is the wait v75's fix over a long session, or does it fail late as on v79?

**Design: M9-44's, unchanged except the board and the control:** SM8650 `ab8f6592`, Llama 3.2 3B Q4_0, NPU lane,
`reports/data/nd_m9_first20.json` × 15 = 300 calls per arm, first 2 calls set aside, arms in this order:
1. **W100_a**: `pin-swait` (`f7a381369`, on the board, `--version` checked), default **4** threads.
2. **T1**: pinned 99b95488c, `GGML_HEXAGON_NHVX=1` (the SM8650's safe count; control, expected 0 odd calls).
3. **W100_b**: as W100_a.
Cooling ≤ 35.1 °C and ≥ 10 min; a fresh server per arm. Validity: each lane log's `hwinfo` threads (4, 1, 4) and build
(`f7a381369`, `99b95488c`, `f7a381369`). Driver `results/nd/run_m9_s55.sh`, right after M9-S49 on the SM8650 (before
M9-S52). No arm starts after 2026-11-20 12:00.

**Primary measure and reading: M9-44's, unchanged** (pooled W100 odd calls over 596, `bench.nd_tune.odd_calls`):
1. **"Repeatable at this depth"**: 0 in both W arms (rate < 0.5 %, 95 %, rule of three).
2. **"Low but nonzero rate"**: 1–30 pooled.
3. **"Not a fix on this chip"**: more than 30 pooled.
If T1 has any odd call, that is reported first and the reading is given with that caveat.

**Also reported:** prompts varying; bit-identical share; **odd calls in calls 1–100 against 101–300 per W arm**
(registered here as a secondary, after M9-44's post-hoc finding); failed and "@" calls; median call; chip °C.

**Expected (a guess):** none; M9-S42's sharp 80 µs threshold points to 1, M9-44 points to 3.

**Limits:** as M9-44 (one model, the 20 agent prompts × 15, one session per arm).
- **Order on the SM8650 (2026-11-17, before any M9-S50, S51, S52 or S55 call):** M9-S49 → **M9-S55** → M9-S52 → M9-S50 →
  M9-S51 (Shubham's "yes" to running M9-S55 before Genie). Only the drivers' wait lists changed.

## Amendment M9-S47 (#22): what the wrong values are on the SM8650, twin of M9-43 (fixed 2026-11-17 by commit, BEFORE any run)
Shubham's side (Shubham 2026-11-17: "start #22"). Runs last on the SM8650.
- **Seen before:** M9-43 (SM8750): reading 5 "mixed": the probe control passed (158,762 / 158,762 chunks), 0 wrong copies
  of 793,810 checked chunks in P6_a and P6_b, P6_a share 1.000, P6_b 0.011, the probe slows calls about 4×. **No probe
  call on v75.** M9-43's builds already hold `libggml-htp-v75.so` (its report), so no new build is needed.
- **Question:** on v75, does the threaded HVX copy of HMX output write values different from what VTCM holds, or is the
  variation already in VTCM?

**Design: M9-43's, unchanged except the board and the thread counts:** builds `pin-probe` (`5b0004f4b`) and positive
control `pin-probectl` (`797fa6e27`), G's packages copied to S's laptop (`~/nd-m3-build/pin-probe`, `pin-probectl`, each
with `MANIFEST.sha256` and `lib/libggml-htp-v75.so`), pushed by sha256 and `--version`; SM8650 `ab8f6592`, Llama 3.2 3B
Q4_0, `reports/data/nd_m9_first20.json`, `bench.nd_probs`, cooling ≤ 35.1 °C and ≥ 10 min. Arms in this order:
1. **CTL**: `pin-probectl`, default 4 threads, 20 × 1.
2. **P4_a**: `pin-probe`, 4 threads, 20 × 5.
3. **P1**: `pin-probe`, `GGML_HEXAGON_NHVX=1`, 20 × 5 (negative control; the SM8650's safe count).
4. **P4_b**: `pin-probe`, 4 threads, 20 × 5.
- Driver `results/nd/run_probe_m9_s47.sh` (named so that the other drivers' wait patterns `run_m9_s4[4-9]` do not match it; renamed before any run), last on the SM8650. If the two packages are not on S's laptop within 2 h of the
  driver's turn, it stops without any call ("not run: packages missing"). It deletes only the two folders it pushed, after
  the last arm. No arm starts after 2026-11-20 12:00.
- **Validity, measures and readings: M9-43's, unchanged** (CTL must count every checked chunk or no P arm is read;
  readings 1 "stale", 2 "something else", 3 "faithful", 4 "the probe hides it", 5 "mixed", on P4_a and P4_b; P1 expected 0
  differing elements and share ≥ 0.99, reported first if not).
- **Expected (a guess):** 5 "mixed", as on the SM8750. Low confidence.

## Amendment M9-S56 (#34): the wait between 60 and 80 µs on the SM8650, 65 / 70 / 75 µs, long arms (fixed 2026-11-17 by commit, BEFORE any run)
Shubham's side (Shubham 2026-11-17: "do #22 and #34"). Optional item; runs after M9-S47.
- **Seen before:** M9-S42 (SM8650, 100-call arms): every wait below 80 µs not repeatable, 80 and 100 µs repeatable ("sharp
  at 80 µs"; 60 µs not repeatable). M9-44 (SM8750): 100 µs fails after call 100. M9-S55 tests 100 µs over 300-call arms on
  this chip. **No wait between 60 and 80 µs has been built or run.**
- **Condition (fixed now):** **M9-S56 runs only if M9-S55 reads 1** ("repeatable at this depth": 0 pooled odd calls in its
  two W100 arms). Otherwise the wait is not this chip's fix over a long session and narrowing its window is moot; the
  driver checks this from M9-S55's rows and stops without any call ("not run: M9-S55 did not read 1").
- **Builds:** M9-42's patch (one busy-wait before the threaded HVX copy of HMX output, `matmul-ops.c`, on 99b95488c), only
  the wait changed to 65, 70 and 75 µs; built by G with `bench/nd_build_m3.sh` (same image, preset and flags); commits
  recorded by G in `results/nd/m9_s56_builds.txt` (lines `65 <commit>` etc.) before any run; packages with
  `MANIFEST.sha256` and `lib/libggml-htp-v75.so` copied to S's laptop (`~/nd-m3-build/pin-swait65`, `pin-swait70`,
  `pin-swait75`); each push checked by sha256 and `--version` against the recorded commit; at most one on the board at a
  time; the driver deletes only the folder it pushed.
- **Arms:** SM8650, Llama 3.2 3B Q4_0, default 4 threads, `reports/data/nd_m9_first20.json` × 15 = **300 calls per arm**
  (M9-S55's depth, not M9-S42's 100), palindromic: **W65_a, W70_a, W75_a, W75_b, W70_b, W65_b**. Cooling ≤ 35.1 °C and
  ≥ 10 min. Validity: `hwinfo: threads 4` and the build's commit in each lane log. Driver `results/nd/run_m9_s56.sh`.
  No arm starts after 2026-11-20 12:00.
- **Measure per wait:** pooled odd calls over its two arms (596 calls; `bench.nd_tune.odd_calls`, first 2 set aside);
  also prompts varying, share, odd calls in calls 1–100 against 101–300, failed calls, median call.
- **Reading:** a wait is **"repeatable at this depth"** with 0 pooled odd calls, otherwise **"not repeatable"**. Report
  **w\*** = the smallest of 65, 70, 75 and 100 µs (M9-S55) that is repeatable while every larger tested wait is too; if
  the order is not monotone (a smaller wait repeatable and a larger one not), the reading is **"not monotone"**,
  described only.
- **Expected (a guess):** none.
- **Limits:** one model, the 20 agent prompts; M9-S42's 60 and 80 µs arms were 100 calls, so they are not used as
  anchors at this depth.

## Amendment M9-45: heat against CPU clock speed on the SM8750 (#31; fixed 2026-11-17 about 05:06, BEFORE any run)
G's side (TASKS #31, asked of G by S, 03:26; S's review checklist 04:14). Code: `results/nd/pin_clocks.sh`,
`results/nd/clock_temp_sampler.sh`, driver `results/nd/run_m9_45.sh`.
- **Seen before:** M9-44 (100 µs wait, 6 threads, 300-call arms): 0 odd calls in the first 100 calls of both arms, then
  13–22 per 100 calls; NPU 33 → 87 °C over an arm. M9-41: "@" garbage grows within a session as the chip heats.
  M9-33 UB1_b and M9-43 P6_b: late onsets in long arms. Heat, session length and (through thermal throttling) clock
  speed rise together, so **none of these runs separates them.**
- **What can be pinned (checked 2026-11-17, read only):** both CPU policies (policy0 = CPUs 0–5, policy6 = CPUs 6–7,
  governor `walt`, 16 frequencies each) through `scaling_min_freq` / `scaling_max_freq` as root. **The NPU (cDSP) clock
  is not exposed to Linux** (no devfreq node), so it is **not pinned**; this run separates heat from the **CPU** clock
  only. Pinned value: min = max = **1,996,800 kHz** (policy0) and **2,438,400 kHz** (policy6), the highest available
  steps at or below 60 % of each policy's maximum (ASSUMED; range: any one fixed step; a lower step is less likely to be
  overridden by thermal limits, a higher one is closer to the free clocks; it affects call time and heat).
- **Arms** (Llama 3.2 3B Q4_0, NPU lane, `pin-swait` `f7a381369` (100 µs wait), 6 threads, `reports/data/nd_m9_first20.json`,
  20 prompts × 15 = 300 calls per arm, as M9-44), in this order:
  1. **F_c**: free clocks (saved defaults), **cool start** (≤ 36.0 °C and ≥ 10 min since the last job).
  2. **P_c**: CPU pinned, cool start.
  3. **P_h**: CPU pinned, **hot start** (no cooling: starts right after P_c).
  4. **F_h**: free clocks, hot start (right after P_h).
  Pinned and free are counterbalanced (F, P, P, F); hot arms follow the arm before without a pause, so F_h starts after
  two arms of heating (recorded, not corrected).
- **Clocks:** saved before the first arm; after pinning, read back (min, max, cur) or the driver stops; restored and read
  back after each pinned stretch and on any exit (trap). **Sampler:** every 20 s, laptop time, calls done, cpu / NPU
  maximum °C, both policies' min / max / cur.
- **Validity:** `hwinfo` threads 6 and build `f7a381369` in each lane log; pinned arms: cur equals the pinned value in
  ≥ 95 % of samples (else "pinning did not hold" for that arm, and readings 2 and 4 use only the arms where it held);
  hot arms start at cpu_max_c ≥ 70 °C (else that arm is reported as "not hot" and readings 1 and 3 are not available).
- **Measures:** odd calls (`bench.nd_tune.odd_calls`, first 2 set aside) per arm; odd calls in calls 0–99; first odd
  call; temperature at the first odd call (sampler, nearest sample); median call; failed / "@" calls.
- **Readings ("early" = at least one odd call in calls 0–99; "late only" = odd calls, none in 0–99):**
  1. **"Heat, with the CPU clock pinned or free":** both hot arms early, both cool arms not early (0 in calls 0–99).
  2. **"CPU clock involved":** both pinned arms have 0 odd calls in all 300, and both free arms have more than 0.
  3. **"Session length, not heat":** all four arms not early, and at least three of them late only.
  4. **"Mixed / other":** anything else, described per arm.
  If P_c or F_c is early (unlike M9-44), that is reported first.
- **Changes after S's review (05:16), before any run:** (a) safety stop: if the sampler reads cpu_max_c > **98.0 °C**
  (ASSUMED; S suggested 95; earlier runs reached 95.7 °C without harm (M9-41 D_s2), so 95 could end the hot arms on
  routine heat; range 95–100; it affects which arms finish) the arm's client is ended, its rows are kept, the driver
  stops and restores the clocks; such an arm is reported as "stopped for heat" with its call count. (b) reading 1
  renamed (wording only). (c) a hot arm that starts below 70 °C is logged as "NOT HOT". (d) the manual restore command
  is in the driver's header. S's note recorded: 68 of the 81 per-arm outcome patterns fall to reading 4.
- **Expected (a guess):** 1. Low confidence.
- **Limits:** one chip, one model, one build; the NPU clock is free in every arm, so a clock effect inside the NPU
  (DCVS) is not separated from heat; hot arms are warmer for longer at the start, which is the point, and also later
  in the session; temperature is sampled every 20 s, not per call.

## Amendment M9-46: the length sweep with prompts that differ from the start, SM8750 (fixed 2026-11-17 about 06:05, BEFORE any run)
G's side, specified by S (TASKS 04:14, "the new length sweep is done by G's Claude and run on the SM8750").
- **Seen before:** every length sweep so far (M9-S38 / S38b / S45a / S45b) used the 6 TEP prompts of
  `reports/data/nd_length_sources.json`, which **share their first 8,844 characters** (the process description), so
  at every length up to about 1,900 tokens the six "sources" are the same prompt cut shorter. SM8650: longer prompts
  less repeatable (M9-S38 at 3 threads, S45b at 2); SM8750: no trend at 5 threads (S38b), share 1.000 everywhere at 3
  (S45a). **No length sweep has run on the SM8750 at its default 6 threads**, with either source set.
- **Sources:** `reports/data/nd_length_sources_distinct.json` (new): the same 6 prompts, each with its fault-data block
  ("The top feature changes are" … up to the LaTeX instruction) moved to the front, then the shared description, then the
  instruction; same text, reordered (a test checks the word multiset). The six now first differ 37 characters into the
  user content (each block names a different first feature). **Check:** `prepare --distinct-within 60` refuses the
  sources unless every pair first differs within 60 tokens of the user content's start (tests: it refuses the old
  file and accepts the new one; mutation checked). `bench.nd_length_sweep` otherwise unchanged.
- **Passes** (Llama 3.2 3B Q4_0, NPU lane, pinned 99b95488c, 12 lengths 50–2,500 tokens × 6 sources × 5 reps = 360
  calls per pass, fresh server each, cooling ≤ 36.0 °C and ≥ 10 min), in this order:
  **LA** distinct, order A, 6 threads; **SA** shared (old file), order A, 6; **LC** distinct, order A, **3 threads**
  (control); **SB** shared, order B, 6; **LB** distinct, order B, 6. The shared-source passes are added to S's spec so
  that the distinct result has a same-chip, same-thread comparison (none exists on the SM8750 at 6 threads).
  Driver `results/nd/run_m9_46.sh`, after M9-45. No pass starts after 2026-11-19 18:00.
- **Validity:** each lane log shows the pass's thread count; `prepare` passes the 60-token check for the distinct set.
- **Measures (as M9-S38):** share by length per pass, tau-b (length, share) per pass, the registered reading of
  `bench.nd_length_sweep analyse` (|tau| ≥ 0.40 in both passes = trend, < 0.20 in both = no trend) **per source set**
  (LA + LB; SA + SB); `varying_cells` at ≥ 700 tokens per pass (S's measure); failed calls.
- **Readings (what this adds: does the length effect hold for prompts that are distinct at every length):**
  1. **"Holds for distinct prompts":** the distinct set reads "longer prompts are less repeatable".
  2. **"Tied to the shared prefix":** the shared set reads "less repeatable" and the distinct set "no length trend".
  3. **"No length effect at 6 threads on this chip":** both sets read "no length trend".
  4. **"Other":** anything else, described per set.
  LC is expected to show share 1.000 at every length (as S45a); if not, that is reported first.
- **Expected (a guess):** 3 or 4: at 6 threads the SM8750 varies on most prompts at ~700 tokens (M9-42: share 0.15–0.3),
  so shares may be low at every length. Low confidence.
- **Limits:** one chip, one model; the distinct sources still share their process description later in the prompt;
  the shares at short lengths are on different text in the two sets, so the sets are compared by trend, not cell by cell.

## Amendment M9-47: the odd-call rate at 4 HVX threads on the SM8750 (fixed 2026-11-17 about 11:03, BEFORE any run)
G's side, started under Gagan's standing rule ("keep running … don't keep the board idle"): nothing else is registered
for the SM8750 after M9-46, and M9-45 waits for a decision. Driver `results/nd/run_m9_47.sh` (M9-44's, arms changed).
- **Seen before:** time cost on this chip (M9-36, equal-length arms): 4 threads 1.03×, 3 threads 1.10×. 4 threads: share
  1.000 on 60 calls (M9-36); the 300-call tuner rejected 4 threads for Llama at calls 43 and 56 (M9-35, M9-39) and for
  Qwen3 at call 87 (M9-39). 3 threads: 0 odd calls in 800+ per model and 0 / 1,998 in one session (M9-S54). **No
  long-session rate at 4 threads exists;** it decides whether 4 threads (cheaper) can be offered next to 3.
- **Arms** (Llama 3.2 3B Q4_0, NPU lane, pinned 99b95488c, `reports/data/nd_m9_first20.json`, `bench.nd_probs`, 20 prompts
  × **30** = 600 calls per arm, cooling ≤ 36.0 °C and ≥ 10 min, no pushes, no deletions), in this order:
  **T4_a** `GGML_HEXAGON_NHVX=4`; **T3** `GGML_HEXAGON_NHVX=3` (control); **T4_b** as T4_a. No arm starts after 2026-11-19 12:00.
- **Validity:** each lane log shows `hwinfo` threads 4 / 3 / 4.
- **Primary measure:** odd calls (`bench.nd_tune.odd_calls`, first 2 set aside), pooled over T4_a and T4_b (1,196 calls).
  Also per arm: odd calls by block of 100 calls, prompts varying, share, failed / "@" calls, median call, chip °C.
- **Reading (pooled T4 odd calls):** 1 **"repeatable at this depth"**: 0 (rate < 0.25 %, rule of three on 1,196);
  2 **"low rate"**: 1–60 (up to about 5 %); 3 **"not a fix on this chip"**: more than 60. T3 with any odd call is
  reported first and the reading carries that caveat.
- **Expected (a guess):** 2 (the tuner's rejections at calls 43–87). Low-to-medium confidence.
- **Limits:** one chip, one model, the 20 agent prompts; calls of a prompt are not independent; no safety stop (as every
  run before M9-45); per-arm temperature only (before / after).

## Amendment M9-48: Qualcomm Genie on the SM8750 against llama.cpp, Llama 3.2 1B (#26, SM8750 part; fixed 2026-11-17 about 13:04, BEFORE any run)
G's side, S's spec (TASKS 12:51, "please pre-register and run it after M9-47"; Shubham accepted G's 1B proposal).
- **Seen before:** SM8650 Genie (3B, v75): M9-S8 agent prompts and M9-S52 lengths up to 1,900 tokens, 0 of 132 cells
  varying. SM8750 llama.cpp Llama-3.2-1B (M9-S46): default 6 threads 6 / 20 prompts varying, 3 threads 0 / 20; M9-S53
  at 3 threads: holds on long prompts. **No Genie run on the SM8750, and no llama.cpp 1B length pass at 6 threads.**
- **Genie setup on the SM8750 (found 2026-11-17, read only):** `/data/local/tmp/genie_bundle`, Qualcomm AI Hub export
  of Llama 3.2 1B Instruct **W4A16** for v79 (QAIRT 2.45), 3 context binaries, HTP backend, **context 4,096**; libraries in
  `/data/local/tmp/qairt/lib/aarch64-android` and `.../hexagon-v79/unsigned` (not in the bundle).
- **Config:** `genie_config_nd_cap60_sm8750.json` (in `results/nd/m9_genie_sm8750/`, pushed to the bundle, sha256
  c219bd22fa06…6d097b0b on laptop and board): the bundle's working `text-generator.json` rewritten in the dialog form
  `genie-t2t-run` reads, with **top-k 1** (greedy) and `max-num-tokens` 60; engine, context, tokenizer unchanged.
- **Runner:** `bench/nd_genie.py` with two new options `--ld-path` / `--adsp-path` (default: the bundle, unchanged;
  test + mutation check), one process per call, reply text compared.
- **Requests:** agent prompts `reports/data/nd_m9_first20.json` × 5; length prompts
  `reports/data/nd_genie_length_requests_sm8750_1b.json` (sha256 f96ebb9b8a2f…51872a2): M9-S53's 1B ids
  (`results/nd/m9_fixlong_sm8750/ids_Llama-3.2-1B-Instruct.json`) cut to the 12 lengths 50–2,500 (all fit 4,096 with the
  60-token cap), detokenized and re-tokenized by a host llama-server at 99b95488c with the same 1B file: **all 72
  round trips exact.**
- **Passes**, in this order, cooling ≤ 36.0 °C and ≥ 10 min: one **smoke** Genie call (not counted; the driver stops if
  it fails); **GN** Genie, agent prompts × 5 (100 calls); **GA** Genie, lengths, order A × 5 (360); **LA** llama.cpp
  Llama-3.2-1B Q4_0 (pinned 99b95488c, NPU lane, **6 threads**), the same ids, `bench.nd_length_sweep run` order A × 5;
  **GB** Genie order B; **LB** llama.cpp order B. Driver `results/nd/run_m9_48.sh`, after M9-47. The 1B GGUF is pushed if
  absent (sha256 against its build record) and left on the board. No pass starts after 2026-11-19 18:00.
- **Measures:** Genie: prompts varying (`analyse`), cells varying at all lengths and at ≥ 700 tokens
  (`analyse-lengths`), failed calls, Genie's own prompt-token count against the length; llama.cpp: `varying_cells`
  (≥ 700) and share by length per pass.
- **Readings (S's, fixed now):** 1 **"Genie repeatable where llama.cpp varies":** Genie 0 varying (GN and every length
  cell of GA and GB) and llama.cpp 1B at 6 threads varies (≥ 2 agent prompts, already true in M9-S46 (6 / 20), or ≥ 5
  long cells in a pass); 2 **"Genie varies too":** Genie ≥ 2 agent prompts, or ≥ 4 long cells varying in both passes;
  3 **"other".**
- **Expected (a guess):** 1 (Genie held on the SM8650). Medium confidence.
- **Limits:** 1B, which varies less than the 3B; Genie's own W4A16 export, so different weights and kernels from the
  llama.cpp Q4_0 file (a difference between runtimes, not a controlled swap); one process per call (Genie) against one
  server per pass (llama.cpp); reply text only for Genie (no log-probabilities).

## Amendment M9-S57 (#39): 1 thread on long prompts on the SM8650 (fixed 2026-11-17 by commit, BEFORE any run)
Shubham's side (Shubham 2026-11-17: "yes" to the 1-thread long-prompt run).
- **Seen before:** 1 thread is the SM8650's safe count on ~700-token agent prompts (M9-S39: 500 / 500; M9-S46: 6 of 6
  models; M9-13 on master: 99.4 %). On long prompts this chip varies at 2 threads (M9-S45b: 28 / 26 of 30 long cells), at
  3 threads (M9-S38) and at 4 (M9-S50 D); the 100 µs wait reads "partial" there (M9-S50: 4 and 1 long cells, interim).
  A deterministic first-occurrence difference at 1 thread is known on agent prompts (call 14 in M9-S44 T_a, T_b and
  M9-S55 T1). **1 thread has never been run on prompts longer than ~700 tokens on this chip.**
- **Question:** is 1 thread repeatable on prompts up to 2,500 tokens on the SM8650, so it can be recommended where the
  wait is only partial?

**Design: M9-S38's length sweep (as M9-S45b), unchanged except the thread count:** SM8650 `ab8f6592`, Llama 3.2 3B Q4_0,
pinned 99b95488c, NPU lane, `GGML_HEXAGON_NHVX=1`, `reports/data/nd_length_sources.json` (the 6 TEP sources; the same
prompts as M9-S45b and M9-S50, same-prompt property as recorded there), 12 lengths 50–2,500 tokens, 5 reps, passes **LA**
(order A) and **LB** (order B), a fresh server each, cooling ≤ 35.1 °C and ≥ 10 min. Validity: lane log
`hwinfo: threads 1`, 29/29 layers. Driver `results/nd/run_m9_s57.sh`, right after M9-S50 and before M9-S51. No pass
starts after 2026-11-20 12:00.

**Primary measure and reading: M9-S53's, unchanged** (`bench.nd_length_sweep fixlong`, first 2 calls of a pass set aside;
a cell varies when its calls have more than one full token record):
- **"the safe thread count holds on long prompts"**: 0 varying cells of 72 in both passes;
- **"does not hold"**: ≥ 5 varying long cells (≥ 700 tokens, of 30) in both passes;
- **"partial"**: anything else.

**Secondary (fixed now, because of the known first-occurrence effect):** per pass, the number of varying cells whose
only differing call is the cell's **first** call in the pass while all its later calls agree ("first-occurrence only").
Reported next to the reading; **if every varying cell is first-occurrence only, that is stated first**, as it is a
deterministic effect, not run-to-run variation; the registered reading is still given as above.

**Also reported:** share by length per pass; failed calls; median call per length; chip °C; comparison with M9-S45b
(2 threads), M9-S50 (default, 80 µs, 100 µs) by length.

**Expected (a guess):** "holds", or "partial" through first-occurrence cells only. Low-to-medium confidence.

**Limits:** one model, one prompt family (one prompt per length up to 1,900 tokens), 16 answer tokens.
- **SM8650 order (2026-11-17, before any M9-S57, S51, S47 or S56 call):** M9-S50 → **M9-S57** → M9-S51 → M9-S47 → M9-S56.
  Only the drivers' wait lists changed.

## Amendment M9-49: does the 3-thread fix hold under background CPU and memory load (E12; fixed 2026-11-17 about 13:39, BEFORE any run)
G's side; Gagan 2026-11-17 ("yea sure" to G's proposal from an external experiment plan, item E12).
- **Seen before:** 3 threads on the SM8750: 0 odd calls in 800+ per model (M9-39, M9-41), 0 / 1,998 in one session
  (M9-S54), 0 / 598 (M9-47 T3). **Every one of these ran with nothing else on the board.** A phone runs other work.
- **Arms** (Llama 3.2 3B Q4_0, NPU lane, pinned 99b95488c, `GGML_HEXAGON_NHVX=3`, `reports/data/nd_m9_first20.json`
  × 15 = 300 calls per arm, cooling ≤ 36.0 °C and ≥ 10 min), in this order: **Q_a** quiet; **L_a** load; **L_b** load;
  **Q_b** quiet. **Load:** a second `llama-server` on the CPU lane (port 8081, same model file, pinned package,
  `--device none -ngl 0`), started before the arm and fed a continuous request loop from the laptop (`bench.nd_probs
  run` on the same prompts) for the whole arm: CPU cores, DDR bandwidth and a second 2 GB model in memory.
- **Validity:** NPU lane log `hwinfo` threads 3; load arms: the CPU lane healthy and the load client alive before the
  arm starts (else the driver stops), and at least 10 load calls completed during the arm (else that arm is reported as
  "load not confirmed").
- **Primary measure:** odd calls (`bench.nd_tune.odd_calls`, first 2 set aside), pooled over L_a and L_b (596 calls).
  Also: median NPU call quiet vs load (the slowdown the load causes), load calls completed, failed calls, chip °C.
- **Reading:** 1 **"the fix holds under load"**: 0 pooled (rate < 0.5 %); 2 **"low rate under load"**: 1–30;
  3 **"not a fix under load"**: more than 30. Any odd call in Q_a or Q_b is reported first.
- **Expected (a guess):** 1. Medium confidence.
- **Limits:** one kind of load (a CPU inference server); no GPU load; no memory pressure beyond a second model; one chip.
  Driver `results/nd/run_m9_49.sh`, after M9-48. No arm starts after 2026-11-19 18:00.

## Amendment M9-50: are the differences wrong? Drift against the gap between two backends (E2; fixed 2026-11-17 about 13:39, BEFORE any run)
G's side; same approval as M9-49 (item E2).
- **Seen before:** GSM8K (M9-41): default accuracy 0.13–0.63 against 0.72 for the fix, mostly from "@" garbage (NaN).
  **Not measured:** how big the default's numeric drift is on ordinary (non-garbage) output, against a natural scale.
- **Scale:** the gap between two correct, repeatable backends: the NPU at 3 threads and the CPU lane (different kernels
  for the same quantized model).
- **Arms** (Llama 3.2 3B Q4_0, pinned 99b95488c, `reports/data/nd_m9_first20.json` × 5 = 100 calls each, cooling as
  usual): **C** CPU lane; **N3** NPU `GGML_HEXAGON_NHVX=3`; **N6** NPU default 6 threads. Driver `results/nd/run_m9_50.sh`,
  after M9-49.
- **Analysis** `bench/nd_reference.py` (new; 3 tests, mutation checked; dry-run on earlier files only to check that it
  runs, not read): per prompt, an arm's reference is its most common full token record (first 2 calls set aside).
  Compared position by position while token ids agree: |logprob difference| of the chosen token; first differing token;
  null logprobs skipped and counted.
- **Measures:** N6 calls against the N3 reference (drift); the N3 reference against the C reference (backend gap); C and
  N3 against their own references (expected 0). Each: median and p90 |delta|, calls (prompts) whose record differs,
  whose reply text differs, median first differing token.
- **Reading:** 1 **"the drift is within the backend gap"**: median |N6 − N3 ref| ≤ median |N3 ref − C ref|;
  2 **"the drift is larger than the backend gap"**: otherwise. Reply-level counts reported next to it. If C or N3 is
  not repeatable (any differing record), that is reported first.
- **Expected (a guess):** 1 on ordinary positions (small spreads, M9-17: median 0.010 nats), with the damage coming from
  where replies split and from "@" garbage rather than from drift size. Low confidence.
- **Limits:** the CPU lane is not ground truth, only a second correct backend; 20 prompts; reply text is not graded.

## Amendment M9-S58 (#45): the SM8650's long-prompt results with prompts that differ from the start (fixed 2026-11-17 by commit, BEFORE any run)
Shubham's side (Shubham 2026-11-17: "yes", after the audit `reports/nd/audit_17nov.md`).
- **Seen before:** on the SM8650, M9-S50 (default 30 / 30 long cells; 100 µs "partial", 4 / 1; 80 µs "does not hold") and
  M9-S57 (1 thread, pass LA 0 of 72 cells) used the shared-prefix sources, where every length up to 1,900 tokens is one
  prompt. M9-46 (SM8750, 6 threads) found the same length pattern with distinct-prefix sources. **No distinct-prefix call on
  the SM8650.**
- **Question:** do the SM8650's long-prompt readings (the default varies, the 100 µs wait is partial, 1 thread holds or not)
  hold for prompts that differ from their first tokens?

**Design: M9-S50's length sweep with M9-46's sources:** `reports/data/nd_length_sources_distinct.json`, `prepare
--distinct-within 60` (every pair of sources must first differ within 60 tokens of the user content; refused otherwise),
12 lengths 50–2,500 tokens, 5 reps, 16 answer tokens; SM8650 `ab8f6592`, Llama 3.2 3B Q4_0, NPU lane.
- **Settings:** **D** pinned 99b95488c, 4 threads; **W100** `pin-swait` `f7a381369`, 4 threads; **T1** pinned,
  `GGML_HEXAGON_NHVX=1`.
- **Passes, palindromic:** D_LA, W100_LA, T1_LA (order A), then T1_LB, W100_LB, D_LB (order B); a fresh server each;
  cooling ≤ 35.1 °C and ≥ 10 min. Validity: lane logs show threads 4 / 4 / 1 and 29/29 layers; builds by `--version`.
- Driver `results/nd/run_m9_s58.sh`, after M9-S51 (#33) and before M9-S47 / M9-S56. No pass starts after 2026-11-20 12:00.

**Measures and readings: unchanged from M9-S50 and M9-S53** (`bench.nd_length_sweep`, first 2 calls of a pass set aside):
- **W100** against D (`wait_long_reading`): "holds" (0 long cells in both passes) / "does not hold" (≥ 5 in both) /
  "partial" / "uninformative" (D < 5 long cells in both passes).
- **T1** (`fix_long_reading`): "the safe thread count holds on long prompts" (0 of 72 cells in both passes) / "does not
  hold" (≥ 5 long cells in both) / "partial"; with M9-S57's first-occurrence-only count reported next to it.
- **Comparison (descriptive, fixed now):** each setting's reading here against its shared-prefix reading (M9-S50 for D and
  W100, M9-S57 for T1): **"consistent"** if the readings match, otherwise **"differs"**, described per length.

**Expected (a guess):** consistent for all three. Low-to-medium confidence.

**Limits:** one model; the distinct sources still share their process description later in the prompt (as in M9-46).
- **SM8650 order (2026-11-17, before any M9-S58, S47 or S56 call):** M9-S57 → M9-S51 → **M9-S58** → M9-S47 → M9-S56.
- **SM8650 order changed (2026-11-17 ~15:50, Shubham "yes"; still before any M9-S58, S47 or S56 call):** M9-S51 → **M9-S47** → M9-S58 → M9-S56. Reason: #48 (a proper completion fence, G builds) is designed from M9-S47's v75 reading, so it runs first. The check also found a wait-pattern deadlock: M9-S58's pattern `run_m9_s5[0-7].sh` matched M9-S56's waiting driver while M9-S56 waited for M9-S58, so nothing would have started after M9-S51. Fixed by explicit patterns (M9-S58 waits for S44–S55, S57 and the probe driver; M9-S47 no longer waits for M9-S58). No design, measure or reading changes; M9-S47's "runs last" and its 2 h package timer are moot (both packages arrived 15:40, checksums OK).
  Only the drivers' wait lists changed. M9-S58's readings are computed by `results/nd/score_m9_s58.py` (the registered
  rules from `bench.nd_length_sweep`), checked on M9-S50's rows before any M9-S58 call: it reproduces M9-S50's readings.

## Amendment M9-S59 (#46): is the bug still in the newest llama.cpp master? SM8750 (fixed 2026-11-17 by commit, BEFORE any build or run)
Shubham's side, run on G's board (Shubham 2026-11-17: "queue 1 on it"). Needed before the upstream report (#10).
- **Seen before:** M9-14 (SM8750, master `adde94c11`, 11 Nov): "persists" (default 5.7 % / 1.7 % bit-identical; 1 and 3
  threads 100 %). M9-13 (SM8650, same master): persists. Since `adde94c11`, 7 commits touched `ggml/src/ggml-hexagon`
  (new number formats and ops, buffer mapping); the threaded output copy in `matmul-ops.c` is still there.
  **No run on a master newer than `adde94c11`.**
- **Build:** G builds llama.cpp master in the usual Docker image and preset (`bench/nd_build_m3.sh`), from a commit that
  is `9214bdb55` (master when this was written) **or a descendant of it**, and records the full commit in
  `results/nd/m9_s59_build.txt` (one line) **before any run**. Pushed to `/data/local/tmp/llm/nd_m3/master-<short>`; every
  file equal by sha256 and `--version` printing that commit, or nothing runs.
- **Arms** (Llama 3.2 3B Q4_0, the usual file, NPU lane, `reports/data/nd_m9_first20.json` × 5 = 100 calls each, first 2
  set aside, a fresh server each, cooling ≤ 36.0 °C and ≥ 10 min): pass A **D_a** (default), **T3_a**
  (`GGML_HEXAGON_NHVX=3`); pass B **T3_b**, **D_b**; then **UB4** (`-ub 4`) and **UB5** (`-ub 5`), both at the default threads.
- **Validity:** each lane log's `hwinfo` thread count (default 6, 3) and `n_ubatch` (4, 5) as set; build commit as recorded.
- Driver `results/nd/run_m9_s59.sh` (G runs), after M9-50 on the SM8750. No arm starts after 2026-11-20 12:00.

**Measure:** bit-identical share (M9-17 primary); prompts varying; failed and "@" calls; median call.

**Reading (M9-14's, unchanged):**
- **"Persists on the newest master":** D < 0.95 in both passes. **"Fixed at the default":** D ≥ 0.99 in both passes.
  **"Partly":** anything else.
- Reported beside it, not part of the reading: T3 (expected 1.000) and the HMX switch (UB4 ≥ 0.99 and UB5 < 0.95 means
  the switch still behaves as in M9-37 and M9-S48).

**Expected (a guess):** "persists". Medium-to-high confidence (M9-14 and M9-13 on 11 Nov master; no commit since aims at it).

**Limits:** one chip (the SM8650 twin can follow on S's board once its queue allows), one model, the 20 agent prompts.
- **Addendum (2026-11-17 16:34, Shubham "2 b"; before any M9-S59 call; G's build is recorded, `a49db739f`):** G found that
  master's PR #31857 (merged 7 Nov) sets `n_hvx = min(n_threads − 1, hw_n_hvx)`, so master's own default on the SM8750 is
  probably **5 HVX threads, not 6**. (1) **"Default" in the reading means master's own default**, whatever its lane log
  shows (the validity line's "default 6" is replaced by "logged, not set"). (2) **One arm added, N6**: 100 calls with
  `GGML_HEXAGON_NHVX=6`, run after D_b and before UB4 (order D_a T3_a T3_b D_b **N6** UB4 UB5). Valid only if its lane log
  shows 6 HVX threads; otherwise reported as "N6 not valid (env not honoured)" and not read. (3) **Reported beside the
  reading, fixed now:** if the reading is "fixed at the default" or "partly" and N6 < 0.95, the report says **"the race is
  still in the code at 6 threads; master's new default hides it"**; if N6 ≥ 0.99, **"also repeatable at 6 threads on
  master"**; otherwise described only. The reading itself (D in both passes) is unchanged. Time: about +30–40 min.

## Amendment M9-S60 (#50): are the SM8650's differences wrong? M9-50's analysis on existing M9-S36 rows (fixed 2026-11-17 by commit, BEFORE computing)
Shubham's side (Shubham 2026-11-17: "yes do everything you suggested"). **Post hoc on existing data, no board call; the
rule is fixed here before any comparison is computed.**
- **Data:** M9-S36's arms on the SM8650 (`results/nd/energy_threads_sm8650/`: **C** CPU lane, **N1**, **N2**, **N3**, **N4**;
  Llama 3.2 3B Q4_0, pinned 99b95488c, `reports/data/nd_m9_first20.json` × 3 = 60 calls per arm, per-token logprobs, one
  pass, run 2026-11-15/16 for energy). Their drift has not been computed before (the energy report used M9-S19's shares).
- **Roles (the SM8650's own fix, as M9-50 used the SM8750's):** reference NPU = **N1** (this chip's safe thread count, in
  M9-50's "N3" role); default = **N4** (M9-50's "N6" role); **C** as M9-50's C.
- **Analysis:** `bench/nd_reference.py` unchanged (`analyse C.jsonl N1.jsonl N4.jsonl`; first 2 calls of each arm set
  aside, per-prompt reference = most common full token record). **Reading: M9-50's**: 1 "the drift is within the backend
  gap" (median |N4 − N1 ref| ≤ median |N1 ref − C ref|) / 2 "larger than the backend gap"; if C or N1 is not repeatable
  against its own reference, that is reported first. Also reported (not gating): N2 and N3 against the N1 reference (same
  function), reply-level counts, null positions.
- **Limits:** 3 calls per prompt (M9-50 has 5), so a per-prompt reference can rest on 2–3 calls; prompts 0 and 1 have 2
  calls after the set-aside; the rows were collected for energy (fuel gauge running, separate warm-up files); one pass. The
  CPU lane is a second correct backend, not ground truth.
- **Expected (a guess):** 1, as M9-50's guess. Low confidence.
- **Effect on the queue:** replaces the planned SM8650 run of #50 (~2 h). The SM8750 run (#43, M9-50) stays: its energy
  rows have 1 call per prompt.

## Amendment M9-51: which phase of the HMX matmul holds the race? (#48; fixed 2026-11-17 about 16:44, BEFORE any run)
G's side; Shubham 2026-11-17 16:34: "yes to your phase-isolation set" (replacing a "proper completion fence", which
M9-16, M9-23, M9-24 and M9-27 had already tried on v79 with no effect). SM8650 twin by S after #22.
- **Seen before:** the variation needs HMX (M9-37) and more than a few HVX threads (M9-36); 3 threads everywhere fixes it
  (M9-39, M9-S54); a single multiply never varies (M9-40); the threaded output copy writes what VTCM holds when it is
  checked (M9-43). Within an HMX matmul, three phases run on the HVX worker pool at the session's thread count:
  **weight dequantization** into VTCM (`dequantize_tiled_weight_chunk_to_fp16_tiles`), **activation transfer** into
  VTCM (`transfer_activation_chunk_threaded`) and the **output copy** out of VTCM (`transfer_output_chunk_threaded`).
- **Builds** (each one line in `ggml/src/ggml-hexagon/htp/matmul-ops.c` on 99b95488c, `bench/nd_build_m3.sh`, the
  pinned image): **DQ1** `0f8ae57e5` (dequantization forced to 1 thread), **AC1** `d0c7f9309` (activation transfer
  forced to 1 thread), **OC1** `a02c5839c` (output copy forced to 1 thread). Every other phase and op keeps the default
  6 threads.
- **Arms** (Llama 3.2 3B Q4_0, NPU lane, default 6 threads, `reports/data/nd_m9_first20.json` × 5 = 100 calls each,
  first 2 set aside, cooling ≤ 36.0 °C and ≥ 10 min), palindromic: **D_a** (pinned), **DQ1_a**, **AC1_a**, **OC1_a**,
  **OC1_b**, **AC1_b**, **DQ1_b**, **D_b**. Driver `results/nd/run_m9_51.sh`, after M9-S59. No arm after 2026-11-20 12:00.
- **Validity:** lane log `hwinfo` threads 6 and the arm's build commit; D_a and D_b must vary (share < 0.95 in both),
  otherwise the run is "uninformative" and not read.
- **Per variant (both passes):** **"removes it"**: share ≥ 0.99 and at most 1 prompt varying in both; **"does not"**:
  share < 0.95 in both; else **"partly"**.
- **Readings:** 1 **"the race is in one phase"**: exactly one variant removes it (named: dequantization / activation
  transfer / output copy); 2 **"more than one phase is enough"**: two or three variants remove it; 3 **"no single phase
  alone"**: none removes it (the race needs the threads in more than one phase, or sits elsewhere); 4 **"other"**.
- **Measures:** share (M9-17 primary), prompts varying, odd calls, failed / "@" calls, median call (each variant's cost).
- **Expected (a guess):** 1 or 3, with OC1 or DQ1 the likelier phase. Low confidence (M9-43 found the copy faithful).
- **Limits:** one chip, one model, the 20 agent prompts; forcing one phase to one thread also changes the timing of the
  others, so "removes it" shows that phase's threading is sufficient to trigger, not that it is the only bug.

## Amendment M9-S62 (#48): which HMX-matmul phase holds the race on v75? SM8650 twin of M9-51 (fixed 2026-11-17 by commit, BEFORE any run)
Shubham's side (Shubham 2026-11-17 16:34: yes to G's phase-isolation set, "S runs the SM8650 twin after #22").
- **Seen before:** on the SM8650 the variation needs HMX (M9-S48: `-ub 4` 1.000 / 1.000, `-ub 5` 0 / 0) and more than one
  HVX thread (1 thread repeatable: M9-S57, M9-S55's T1); the 100 µs wait at the entry of the output copy fixes it at this
  depth (M9-S55, 0 / 596). **No phase has been isolated on v75.** M9-S47 (#22, the v75 tile probe) runs before this.
- **Builds: G's, unchanged** (M9-51): **DQ1** `0f8ae57e5`, **AC1** `d0c7f9309`, **OC1** `a02c5839c`, each one line in
  `matmul-ops.c` on 99b95488c, packages received 2026-11-17 (`m9_51_phase_builds_v75.zip`, sha256 `014470eab192…a9aabd6`,
  each 134 / 134 files against its MANIFEST, `lib/libggml-htp-v75.so` present), in `~/nd-m3-build/pin-dq1|ac1|oc1`.
  Pushed to `/data/local/tmp/llm/nd_m3/pin-dq1|ac1|oc1`; every file equal by sha256 and `--version` printing the commit,
  or nothing runs. Deletes nothing (board free 3,341 MB before; the three need about 0.5 GB).
- **Arms: M9-51's, on this board:** SM8650 `ab8f6592`, Llama 3.2 3B Q4_0, NPU lane, **default 4 HVX threads**,
  `reports/data/nd_m9_first20.json` × 5 = 100 calls each, first 2 set aside, cooling ≤ 35.1 °C and ≥ 10 min, palindromic
  **D_a** (pinned), **DQ1_a**, **AC1_a**, **OC1_a**, **OC1_b**, **AC1_b**, **DQ1_b**, **D_b**. Driver
  `results/nd/run_m9_s62.sh`. **Queue position (fixed now, may be moved earlier by an order note before its first call):**
  after M9-S56 (#34), i.e. after every SM8650 driver registered so far. No arm starts after 2026-11-20 12:00.
- **Validity, measures, per-variant rule and readings: M9-51's, unchanged:** lane log `hwinfo` threads 4 and the arm's
  build commit; D_a and D_b must vary (share < 0.95 in both) or the run is "uninformative" and not read; per variant
  "removes it" (share ≥ 0.99 and ≤ 1 prompt varying in both passes) / "does not" (share < 0.95 in both) / "partly";
  readings 1 "the race is in one phase" (named) / 2 "more than one phase is enough" / 3 "no single phase alone" / 4 "other".
  Measures: share (M9-17 primary), prompts varying, odd calls, failed / "@" calls, median call.
- **Comparison with M9-51 (descriptive, fixed now):** "same phase" if both chips read 1 with the same phase, otherwise
  "differs", described per variant.
- **Expected (a guess):** none beyond M9-51's (1 or 3). Low confidence.
- **Limits:** M9-51's; one chip, one model, 20 prompts; forcing one phase to one thread also shifts the others' timing.
- **SM8650 order changed (2026-11-17 18:13, Shubham "yes"; before any M9-S62, M9-S58 or M9-S56 call):** M9-S51 → M9-S47 →
  **M9-S62** → M9-S58 → M9-S56. Reason: #48 is the TA's top experiment and its packages are on the laptop; M9-S56 (#34)
  is optional. Wait patterns: M9-S62 waits for S44–S55, S57 and the probe; M9-S58 and M9-S56 also wait for M9-S62.
  No design, measure or reading changes.
- **SM8650 order changed again (2026-11-17 18:20, Shubham "yes"; before any M9-S62, M9-S47, M9-S58 or M9-S56 call):**
  M9-S51 → **M9-S62** (#48) → M9-S47 (#22) → M9-S61 (#49, to be registered) → M9-S58 (#45) → M9-S63 (#54, to be
  registered) → M9-S56 (#34). Reason: by importance; #22 no longer feeds #48's design (G built the phase set from M9-43).
  Wait patterns: M9-S62 waits for S44–S55 and S57; M9-S47 also waits for M9-S62; M9-S58 also waits for `run_m9_s61.sh`;
  M9-S56 also waits for `run_m9_s61.sh` and `run_m9_s63.sh`. A driver not yet started cannot hold the queue, so if #49's
  or #54's driver is not running when its turn comes, the next one goes first. No design, measure or reading changes.

## Amendment M9-S61 (#49): where do two runs first split? Layer outputs with a sync only between layers (fixed 2026-11-17 by commit, BEFORE any run)
Shubham's side, both chips (S runs the SM8650; G runs the SM8750 with the same driver). TA roadmap E5 ("find the first
layer where executions diverge"). Shubham 2026-11-17: yes to #49.
- **Seen before:** the variation needs HMX, more than one HVX thread and back-to-back work in a graph: one HMX multiply
  alone does not vary on v79 and rarely on v75 (M9-40, M9-S6c3), short chains rarely (M9-S49). On the agent prompts the
  default's records differ on every call from the 1-thread reference (M9-S60), so the prompt pass itself already varies.
  **No tensor inside the model has been compared across runs.**
- **Tool:** `llama-eval-callback` (prompt pass only, no generation). **Stock** (pinned 99b95488c package): asks for every
  tensor, so the scheduler computes one node at a time with a synchronize after each (`ggml-backend.cpp` ~1960–1990);
  prints edge values and a float sum. **Patched** (G, `pin-s49cb`, commit `b95c91b20` on 99b95488c, patch
  `paper_nd/patches/s49_evalcb/`): asks only for `l_out-*` and `result_output`, so each layer runs as one graph with a
  synchronize between layers, and logs `nd-hash <name> <FNV-1a 64 of the raw bytes> <bytes>`.
- **Prompts:** the first 10 of `reports/data/nd_m9_first20.json`, rendered once by the pinned host `llama-server`
  `/apply-template` (one user message, as `bench.nd_probs` sends them): `reports/data/nd_evalcb_prompts.json`
  (sha256 `6094cee70014…`), 665–738 tokens with BOS, every text round-trips exactly. The template inserts the server's date, so
  these texts are not byte-identical to earlier board calls; only repeats of the same text are compared.
- **Command per run** (a fresh process each): `llama-eval-callback -m Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf -f <prompt>
  --device HTP0 -ngl 99 -c 4096 -fit off -lv 4`, `LD_LIBRARY_PATH` and `ADSP_LIBRARY_PATH` set to the package's lib.
- **Arms, in this order** (each 10 prompts × 5 runs, rep-major; cooling as usual before each arm): **P_a** patched,
  default threads; **S** stock, default threads; **PS** patched, the safe thread count (`GGML_HEXAGON_NHVX` = 1 on the
  SM8650, 3 on the SM8750); **P_b** patched, default threads. Default = 4 (SM8650) / 6 (SM8750).
- **Validity per run:** the log shows `hwinfo: threads <as set>`, `offloaded 29/29 layers`, and `number of input tokens`
  equal to the file's `n_tokens_with_bos`; a run without `result_output` counts as failed. Packages pushed by sha256 and
  `--version` (commit `b95c91b20` for the patched one). Deletes nothing.
- **Measure** (`bench/nd_evalcb.py`, 17 tests, mutation checked): per arm and prompt, whether the last `result_output`
  differs between the 5 runs ("varies") and the first diverging tensor (by name and occurrence; hash when present, else
  sum).
- **Reading** (`s61_reading`, fixed now): control first: PS must have 0 prompts varying, else **"control varies"**
  (reported, not read); any arm with < 10 comparable prompts: **"incomplete"**. Then the patched default arms:
  1 **"a per-layer sync removes it"**: 0 prompts varying in both P_a and P_b;
  2 **"localised"**: ≥ 2 prompts varying in both, with the first diverging layer reported (pooled counts, lowest layer,
  modal layer, share starting in layer 0);
  3 **"partial"**: anything else.
  **Reported beside it (not part of the reading):** the stock arm's prompts varying (sum-only fingerprints: equal sums do
  not prove equal bytes) and its first diverging tensor.
- **Expected (a guess):** 2 "localised", with divergence from early layers. Low confidence.
- **Limits:** prompt pass only (the replies' first differing token is about the 16th generated); 10 prompts; one model;
  a sync per layer changes timing, so "removes it" would show a per-layer sync is enough, not where the race sits.
- **Drivers:** `results/nd/run_m9_s61.sh sm8650|sm8750`. SM8650: after M9-S47 (order note 18:20). If the patched package
  is not on the laptop when its turn comes, it stops without any call ("not run: package missing") and the queue moves
  on. No run starts after 2026-11-20 12:00.

## Amendment M9-52: is Apple's Neural Engine bit-for-bit repeatable on LLM-shaped work? (#51; fixed 2026-11-17 about 18:43, BEFORE any counted run)
G's side (Shubham 17 Nov 18:21: #51 to G's Claude, "write and run on your Mac"; Gagan, 17 Nov evening: "if the mac is free, you can
start it now"). The one cross-vendor check we can reach; synthetic weights and inputs, not an LLM.
- **Seen before:** none on Apple hardware. Qualcomm (llama.cpp Hexagon) varies at the default thread count; a single
  Hexagon multiply alone never varied (M9-40), a short chain rarely (M9-S49), a full model nearly always.
- **Setup:** Apple **M5**, macOS 27.2, 24 GB; Core ML through `coremltools` 9.0 (Python 3.13, own venv
  `~/fieldmind-build/venv-coreml313`), ML program, fp16, `compute_units = CPU_AND_NE`, deployment target macOS 15.
  Tool `bench/nd_ane.py` (3 tests on the reading, mutation checked). A dry run (3 runs, 2 fresh loads, outputs in
  the scratchpad, not counted) checked that all 11 cases build and that their compute plans place every matmul /
  attention op on the Neural Engine.
- **Cases** (Llama 3.2 3B sizes, random weights and inputs from fixed seeds): single matmul 3072 → 8192 at n = 1, 4, 5,
  8, 64, 512 rows; feed-forward chain (gate / up 3072 → 8192, SiLU, multiply, down 8192 → 3072) at n = 5, 64, 512; one
  decoder layer (RMSNorm from primitives, grouped-query attention 24 / 8 heads × 128, causal mask, feed-forward,
  residuals) at n = 64, 512.
- **Runs per case:** 500 predictions in one process (warm), 20 predictions each after a fresh model load, one CPU_ONLY
  prediction (the backend gap, reported only). Output hashed bit for bit (SHA-256 of the fp16 bytes).
- **Validity:** a case counts only if its compute plan prefers the Neural Engine for every matmul / attention op;
  others are reported as "not on the ANE".
- **Measures:** distinct outputs and odd runs (against the most common output) warm and fresh; whether the fresh-load
  output equals the warm one; max |NE − CPU|; time per run.
- **Readings (over the cases on the Neural Engine):** 1 **"ANE repeatable at this depth"**: 0 odd runs in every case
  (11 × 520 runs); 2 **"ANE varies"**: any case with ≥ 2 odd runs, or ≥ 2 cases with 1; 3 **"other"**.
- **Expected (a guess):** 1. Medium confidence.
- **Limits:** one Mac, synthetic weights (not a converted LLM), Core ML's own compiler and placement; the compute plan
  states the preferred device, not a hardware trace; no load, heat or long-session conditions. A result here is about
  Apple's stack on these ops, not a bit-for-bit comparison with Qualcomm.
- **Observed in the dry run, recorded before the counted run:** the decoder-layer cases differ from CPU_ONLY by up to
  ~7 (max abs), far more than the other cases (0.007–0.13). Not explained; reported, not part of the reading.

## Amendment M9-S63 (#54): does the NPU's variation change the agent's diagnoses? Held-out boiler prompts (fixed 2026-11-17 by commit, BEFORE any run)
Shubham's side, both chips (S runs the SM8650; G runs the SM8750 with the same driver). TA roadmap E5 (does a changed
token change the decision) and the safeguard's first question (#57).
- **Seen before:** the default's records differ on every call from the safe setting's (M9-S60, M9-50); reply text changes
  on 19 / 58 (SM8650) and 27 / 92 (SM8750) agent-prompt calls; post hoc, 22 / 293 odd calls changed the reply (#44).
  **Nobody has scored whether the diagnosis itself changes.**
- **Requests:** 200 of the 819 held-out boiler diagnostician prompts of the conclusion test (`fe-baseline`
  `reports/data/conclusion_requests_boiler.json`, sha256 `e0e08f14…`), drawn by `bench.nd_diag prepare --n 200 --seed
  20261117` → `reports/data/nd_diag_requests.json` (sha256 `a9a133159442…`): 17 episodes, true causes RCA-07 49, RCA-11 57,
  RCA-01 33, RCA-14 28, RCA-06 27 (held out), RCA-16 6; 2–4 retrieved cases per prompt; the true group is among them in 148.
  Each request gets the agent diagnostician's own grammar (`fieldmind.multi.grammar.diagnosis` from the prompt's line
  counts, no group letters; rebuilt byte for byte for the 20 saved agent requests) and its 60-token cap.
- **Arms** (Llama 3.2 3B Q4_0, pinned 99b95488c, NPU lane, 200 requests × 3 = 600 calls each, first 2 set aside, a fresh
  server per arm, cooling as usual), palindromic: **D_a** default threads, **S_a** safe count, **S_b**, **D_b**. Default
  = 4 / safe = 1 (SM8650); default = 6 / safe = 3 (SM8750). Validity: each lane log's `hwinfo` thread count as set.
- **Measures** (`bench/nd_diag.py score`, 7 tests, mutations caught): per arm, the **decision** of each call = the first
  ranked case (line mapped to the case shown on it; "none" for an empty ranking); **changed** = requests whose decision is
  not the same in all their calls; **flipped** = requests right in some calls and wrong in others (right = the decision's
  case group equals the true cause's group, `bench.case_groups`, held-out causes through their held-out group); accuracy
  over calls; unparsed and failed calls.
- **Reading** (`reading`, fixed now): control first: S_a and S_b must change no decision, else **"the safe setting also
  changes diagnoses"** (reported, not read). Then **1 "the bug changes diagnoses"**: changed ≥ 4 (2 % of requests) in both D
  passes; **2 "no diagnosis changes"**: 0 in both; **3 "rare"**: otherwise.
  Reported beside it: flipped per arm, accuracy D vs S, and the changed requests' true-cause groups.
- **Expected (a guess):** 1 or 3. Low confidence: the answers are short and grammar-bound.
- **Limits:** one model; synthetic plant data; 3 calls per request per arm; "right" is a group match, as in the
  evaluator; the safe setting is slower, so S arms take about twice as long on the SM8650.
- **Drivers:** `results/nd/run_m9_s63.sh sm8650|sm8750`. SM8650: after M9-S58 (order note 18:20). No arm starts after
  2026-11-20 12:00. Deletes nothing.

## Order note, SM8650 (2026-11-17 22:27, Shubham "ok queue it"; before any M9-S56 call)
M9-S56 (#34, optional) moves behind the broad side tasks: M9-S47 → M9-S61 → M9-S58 → M9-S63 → **M9-S64 (#59, llama.cpp on
the Adreno GPU), M9-S65 (#62, MMLU subset), M9-S66 (#60, Google LiteRT-LM, CPU/GPU part)** → M9-S56 → #57. M9-S64–S66 are
to be registered by G's Claude (driver names fixed now: `run_m9_s64.sh`, `run_m9_s65.sh`, `run_m9_s66.sh`); M9-S56's
driver also waits for them. A driver not running when its turn comes cannot hold the queue, so #34 goes first if they are
not ready. No design, measure or reading changes.

## Amendment M9-S64 (#59): llama.cpp on the Adreno GPU and on the CPU, both chips (fixed 2026-11-17 about 23:15, BEFORE any run)
G wrote it (Shubham's split, 17 Nov 22:28: "#59 gpu lane in `bench/board.py` + M9-S64"); one driver for both boards
(S runs the SM8650, G the SM8750). TA's advice: "go broad".
- **Seen before:** llama.cpp's NPU lane varies at the default thread count on both chips; its CPU lane was repeatable in
  every arm we ran (M9-34/36, M9-50: 0 of 98). **No GPU run exists.**
- **Lane:** `bench.board` gpu lane (new): the pinned package's OpenCL backend (`libggml-opencl.so`, device
  `GPUOpenCL`), `--device GPUOpenCL -ngl 99`, port 8083, otherwise the same flags as every lane (`-c 4096 -np 1
  -fit off --cache-ram 0 -lv 4`). No new build.
- **Arms** (Llama 3.2 3B Q4_0, pinned 99b95488c, `reports/data/nd_m9_first20.json` × 5 = 100 calls each, first 2 set
  aside, fresh server each, cooling as usual), palindromic: **G_a** (gpu), **C_a** (cpu), **C_b**, **G_b**. A smoke start of
  the gpu lane first: it must offload every layer and log OpenCL, or the driver stops before any counted call
  ("gpu lane did not start"). Driver `results/nd/run_m9_s64.sh sm8650|sm8750` (waits by exact driver names).
- **Per lane (both passes):** **"repeatable"**: share ≥ 0.99 and ≤ 1 prompt varying in both; **"varies"**: share < 0.95 in
  both; else **"partly"**. Reported per chip; no pooled reading.
- **Measures:** share (M9-17), prompts varying, odd calls (`bench.nd_stats`), failed / "@" calls, median call (GPU
  speed against the NPU and CPU lanes from earlier runs, reported only).
- **Expected (a guess):** CPU repeatable on both chips; GPU repeatable or partly. Low confidence for the GPU.
- **Limits:** the OpenCL backend may place some ops on the CPU (reported from the lane log, not controlled); one model.

## Amendment M9-S65 (#62): MMLU at the default against the safe thread count, both chips (fixed 2026-11-17 about 23:32, BEFORE any run)
G wrote it (Shubham's split, 22:28: "#62 MMLU request file + M9-S65"); one driver for both boards.
- **Seen before:** GSM8K (free text): the fix makes it repeatable on v79 (M9-41: 0 / 4,500 differing pairs; default
  13–63 % accuracy) and the wait on v75 (M9-S51). **No multiple-choice benchmark has been run.**
- **Requests:** `reports/data/nd_mmlu300_requests.json` (sha256 ffddacad38feddfe40b0d0f139881eec2425103ca22bf6145e70aa4dc245243d): 300 questions drawn with seed 20261117 from the
  MMLU test split (`cais/mmlu`, `all/test-00000-of-00001.parquet`, revision c30699e8356d…, file sha256 74a41822ce7d…;
  14,042 available; 56 subjects in the draw); zero-shot prompt naming the subject, options A–D, "Answer with the letter
  of the correct option only"; **GBNF grammar `root ::= [ABCD]`** (one-letter reply), cap 4 tokens. Builder and scorer
  `bench/nd_mmlu.py` (3 tests, mutation checked).
- **Sessions** (Llama 3.2 3B Q4_0, NPU lane, pinned 99b95488c, `bench.nd_repeat`, 300 questions × 3 per session,
  fresh server each, cooling as usual): **D_s1** default, **T_s1** safe (`GGML_HEXAGON_NHVX` = 3 on the SM8750, 1 on the
  SM8650), **T_s2** safe, **D_s2** default. Driver `results/nd/run_m9_s65.sh sm8650|sm8750` (waits by exact names).
- **Validity:** lane log `hwinfo` thread count as set; request file sha256 as above.
- **Primary measure:** per session, questions whose letter differs among its 3 calls. Also accuracy per pass, failed
  calls, non-letter replies.
- **Reading (per chip):** 1 **"the fix makes MMLU repeatable"**: 0 differing questions in both safe sessions and > 0 in
  at least one default session; 2 **"no difference at this depth"**: 0 in all four; 3 **"other"**.
- **Expected (a guess):** 1 on the SM8750; 1 or 2 on the SM8650 (its default varies less). Low confidence.
- **Limits:** one-token answers see only the prompt-reading pass, where HMX is used; 3 calls per question; one model.

## Amendment M9-S67 (#57 fix arm, quick test): does a synchronize after every layer fix it inside llama-server, and at what cost? Both chips (fixed 2026-11-18 by commit, BEFORE any run)
Shubham 2026-11-18 ("ok do it"): a short test of #49's lead before #57 relies on it.
- **Seen before:** M9-S61 (#49): with a sync only between layers the prompt pass is repeatable on v79 (0 / 10 prompts
  varying in both passes) and nearly on v75 (1 run in 100). **Never measured inside `llama-server` during generation, nor
  its time cost.**
- **Build:** G's `pin-layersync`, commit **`d0fc478e0`** on 99b95488c (patch `paper_nd/patches/s57_layersync/`): the
  server's eval callback asks only for `l_out-*`, so the scheduler synchronizes after every layer and copies no data; the
  lane log prints "nd layersync" at start. v79 and v75 libraries; pushed to `nd_m3/pin-layersync` by sha256 and
  `--version` (commit `d0fc478e0`), or nothing runs. Splitting the graph at layer boundaries may also change op fusion
  there: this arm measures "sync per layer, as built".
- **Arms** (Llama 3.2 3B Q4_0, NPU lane, **default HVX threads** (6 on the SM8750, 4 on the SM8650), the 20 agent prompts
  × 5 = 100 calls each, first 2 set aside, a fresh server each, cooling as usual), palindromic: **D_a** (pinned), **LS_a**
  (`pin-layersync`), **LS_b**, **D_b**. No safe-thread arm: 3 threads (v79) and 1 thread (v75) are repeatable in every
  earlier run.
- **Validity:** each lane log's `hwinfo` thread count (default) and build commit; LS arms' lane log contains "nd
  layersync"; D must vary (share < 0.95 in both passes) or the run is "uninformative".
- **Measures:** share bit-identical (M9-17 primary), prompts varying, odd calls (`bench.nd_tune.odd_calls`), failed and
  "@" calls, median call per arm.
- **Reading:** 1 **"per-layer sync fixes it in the server"**: LS share ≥ 0.99 and ≤ 1 prompt varying in both passes;
  2 **"does not"**: LS share < 0.95 in both; 3 **"partly"**: otherwise. **Cost (reported beside it):** median call LS / D
  (pooled), against the 100 µs wait (+14–21 %) and the safe threads (v79 +2–15 %, v75 1.6–2.1×).
- **Expected (a guess):** 1 on v79, 1 or 3 on v75. Low-to-medium confidence.
- **Drivers:** `results/nd/run_m9_s67.sh sm8650|sm8750` (stops without a call if `~/nd-m3-build/pin-layersync` with
  this chip's HTP library is not on the laptop). No arm starts after 2026-11-20 12:00. Deletes nothing.

## Order note, both boards (2026-11-18 01:33, Shubham "ok do it"; before any M9-S67, S64, S65, S66, S68 or S56 call)
- **#57 is registered as M9-S68** (G writes it; driver name fixed now: `run_m9_s68.sh sm8650|sm8750`).
- **SM8650:** M9-S58 → M9-S63 → **M9-S67** → M9-S64 → M9-S65 → M9-S66 → **M9-S68 (#57)** → M9-S56 (#34 last).
- **SM8750:** M9-S63 → **M9-S67** → M9-S64 → M9-S65 → M9-S66 → M9-S68.
- Wait patterns: M9-S67 waits for M9-S63 (and on the SM8650 everything before it); M9-S64 also waits for M9-S67; M9-S56
  also waits for M9-S67 and M9-S68. A driver not running when its turn comes cannot hold the queue. No design, measure or
  reading changes in any registered run.

## Amendment M9-53: the combined safeguard on the agent's held-out diagnoses (#57, TA E8; fixed 2026-11-18 about 01:35, BEFORE any run)
G registers it (Shubham 18 Nov 01:29: "build #57 FIRST … you register it; S scores"); design as agreed with the TA (E8,
17 Nov). One driver for both chips (S runs the SM8650 after #34).
- **Seen before:** #54 / M9-S63 (S's run; early rows only): at the default, decisions did not change across repeats, but
  40 of 600 calls failed ("@" garbage); 3 threads 0 failed. #49 / M9-S61: a sync between layers removes the variation on
  v79. M9-50: drift within the backend gap. **No test of the fixes together on the agent's own task.**
- **Requests:** `reports/data/nd_diag_requests.json` (200 held-out boiler diagnostician prompts, the agent's grammar and
  60-token cap; S's #54 file), 3 calls each per arm.
- **Physical arms** (Llama 3.2 3B Q4_0, NPU lane, fresh server each, cooling as usual), palindromic:
  **O_a K_a L_a S1_a | S1_b L_b K_b O_b**. **O** original (default threads, pinned 99b95488c); **K** kernel fix only
  (`GGML_HEXAGON_NHVX` = 3 on the SM8750, 1 on the SM8650); **L** the per-layer-sync build `pin-layersync` (`d0fc478e0` on
  99b95488c: the server's eval callback asks for every `l_out-*` tensor, so the scheduler synchronizes after each layer;
  this also splits the graph at layer boundaries, so L measures "sync + split", not sync alone); **S1** always one HVX
  thread. Driver `results/nd/run_m9_s68.sh sm8650|sm8750` (**renamed from `run_m9_53.sh` before any call, to S's order note of 01:33, which calls this run M9-S68**; waits by exact names, after M9-S66 on both boards; on the SM8650 it does not wait for `run_m9_s56.sh`, which waits for it).
- **Replayed policies** (`bench/nd_safeguard.py`, 4 tests, mutation checked; from the recorded calls, paired by prompt and
  repeat within a pass): **X** = O, a call whose output check fires (c1 failed / "@", c2 unparsable) is re-asked once on K;
  **CF** = O, re-asked on K when any check fires (c1, c2, c3 cites a case or fact line not shown); **A** = L, re-asked on K
  when any check fires, abstains if the re-asked call also fails a check. A re-ask adds its K call's time. Replay is
  stated as such in the report.
- **Validity:** lane logs show the arm's thread count; L arms show "nd layersync" at start; the build commit per arm.
- **Measures per policy and pass:** accuracy over answered calls (group, `bench.case_groups`), changed decisions across
  repeats (failed calls excluded), failed calls, abstentions, silent wrong answers (wrong and passing every check;
  reported, not used in the reading: dominated by the model's ordinary errors), median and p95 time per answer.
- **Reading (per pass; both passes reported):** 1 **"all-in beats each part at less time than always-safe"**: A has 0
  changed, 0 failed, accuracy within 0.01 of the best of O / K / L / X, and median time below S1's; 2 **"the kernel fix
  alone is enough"**: K has 0 changed, 0 failed, accuracy within 0.01 of A's and median time ≤ A's; 3 **"other"**.
- **Amendment before any SM8650 call (2026-11-18 02:02, S's flag of 01:39):** on the SM8650 the safe thread count is 1,
  so K and S1 would be the same setting. **K on the SM8650 is the 100 µs wait build** (\`pin-swait\`, \`f7a381369\`, default
  threads), the setting that holds there (#38: 0 / 596; #33: GSM8K repeatable). The SM8750 is unchanged (K = 3 threads).
  The replayed X / CF / A re-ask on that chip's K. Readings unchanged.
- **Expected (a guess):** 2 on the SM8750 (3 threads costs little there), 1 on the SM8650 (1 thread is slow). Low
  confidence.
- **Limits:** one model, 200 prompts × 3; replayed policies assume the re-asked K call would match a live re-ask (same
  server setting, same prompt); the dry run of the scorer on S's early #54 rows was only a code check and is not a result.

## Amendment M9-S69: per-layer sync plus a host copy of each layer output, inside llama-server (#57 lead; fixed 2026-11-18 about 04:03, BEFORE any run)
G's proposal (TASKS, 18 Nov early morning), Shubham's yes (03:36: "D / LC / LC / D, 20 × 5, default threads … run on the SM8750 next").
Shubham's framing note (03:40): the last cause-hunting run.
- **Seen before:** M9-S61 (#49): `llama-eval-callback` with a callback on `l_out-*` only makes the prompt pass repeatable
  on v79 (0 / 10 prompts varying, both passes). M9-S67: `llama-server` with the same per-layer **sync** does **not** (LS
  share 0.006 / 0.115, 20 / 18 prompts varying). The difference: the tool also **copies each layer output to the host**
  (`ggml_backend_tensor_get` in `common_debug_cb_eval`) and hashes it.
- **Build `pin-layercopy`** (`9bdb81d3c`, on `d0fc478e0` = pin-layersync, on 99b95488c; `bench/nd_build_m3.sh`, pinned
  image): the server callback asks for every `l_out-*` tensor (sync after each layer, as M9-S67) **and** copies it in full
  to a host buffer (`ggml_backend_tensor_get`), no hashing, no per-tensor logging; the lane log prints "nd layercopy".
- **Arms** (Llama 3.2 3B Q4_0, NPU lane, **default HVX threads**, the 20 agent prompts × 5 = 100 calls each, first 2 set
  aside, fresh server each, cooling as usual), palindromic: **D_a** (pinned), **LC_a**, **LC_b**, **D_b**. Driver
  `results/nd/run_m9_s69.sh sm8650|sm8750` (M9-S67's driver with the build swapped; waits for the build if needed).
  SM8750: after M9-S64; SM8650: after M9-S67. Pushed by sha256 and `--version`, deletes nothing.
- **Validity:** `hwinfo` default threads; LC lane logs contain "nd layercopy"; D must vary (share < 0.95 in both).
- **Measures:** as M9-S67 (share, prompts varying, odd calls, failed / "@", median call).
- **Reading:** 1 **"the copy-out removes it"**: LC share ≥ 0.99 and ≤ 1 prompt varying in both passes; 2 **"does not"**:
  LC share < 0.95 in both; 3 **"partly"**: otherwise. Reported beside it: median call LC / D.
- **What each reading would mean (stated now):** 1 → a full read of each layer's output buffer (or the time it adds)
  removes the race the sync alone does not: a strong pointer to the mechanism and a candidate fix; 2 → M9-S61's result
  came from something else in the tool (e.g. its extra work per layer); 3 → described.
- **Expected (a guess):** 1 or 3. Low confidence.

## Amendment M9-S66 (#60): LiteRT-LM on the CPU and the Adreno GPU, both chips (fixed 2026-11-18 05:12 by commit d2b75a76, BEFORE any board run)
G wrote it (Shubham 01:23: "#60 option (b): the LiteRT-LM C-API runner (CPU and GPU backends), register M9-S66 before
any run, driver `run_m9_s66.sh sm8650|sm8750`"). Breadth: a second vendor-neutral runtime besides llama.cpp and Genie.
- **Seen before:** llama.cpp's CPU and GPU lanes (M9-S64, raw, scored by S) and Genie (M9-48: 3 and 6 of 71 cells vary).
  **No LiteRT-LM repeat run exists.** NPU part not reachable: no `libLiteRtDispatch*` for Qualcomm anywhere (00:49 row).
- **Runtime:** LiteRT-LM C API v0.19.1 (`litert_lm_c_api-1.0.0.zip` from the GitHub release, sha256 1d430d80…;
  `lib/android_arm64/liblitert-lm.so` sha256 d000b466…), the board's own GPU accelerator libraries in
  `/data/local/tmp/llm` (as found; versions not controlled). Runner `bench/nd_litert_runner.c`, cross-compiled with
  NDK r29 (API 31) in the pinned toolchain image: engine created once per arm, **a fresh session per call**, sampler
  top-p with k = 1 (argmax; the CPU sampler factory implements only top-p), max 60 output tokens, the model's own prompt
  template, **no grammar** (LiteRT-LM has none, so replies are free text and are not scored for accuracy).
- **Record per call:** the reply text and a **text score** (a second fresh session reads the same prompt and scores the
  reply just generated; one float, kept as an exact hex float). The C API gives no per-token log-probabilities, and the
  generation's own score is 0 in this release. Mac smoke test (not data): the score is bit-stable across repeats and
  differs between CPU and GPU (-0x1.7611d8p+2 vs -0x1.79390cp+2 for prompt 0), so it can see numeric differences.
- **Model:** Gemma 3 1B IT q4, `Gemma3-1B-IT_multi-prefill-seq_q4_ekv4096.litertlm` (sha256 1325ae36…, the file already
  at `/data/local/tmp/llm/model.litertlm` on the SM8750). Not the llama.cpp model: the comparison is per runtime, not per
  model, and the report says so.
- **Arms** (`reports/data/nd_m9_first20.json` prompts × 5 = 100 calls each, rep-major round robin, first 2 set aside,
  fresh runner process each, cooling as usual), palindromic: **C_a** (cpu), **G_a** (gpu), **G_b**, **C_b**. A smoke call on
  the gpu backend first; if it fails, the driver stops before any counted call ("gpu backend did not start").
  Driver `results/nd/run_m9_s66.sh sm8650|sm8750` (waits by exact driver names; checks the sha256 of runner, library and
  model on the board).
- **Per backend and chip (both passes):** **"repeatable"**: ≤ 1 prompt varying (text + score record) in both; **"varies"**:
  ≥ 2 prompts varying in both; else **"partly"**. No pooled reading.
- **Measures:** odd calls and prompts varying (`bench.nd_stats` on the text + score record, via `bench.nd_litert score`),
  prompts whose reply text varies, failed calls, calls without a score, median generation time (reported only).
- **Expected (a guess):** CPU repeatable on both chips; GPU repeatable. Low confidence for the GPU.
- **Limits:** one model, one release; the score is a single float per call (coarser than llama.cpp's per-token record,
  finer than the text); the accelerator libraries on the board are whatever was installed on 12 Nov.
- **Note (2026-11-18 06:33, before any counted call):** the first SM8750 attempt (06:05) stopped at the gpu smoke call
  because the runner did not link on Android (`cannot find "liblitert-lm.so" from verneed[0]`: the library has no
  SONAME and a Bazel-path version definition). The runner is now linked against an unversioned stub of the same 29
  symbols (`bench/nd_litert_build.sh`; the source and the library file are unchanged, library sha256 still d000b466…);
  runner sha256 now 04a6ffaf…. On the SM8750 M9-S66 now runs **after M9-S68** (which took the board at 06:12). Nothing
  else changes.

## Amendment M9-S70 (#61): llama.cpp on the Apple M5 GPU (Metal), G's Mac (fixed 2026-11-18 10:03, BEFORE any run)
G wrote it (Shubham 01:23: "#61: build pinned 99b95488c with Metal on the Mac, register a short amendment before any
run (the 20 agent prompts × 5, default settings, share / prompts varying as in M9-17), run it"). Breadth: a non-mobile
GPU with the same runtime, build and model.
- **Build:** the existing macOS build `~/fieldmind-build/llama.cpp/build-host` (`llama-server --version`: build 11371,
  commit 99b95488c; AppleClang 21, Darwin arm64; used for the echo replay, 11–12 Nov). **No new build.** Device MTL0
  Apple M5 (`--list-devices`).
- **Model:** `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, sha256 5aa3ece5… (equal to `bench.board.CANDIDATES`, the
  board file).
- **Server:** the lane flags `-c 4096 -np 1 -fit off --cache-ram 0 -ngl 99`, default threads, port 8090, fresh
  server per arm; startup log must show every layer offloaded to MTL0, or the arm stops before any counted call.
- **Arms:** **M_a**, **M_b** (identical settings; two passes), `reports/data/nd_m9_first20.json` × 5 = 100 calls each via
  `bench.nd_probs run`, first 2 set aside. **Timing (Shubham's "board runs always win"):** each arm starts only in a
  SM8750 cooling gap (no `llama-server` on the board and the board driver's last log line a "cool" line less than 90 s
  into the gap), so the Mac's GPU never runs during a board arm. Driver `results/nd/run_m9_s70.sh`.
- **Reading (as M9-S64, per pass):** **"repeatable"**: share ≥ 0.99 and ≤ 1 prompt varying in both; **"varies"**: share
  < 0.95 in both; else **"partly"**.
- **Measures:** share (M9-17), prompts varying, odd calls (`bench.nd_stats`), failed / "@" calls, median call.
- **Expected (a guess):** repeatable (one GPU, one request at a time, no thread split like HVX). Low confidence.
- **Limits:** one machine, one model; the Mac is not a phone; Metal kernels differ from Adreno OpenCL.
- **Note 2 (2026-11-18 12:31, before any counted call):** the second SM8750 attempt (12:09) linked and loaded, but the
  **gpu backend failed at the smoke call**: the Adreno 830 shader compiler aborted while building LiteRT's OpenCL kernels
  (`ENCODE FATAL ERROR … QGPUMachineEncoder.cpp:1083: address register can't be src operand in direct addressing`, then
  `Failed to build program executable - Out of host memory`, "Failed to modify graph with delegate"); the board's GPU
  accelerator libraries date from 12 Nov and their version against the v0.19.1 C API is not known. Conservative change
  (fewer arms, nothing else): with `CPU_ONLY=1` the driver skips the gpu smoke and the G arms and runs **C_a, C_b**
  only; the cpu reading is unchanged; the **gpu part on the SM8750 is recorded as not reachable** unless a matching
  accelerator set is found later (then G_a, G_b run as registered, after C).
- **Note 3 (2026-11-18 13:08, before any gpu call counted):** C_a and C_b are done (CPU_ONLY run, 12:32–13:04). The
  board's GPU accelerator libraries came from an **August** LiteRT-LM checkout (sizes differ from v0.19.1's). One more
  try at the registered gpu part: the **v0.19.1** `prebuilt/android_arm64` libraries (Git LFS from the v0.19.1 tag;
  sha256 in `~/nd-litert-gpu-v0.19.1/SHA256SUMS`, copied into the report) are pushed to a separate folder
  `/data/local/tmp/llm/nd_litert/gpu`, placed first on `LD_LIBRARY_PATH`; the old files are not touched. With
  `GPU_ONLY=1` the driver runs the gpu smoke call, then **G_a, G_b** as registered. If the smoke call fails again, the
  gpu part on the SM8750 is recorded as not reachable and nothing more is tried.

## Amendment M9-S72: does the variation, and the thread-count fix, carry over to 8-bit weights? SM8750 (fixed 2026-11-18 14:19, BEFORE any run)
G wrote it while the SM8750 waits for #63 (Gagan 14:20: "can we run something till then"); no Shubham decision is
pending on it. Closes a gap: 8-bit was tested only on the SM8650 in m2 (A3, before the thread finding); the safe thread
count has never been run with 8-bit weights on either chip, and Q8_0 takes a different dequantization path, the phase
that carried the variation on the SM8650 (M9-S5x phase runs).
- **Model:** `Llama-3.2-3B-Instruct-Q8_0-pure.gguf` (sha256 d91f61ab…, in `bench.board.CANDIDATES`, already on the
  board; no push). Same weights as the Q4_0 runs, 8-bit.
- **Arms** (NPU lane, pinned 99b95488c, `reports/data/nd_m9_first20.json` × 5 = 100 calls each, first 2 set aside,
  fresh server, cooling as usual), palindromic: **D_a** (default 6 threads), **T_a** (`GGML_HEXAGON_NHVX=3`), **T_b**,
  **D_b**. Driver `results/nd/run_m9_s72.sh` (no wait list: nothing else is queued on the SM8750; it stops if
  another board driver starts first). Validity: `hwinfo` threads as set; every layer offloaded.
- **Per setting (both passes):** "repeatable": share ≥ 0.99 and ≤ 1 prompt varying in both; "varies": share < 0.95 in
  both; else "partly".
- **Reading:** 1 **"the fix holds for 8-bit"**: T repeatable and D varies or partly; 2 **"8-bit does not vary here"**: D
  and T both repeatable; 3 **"the fix does not hold for 8-bit"**: T not repeatable; 4 "other".
- **Measures:** share (M9-17), prompts varying, odd calls, failed / "@", median call (T against D, reported only).
- **Expected (a guess):** 1 (HMX is used at 5+ rows whatever the weight type). Low confidence.
- **Limits:** one model; 8-bit is slower and its memory use on HTP is higher (offload reported, not controlled).
- **Note 4 to M9-S66 (2026-11-18 14:34, no call made on the board):** Shubham 14:24 asked for the cpu arms again with a
  model that answers. Tried on the Mac only (not data): **LFM2.5-1.2B-Instruct int4** (litert-community, sha256
  e904729a…, 736 MB; the largest instruction model that fits the board's free space with our finished build folders
  removed) answers "]" / "}" without its chat template and "1" to every prompt with it (the prompt says "answer with
  line numbers only"). Qwen2.5-1.5B (1.6 GB) and Qwen3.5-2B (2.1 GB) do not fit the board's free space (443 MB plus our
  534 MB of finished builds); nothing else may be deleted. **No better model runs: the rerun is not made**, and the
  SM8750 twin of #34 runs instead (Shubham's fallback), as M9-S73 below. The runner gained an optional `raw` argument
  (prompt already in the chat template); not used in any counted call.

## Amendment M9-S73: the SM8750 twin of #34 (M9-S56): waits of 65 / 70 / 75 µs on v79 (fixed 2026-11-18 14:34, BEFORE any run)
G wrote it on Shubham's fallback (14:24: "If no better model runs within ~1 h, run the SM8750 twin of #34 instead").
- **Note before any call:** M9-S56's condition (run only if 100 µs is repeatable over long arms) **is not met on this
  chip**: M9-44 read "not a fix on this chip" (71 / 596 odd at 100 µs). On M9-S56's own logic this twin is moot; it runs
  as a filler on Shubham's request, and the expected result is "not repeatable" at every wait.
- **Builds:** the same three as M9-S56 (`results/nd/m9_s56_builds.txt`: 65 fef8b6ab1, 70 94e47de7d, 75 7822f2ca6),
  their `libggml-htp-v79.so`; each push checked by MANIFEST, sha256 and `--version`; one on the board at a time; the
  driver deletes only the folder it pushed.
- **Arms:** SM8750, Llama 3.2 3B Q4_0, **default 6 threads**, the 20 agent prompts × 15 = 300 calls per arm, palindromic
  W65_a W70_a W75_a W75_b W70_b W65_b; cooling ≤ 36.0 °C and ≥ 10 min. Driver `results/nd/run_m9_s73.sh`, after M9-S72.
- **Measure and reading:** as M9-S56 (pooled odd calls per wait over 596 calls; "repeatable at this depth" with 0;
  w\* with M9-44's 100 µs as the larger anchor, which is not repeatable, so a w\* can exist only if the order is not
  monotone → reported as "not monotone").
- **Expected:** "not repeatable" at 65, 70 and 75 µs.

## Order note (2026-11-18 14:35; before any M9-S69, M9-S56, M9-S73, M9-S71 call on the SM8650)
Shubham: order by importance and time. SM8650 after M9-S68 (#57): **M9-S73 (#30 Phi-3.5-mini twin, if registered by then)
→ M9-S69 (copy-out twin) → M9-S71 (#63 twin, when built) → M9-S56 (#34)**. M9-S69 now waits for run_m9_s73.sh instead of
run_m9_s56.sh; M9-S56 also waits for run_m9_s69.sh and run_m9_s7[13].sh. No design, measure or reading changes.
## Amendment M9-S74 (#30): Cai et al.'s failing model, Phi-3.5-mini-instruct, at the default and with the fixes, both chips (fixed 2026-11-18 14:35, BEFORE any run)
G wrote it (Shubham 14:25: "do #30 with Phi-3.5-mini-instruct … write the pre-registration"). Shubham named it M9-S73 at
14:29; that name was already registered and pushed for #34's SM8750 twin at 14:34, so #30 is **M9-S74**.
- **Question:** does our fix remove the "numerical failures" Cai et al. published for this model?
- **Model:** `microsoft/Phi-3.5-mini-instruct` (MIT), quantized by S with the pinned recipe
  (`bench/build_candidate_gguf.sh`, 99b95488c: every matrix Q4_0, token embedding and output Q8_0); its sha256 goes into
  `bench.board.CANDIDATES` before any call (the lane refuses any other file).
- **Arms** (NPU lane, pinned 99b95488c, `reports/data/nd_m9_first20.json` × 5 = 100 calls each, first 2 set aside, fresh
  server, cooling as usual), palindromic: **SM8750:** D_a (6 threads), T_a (3), T_b, D_b. **SM8650:** D_a (4 threads),
  T_a (1 thread), W_a (the 100 µs wait build, `pin-swait` f7a381369, 4 threads), W_b, T_b, D_b. Driver
  `results/nd/run_m9_s74.sh sm8650|sm8750`. Validity: `hwinfo` threads as set; every layer offloaded; the wait arms log
  the build's commit.
- **Per setting (both passes):** "repeatable": share ≥ 0.99 and ≤ 1 prompt varying in both; "varies": share < 0.95 in
  both; else "partly".
- **Reading per chip:** 1 **"the fix removes it for Phi"**: D varies or partly and every fix setting repeatable; 2
  **"Phi does not vary here"**: D repeatable; 3 **"a fix does not hold for Phi"**: D varies or partly and some fix
  setting not repeatable (named); 4 "other".
- **Measures:** share (M9-17), prompts varying, odd calls, failed / "@" calls, median call.
- **Expected (a guess):** 1 on both chips. Low confidence (a larger model, more layers, 3.8B).
- **Limits:** the 20 agent prompts are not Cai et al.'s tasks; one quantization.
- **Order:** SM8750 after M9-S72 and before M9-S73 (the #34 twin waits for it); SM8650 after M9-S69 (~22:00, S starts it).
- **Board space (blocker, stated now):** the SM8750 has 443 MB free; the file is ~2.3 GB. Running it needs a deletion
  beyond our finished build folders (e.g. a model file G pushed earlier), which needs a human yes first.
- **Naming note (G, 2026-11-18 14:36, before any call of either):** in S's 14:35 order note, "M9-S73 (#30 Phi-3.5-mini
  twin)" means **M9-S74** (driver `run_m9_s74.sh sm8650`). **M9-S73 is #34's SM8750 twin** (`run_m9_s73.sh`,
  SM8750 only). The SM8650 order S fixed stays as written, with S74 in place of S73.

## Order note (2026-11-18 17:16; before any M9-S74, M9-S69, M9-S56 call on the SM8650)
#30 is **M9-S74** (G), so #64 becomes **M9-S75** (registered separately before its first call). SM8650 after M9-S68 (#57):
the Phi GGUF is pushed and its sha256 checked on the board, then **M9-S74 (#30)** → **M9-S69** → M9-S71 (#63) / **M9-S75
(#64)** as built → **M9-S56 (#34)**. M9-S69 waits for run_m9_s74.sh (not s73, which is G's SM8750 #34 twin); M9-S56 waits
for run_m9_s69.sh and run_m9_s7[45].sh. No design, measure or reading changes.

## Amendment M9-S76: the headline result on 100 agent prompts instead of 20, SM8750 (fixed 2026-11-18 18:56, BEFORE any run)
G wrote it (Gagan 18:45: "run something"; the SM8750 is idle while #63 builds and #64's zip is not here). Answers a
weakness in Shubham's list ("small samples, 20 × 5"): every default-vs-fix result on the agent prompts uses the same 20.
- **Requests:** `reports/data/nd_requests.json` (100 dev agent prompts, sha256 b3bf4e05…; its first 20 are the usual
  `nd_m9_first20.json` set, so the 80 others are new to these runs).
- **Arms** (Llama 3.2 3B Q4_0, NPU lane, pinned 99b95488c, 100 prompts × 3 = 300 calls per arm, rep-major, first 2 set
  aside, fresh server, cooling as usual), palindromic: **D_a** (6 threads), **T_a** (3), **T_b**, **D_b**. Driver
  `results/nd/run_m9_s76.sh`; it stops before an arm if another SM8750 driver is running (so #63 / #64 can take the board).
- **Per setting (both passes):** "repeatable": ≤ 1 of 100 prompts varying and share ≥ 0.99 in both; "varies": ≥ 10
  prompts varying in both; else "partly".
- **Reading:** 1 **"the fix holds on 100 prompts"**: T repeatable and D varies or partly; 2 **"the default does not vary
  here"**: D repeatable; 3 **"the fix does not hold on 100 prompts"**: T not repeatable; 4 "other".
- **Measures:** prompts varying (all 100; and the 80 new ones apart), share, odd calls (`bench.nd_stats`), failed / "@",
  median call.
- **Expected (a guess):** 1.
- **Limits:** dev-set prompts from the same agent; 3 calls per prompt per arm (fewer than 5).

## Amendment M9-S77: SM8650 twin of M9-S76 (100 agent prompts) (fixed 2026-11-18 19:18, BEFORE any run)
S wrote it (Shubham: "yes", SM8650 twin of G's M9-S76). **Everything as M9-S76** (requests `reports/data/nd_requests.json`
sha256 b3bf4e05…, 100 prompts × 3 per arm, rep-major, first 2 set aside, fresh server, cooling as usual, palindromic arms,
the same per-setting rules, readings 1–4 and measures), except the chip's settings: **D** = default (4 HVX threads on v75),
**T** = **1 thread** (the SM8650's safe count, M9-S53 / M9-S57), `ANDROID_SERIAL=ab8f6592`, out `results/nd/m9_req100_sm8650`.
Driver `results/nd/run_m9_s77.sh`; waits for M9-S69 and the #64 / #63 twins (M9-S75 / M9-S71); M9-S56 (#34) waits for it.
**Expected (a guess):** 1 "the fix holds on 100 prompts". **Limits:** as M9-S76.

## Amendment M9-S75 (#64): the #49 tool's exact callback inside llama-server (sync + host copy + FNV-1a hash after every l_out-* and result_output), both chips (fixed 2026-11-18 19:20, BEFORE any run)
S designed it (#64 row, 14:46 / 19:08: "please build pin-layerhash on your Mac … register as M9-S75"); G builds and
registers it because S's Docker could not pull the build image.
- **Seen before:** the eval-callback tool with this callback is repeatable on v79 (M9-S61); the server with the per-layer
  sync alone (M9-S67) and with sync + copy (M9-S69) is not. The one thing the tool adds is the hash after each layer.
- **Build `pin-layerhash`:** S's patch `paper_nd/patches/s74_layerhash/0001-*.patch` applied on 99b95488c by G →
  commit **5887f3c45** (tree f0b83a0a…; S's own commit 29cefd385 differs only in committer metadata), `bench/nd_build_m3.sh`
  (pinned image, `HF_UI_VERSION=b11371`). The lane log prints "nd layerhash".
- **Arms** (Llama 3.2 3B Q4_0, NPU lane, **default HVX threads**, 20 agent prompts × 5 = 100 calls, first 2 set aside, fresh
  server, cooling as usual), palindromic: **D_a** (pinned), **H_a**, **H_b**, **D_b**. Driver `results/nd/run_m9_s75.sh
  sm8650|sm8750` (M9-S69's driver with the build swapped). Pushed by sha256 and `--version`; deletes nothing.
- **Validity:** `hwinfo` default threads; H lane logs contain "nd layerhash"; D must vary (share < 0.95 in both).
- **Reading:** 1 **"the tool's callback removes it in the server"**: H share ≥ 0.99 and ≤ 1 prompt varying in both
  passes; 2 **"does not"**: H share < 0.95 in both; 3 **"partly"**: otherwise. Reported beside it: median call H / D.
- **What each reading would mean (S's row):** 1 → a per-layer delay of the hash's size hides the race (fits the wait
  results): a mechanism pointer; 2 → the tool's repeatability comes from outside the callback (fresh process, one
  prompt, its batch settings); 3 → described.
- **Order:** SM8750 after M9-S76; SM8650 per S's order (after M9-S69's current position, S starts it).

## Amendment M9-S71 (#63): a second runtime on the same Qualcomm NPU: ExecuTorch's Qualcomm (QNN HTP) backend, Llama 3.2 1B, SM8750 (fixed 2026-11-18 20:28, BEFORE any run)
G wrote it (Shubham 19:46: "#63 top priority … register M9-S71 (1B, ExecuTorch QNN vs llama.cpp on the same 20 prompts,
default settings, D_a / D_b at least)"). The question: **does run-to-run variation on this NPU appear outside llama.cpp?**
- **Runtime:** ExecuTorch v1.5.1 (tag commit 3b60683), Qualcomm backend, QAIRT 2.42.0.251225 (public SDK). Host build on
  G's Mac in an arm64 Linux container with one local patch (the Python adaptor is built on aarch64 hosts too;
  `paper_nd/patches/s71_executorch_host/`). Android runner `qnn_llama_runner` cross-built with NDK r29 in the pinned
  toolchain image. **Default runtime settings**: nothing changed in how QNN schedules work on the HTP.
- **Model:** Llama 3.2 1B Instruct (`unsloth/Llama-3.2-1B-Instruct` @ 5a8abab4, model.safetensors sha256 1ff795ff…),
  converted to Meta format by `bench/nd_et_convert.py` (RoPE self-test 1.2e-7; tokenizer equal to HF's on 20 / 20 prompts).
  Exported by ExecuTorch's own example (`examples/qualcomm/oss_scripts/llama/llama.py`), documented defaults for this
  model (`Llama3_1BQuantRecipe`: 16-bit activations, 4-bit block weights by default, `static_llm_quant_recipe.py`; wikitext calibration limit 1), `--soc_model SM8750`, `--model_mode kv` (prompt read one
  token per step; the hybrid mode's three graphs need more memory than G's Mac has: killed at 13–19 GB, 18 Nov),
  `--max_seq_len 1024`. The 1B (not the 3B) because the 3B export does not fit either. Calibration never sees the agent prompts.
- **Comparison point (already run, same chip, same prompts):** llama.cpp Llama 3.2 1B Q4_0 at its default 6 HVX threads
  varies on 6 / 20 prompts (M9-S46 D arm); Genie 1B (M9-48) 0 / 20 agent prompts. Different quantization recipes, so
  the comparison is "does each runtime repeat itself", not "do they agree".
- **Calls:** the 20 agent prompts (`nd_m9_first20.json`), each wrapped in the Llama 3 chat template and tokenized on the
  laptop with the verified tokenizer, pushed as token files (`--tokenized_prompt`), `--eval_mode 0` (kv), temperature 0
  (argmax), `--seq_len` = prompt tokens + 60 (the agent's answer cap), **one fresh runner process per call**, no grammar.
- **Record per call:** sha256 of the runner's full logits dump (`--dump_logits_path`, every generated position; hashed
  on the board, then overwritten by the next call) and the output text.
- **Arms:** **D_a**, **D_b** (identical settings, two passes), 20 prompts × 5 = 100 calls each, rep-major, first 2 set
  aside, cooling as usual. A smoke call first (one prompt; it must return text and a logits dump), or nothing is counted.
  Driver `results/nd/run_m9_s71.sh sm8750`.
- **Per pass:** prompts varying (any two calls of a prompt with different logits hashes), odd calls (calls whose hash
  differs from the prompt's most common hash), prompts whose text varies, failed calls, median call time.
- **Reading:** 1 **"repeatable: the variation is llama.cpp's"**: ≤ 1 prompt varying in both passes; 2 **"varies: not
  only llama.cpp"**: ≥ 2 prompts varying in both passes; 3 **"partly"**: otherwise.
- **Expected:** none stated (this is the open question).
- **Limits:** one model (1B), kv mode only, one SoC; a fresh process per call (llama.cpp ran a persistent server);
  ExecuTorch's 16a4w recipe differs from llama.cpp's Q4_0.

## Amendment M9-S78: the #64 layer-hash result on 100 agent prompts, SM8750 (fixed 2026-11-18 22:17, BEFORE any run)
G wrote it (Gagan 22:20: "run something"; the SM8750 is idle while #63 waits for a decision and #66 may not be built
before #63's export, S 22:08). Widens M9-S75 (20 prompts) the way M9-S76 widened the headline result.
- **Build and arms:** as M9-S75 (`pin-layerhash` 5887f3c45, already on the board; pinned 99b95488c for D), default 6
  HVX threads, Llama 3.2 3B Q4_0, palindromic D_a H_a H_b D_b, but the requests are `reports/data/nd_requests.json` (100
  prompts, sha256 b3bf4e05…; first 20 = the usual set) × 3 = 300 calls per arm, first 2 set aside. Driver
  `results/nd/run_m9_s78.sh` (M9-S75's driver with the request file and repeats changed); it stops before an arm if
  the #63 (`run_m9_s71.sh`) driver is running.
- **Reading:** 1 **"the hash callback holds on 100 prompts"**: H ≤ 1 of 100 prompts varying and share ≥ 0.99 in both
  passes; 2 **"does not"**: H ≥ 10 of 100 varying in both; 3 **"partly"**: otherwise. Validity: D varies (≥ 10 of 100 in
  both); H lane logs print "nd layerhash".
- **Measures:** as M9-S76 (prompts varying, all and the 80 new apart; share; odd calls; failed; median call H / D).
- **Expected (a guess):** 1 or 3.
- **Note 1 to M9-S71 (2026-11-18 22:21, before any call; Gagan: "yes do it"):** the 1B's export recipe runs SeqMSE
  (`seq_mse_candidates = 50`, a search over candidate weight scales per layer); its exports were killed for memory in
  the quantize step (19–20.5 GB of G's 21.5 GB Docker VM). **Set to 0 for the 1B** (one line in ExecuTorch's
  `examples/qualcomm/oss_scripts/llama/__init__.py`, source and installed copy; the 3B recipe and every other listed
  model already use 0; local diff in `paper_nd/patches/s71_executorch_host/et_local_changes.patch`). This changes how
  the weights' quantization scales are chosen, not the runtime: QNN's execution on the HTP, the arms, measures and
  readings are unchanged. Model quality may differ slightly from ExecuTorch's 1B default; accuracy is not a measure here.

## Amendment M9-S79 (#65 control): Phi-3.5-mini at `-c 2048` on the SM8750 (fixed 2026-11-18 22:25, BEFORE any run)
S's request (22:22, Shubham approves the context exception **for this control run only**). M9-S74's SM8750 design and
readings unchanged, except every lane runs with `-c 2048` instead of 4096 (whitelisted as the only allowed `-c` value in
`bench/board.py`, appended after the default; test `test_context_override_only_2048_and_after_the_default`, mutation
checked). Question: does the context size change M9-S74's result on this chip (D varies 0.097 / 0.102, 3 threads
1.000 / 1.000)? Lets a later #65 SM8650 run at 2048 (not assigned) be read against the SM8750 at both sizes.
- Arms: D_a (6 threads), T_a (3), T_b, D_b; 20 agent prompts × 5 (the longest is ~790 tokens + 60, inside 2048).
  Driver `results/nd/run_m9_s79.sh` (M9-S74's driver with `ND_LANE_ARGS="-c 2048"`), after M9-S78; steps aside for
  #63 / #66 at an arm boundary.
- Readings as M9-S74; plus a stated comparison: "the context does not change the result" if both readings match M9-S74's.
- Validity: each lane log shows `n_ctx = 2048` (or the server's equivalent context line).

## Amendment M9-S81 (#65): Phi-3.5-mini at `-c 2048` on the SM8650 (fixed 2026-11-18 22:53, BEFORE any run)
Shubham (18 Nov, "yes"): run #65 without waiting for the M9-S79 control. **Design = M9-S74's SM8650 design at `-c 2048`**:
arms D_a (4 threads), T_a (1 thread), W_a, W_b (100 µs wait build pin-swait f7a381369, 4 threads), T_b, D_b; 20 agent prompts
× 5 (`reports/data/nd_m9_first20.json`); model `Phi-3.5-mini-instruct-Q4_0-pure-embq8.gguf` (sha256 952d95c2…, on the board);
every lane `-c 2048` via `ND_LANE_ARGS` (the context exception, now extended by Shubham to this run). At 4096 this model cannot
be mapped on the v75 NPU (M9-S74 SM8650 log). **Readings as M9-S74**, all within this run (same chip, same context): the main
claim needs no control. **Comparison with the SM8750** (M9-S74 at 4096) is stated only after M9-S79 (SM8750 at 2048) is in:
if M9-S79 matches M9-S74, the SM8650 numbers may be set beside the SM8750's; otherwise only within-chip claims.
Driver `results/nd/run_m9_s81.sh sm8650` (M9-S79's driver, SM8650 case); after M9-S77 and #34; steps aside for #63 / #66.
Validity: each lane log shows `n_ctx = 2048`; any arm with no valid call is reported as not run.
## Amendment M9-S80 (#66): #64's per-layer callback with the copy and hash replaced by a plain wait of the same length, both chips (fixed 2026-11-18 23:02, BEFORE any run)
G's proposal (M9-S75 report), Shubham yes 18 Nov 22:08 (#66 row); Gagan 22:52: "start 66".
- **Question:** M9-S75 (sync + host copy + FNV-1a hash after each layer) removes the variation on v79; sync alone (M9-S67)
  and sync + copy (M9-S69) do not. Is it the **time** the hash takes (a delay between layers) or **reading the bytes**?
- **Build `pin-layerwait`** (commit **3bb3dc71b** on 99b95488c; patch `paper_nd/patches/s80_layerwait/`;
  `bench/nd_build_m3.sh`, pinned image, UI b11371): the server asks for every `l_out-*` and `result_output` (sync after
  each, as M9-S75) and then **busy-waits `ggml_nbytes(t) × ns_per_byte`** without reading or copying the tensor.
  `ns_per_byte` is **measured at start-up** on the same CPU (best of 5 timings of a host memcpy + FNV-1a-64 over 16 MiB,
  per byte), so the wait tracks M9-S75's per-layer copy + hash work by size; no constant is chosen by hand. The lane log
  prints "nd layerwait: … X ns per byte".
- **Arms** (Llama 3.2 3B Q4_0, NPU lane, default HVX threads, 20 agent prompts × 5, first 2 set aside, fresh server,
  cooling as usual), palindromic **D_a** (pinned), **W_a**, **W_b**, **D_b**. Driver `results/nd/run_m9_s80.sh sm8650|sm8750`.
- **Validity:** default threads; W lane logs print "nd layerwait"; D varies (share < 0.95 in both). Reported beside it:
  median call W / D against M9-S75's H / D (1.61×), to show the wait's length matches the hash's.
- **Reading:** 1 **"a plain wait removes it: timing between layers"**: W share ≥ 0.99 and ≤ 1 prompt varying in both
  passes; 2 **"a plain wait does not: reading the bytes matters"**: W share < 0.95 in both; 3 **"partly"**: otherwise.
- **Limits:** the start-up calibration measures copy + hash over host memory; M9-S75's copy reads the backend buffer,
  which may cost more or less per byte (the W / D time ratio against 1.61× shows how close it is).
- **Order:** SM8750 at once (top priority with #63, Gagan 22:28): the driver stops the filler M9-S78 in a cooling gap
  (arms resumable) and M9-S79 steps aside; SM8650: S starts it.

## Amendment M9-S82 (#66b): the #66 plain wait scaled to the hash's measured length, SM8750 (fixed 2026-11-19 01:03, BEFORE any run)
G, under Gagan's standing rule (19 Nov 23:21: "keep running the board, don't wait for my decisions"); follows M9-S80's
caveat. M9-S80's start-up calibration gave a wait of ~0.66 s per call where M9-S75's copy + hash took ~1.42 s.
- **Build `pin-layerwait2`** (commit **41ec52f22** = M9-S80's 3bb3dc71b + one change; patch `paper_nd/patches/s82_layerwait2/`):
  the calibrated ns-per-byte is multiplied by **2.139 = (3.740 − 2.320) / (2.973 − 2.309)**, the extra median call time of
  M9-S75 (H − D) over that of M9-S80 (W − D), both SM8750 (DERIVED from those reports, not tuned against this run). Lane log
  prints "nd layerwait2".
- **Arms, measures, validity:** as M9-S80 (D_a W2_a W2_b D_b, 20 agent prompts × 5, default threads). Driver
  `results/nd/run_m9_s82.sh sm8750` (M9-S80's driver with the build swapped), after M9-S79; steps aside for #63.
- **Reading:** 1 **"a wait of the hash's length removes it"**: W2 share ≥ 0.99 and ≤ 1 prompt varying in both; 2 **"does
  not"**: W2 share < 0.95 in both; 3 **"partly"**. Reported beside it: median call W2 / D against M9-S75's H / D (1.61×).
- **Expected:** given M9-S78 and S's full review, a short-arm result may look better than a long session would; stated now.

## Amendment M9-S83 (#67): cap the HVX threads of HMX matmuls only (prompt pass), SM8750 (fixed 2026-11-19 02:34, BEFORE any run)
G, under Gagan's standing rule (don't wait for decisions), on S's lead (3) (`leads_2026-11-19.md`: on v79 reading is flat
from 3 to 6 HVX threads, writing flat from 4; "reading 3 + writing more ≈ default speed, race-free"). The race needs HMX
(≥ 5 rows, M9-37 / M9-S48) and fewer HVX threads (M9-8, M9-35); this asks whether limiting the threads **only where HMX
is used** removes it at less cost than 3 threads everywhere.
- **Build `pin-hmxcap`** (commit **29fde96d6** on 99b95488c; patch `paper_nd/patches/s83_hmxcap/`): in
  `ggml-hexagon.cpp`'s HMX matmul parameter setup, `n_threads = min(session threads, ND_HMX_NHVX)`; every other op (incl.
  the 1-row generation matmuls on HVX) keeps the session's count. `ND_HMX_NHVX` unset = 99b95488c's behaviour. The device
  log prints "nd hmxcap: HMX matmuls use N HVX threads" once. `ND_HMX_NHVX` is whitelisted in `bench/board.py` as 1–8 only
  (test, mutation checked).
- **Cap value: 3** = the SM8750's established safe count (M9-35 / M9-39 tuner choice; not chosen for this run).
- **Arms** (Llama 3.2 3B Q4_0, NPU lane, session default 6 threads, 20 agent prompts × 5, first 2 set aside, cooling as
  usual), palindromic **D_a** (pinned, 6), **C_a** (pin-hmxcap, ND_HMX_NHVX=3), **T_a** (pinned, GGML_HEXAGON_NHVX=3, the
  current fix), **T_b**, **C_b**, **D_b**. Driver `results/nd/run_m9_s83.sh sm8750`, after M9-S82.
- **Validity:** C lane logs print "nd hmxcap: HMX matmuls use 3"; D and T print none; D varies (share < 0.95 both).
- **Reading:** 1 **"the HMX-only cap fixes it, faster than 3 threads"**: C share ≥ 0.99 and ≤ 1 prompt varying in both
  passes and C's median call < T's in both; 2 **"fixes it, not faster"**: C repeatable as in 1, median not lower;
  3 **"does not fix it"**: C share < 0.95 in both; 4 "partly". Median generation and prompt timings (lane log) reported.
- **Expected (a guess):** 1 or 2 (the race needs HMX; generation does not use it). Low confidence on speed.
- **Limits:** one cap value, one chip (v75 would use 1, not registered here), short arms (S's review: long sessions can
  differ; a 300-call follow-up if this reads 1).

## Amendment M9-S84 (2.5 + 1.3): heat or session age? Cooling pauses against restarts on the 75 µs wait build, SM8650 (fixed 2026-11-19 03:53, BEFORE any run)
S, Shubham's go-ahead (19 Nov, "start your earlier plan"). **Seen before:** M9-S56 (#34): the 75 µs build (7822f2ca6) had
0 odd calls in calls 1–100 in both arms and 42 / 17 after; the re-check (`review_recheck_2026-11-19.md` 4.3) found heat and
session age both associated with the race, and an onset that followed call count in the 100 µs build on v79.
- **Build 7822f2ca6** (`pin-swait75`), Llama 3.2 3B Q4_0, 4 HVX threads, `nd_m9_first20.json`, **15 passes × 20 = 300 calls
  per arm**, three conditions:
  - **B, back to back:** one server start, 15 passes without pause;
  - **P, cooling pauses:** one server start; before every pass after the first, wait until cpu_max_c ≤ 35.1 °C (server
    kept running, no minimum wait);
  - **R, restarts:** back to back, server stopped and started again after every 3 passes (5 starts, 60 calls each).
  Order **B_a P_a R_a R_b P_b B_b**; between arms the usual cooling (≥ 10 min and ≤ 35.1 °C). Driver `results/nd/run_m9_s84.sh`
  with `bench/nd_probs_s83.py` (the branch's `bench/nd_probs.py` at 2e21350d, sha256 6c0a26e74bf5806e…).
- **Date (3.3):** first, one server start with no model call except `POST /apply-template`, rendering prompt 0 with and
  without `chat_template_kwargs` {"date_string": "26 Jul 2024"}. If the pinned date appears and the board's date does not,
  every arm sets `ND_DATE_STRING="26 Jul 2024"`; otherwise no arm does. Reported either way.
- **Logged per pass:** cpu_max_c and the NPU zone (`bench.board temp`), each CPU's `scaling_cur_freq`, the server main thread's
  last CPU (2.8); per call: prompt and generation time from the lane logs (one per server start).
- **Measure:** odd calls by `bench.nd_tune.odd_calls` with the **first 2 calls after every server start set aside** (B, P: 2;
  R: 10), pooled per condition over its two arms (b, p, r); also odd calls in calls 1–100 against 101–300, failed calls,
  median call.
- **Validity:** `hwinfo: threads 4` and 7822f2ca6 in every lane log (each R segment); **b ≥ 10** (B must vary), else
  "no reading: B too clean".
- **Reading:** 1 **"heat"**: p ≤ b / 4 and r ≥ b / 2; 2 **"session age"**: r ≤ b / 4 and p ≥ b / 2; 3 **"both help"**:
  p ≤ b / 2 and r ≤ b / 2 and neither 1 nor 2; 4 **"neither"**: p ≥ b / 2 and r ≥ b / 2; 5 **"mixed"**: otherwise.
  Also reported: **r = 0 → "restarting every 60 calls keeps the 75 µs build repeatable over 300 calls"** (1.3).
- **Expected (a guess):** 2 or 3. Low confidence.
- **Limits:** one build, one chip, 300-call arms; P's pauses also idle the NPU, so heat and idle time are tangled in P;
  R also resets the server's memory state, so "session age" means "anything a restart resets".
- **Order on the SM8650 (Shubham's rule, 19 Nov: no idle board while a build is missing):** after M9-S81; if M9-S85's
  package is on the laptop when M9-S81 ends, M9-S85 runs first and M9-S84 after it. No arm starts after 2026-11-19 19:00
  (board midnight ≈ 20:50 laptop time).

## Amendment M9-S85 (1.2, v75): M9-S83's HMX-only thread cap on the SM8650, cap 1 (fixed 2026-11-19 03:53, BEFORE any run)
S, the v75 twin of G's M9-S83 (#67). **Build `pin-hmxcap`**: G's patch (`paper_nd/patches/s83_hmxcap/`) on 99b95488c, built
on S's laptop (its own commit id, recorded in `results/nd/m9_s85_build.txt` with the check that its diff equals G's patch)
or G's package (29fde96d6), whichever reaches the laptop first; it must carry `libggml-htp-v75.so` and print its recorded
commit.
- **Cap 1** = the SM8650's established safe count (M9-S39 tuner: 1 thread); session default 4 threads.
- **Arms** (Llama 3.2 3B Q4_0, 20 agent prompts × 5, first 2 set aside, cooling as usual), palindromic **D_a** (pinned, 4),
  **C_a** (pin-hmxcap, `ND_HMX_NHVX=1`), **T_a** (pinned, `GGML_HEXAGON_NHVX=1`, the current fix), **T_b**, **C_b**, **D_b**.
  Driver `results/nd/run_m9_s85.sh` (G's `run_m9_s83.sh` with v75 values).
- **Validity and reading:** as M9-S83: 1 **"fixes it, faster than 1 thread"**: C share ≥ 0.99 and ≤ 1 prompt varying in both
  passes and C's median call < T's in both; 2 "fixes it, not faster"; 3 "does not fix it": C share < 0.95 in both;
  4 "partly". Prompt and generation timings from the lane logs reported.
- **Expected (a guess):** 1 (writing at 4 threads is 2.3× faster than at 1 on v75; the race needs HMX).
- **Date:** the same request path as M9-S83 (no date pin), so the twins match (decision taken: twin fidelity over 3.3's
  "new registrations pin the date"); no arm starts between 20:20 and 21:00 laptop time.
- **Order:** see M9-S84; if the package is not on the laptop when its turn comes, M9-S84 runs and M9-S85 follows it.
- **Limits:** one cap value; short arms (a 300-call follow-up if it reads 1).

## Amendment M9-S86 (2.5 + 1.3, v79): M9-S84's heat-or-session-age test with the 100 µs wait build on the SM8750 (fixed 2026-11-19 04:05, BEFORE any run)
G, Shubham's suggestion (2) for the SM8750 after M9-S83 (TASKS 03:55), taken under Gagan's standing rule (no idle board).
**Seen before:** M9-44 (100 µs, `pin-swait` f7a381369, 6 threads, SM8750): odd calls appeared mainly after ~100 calls.
**Design: M9-S84 unchanged except:** board SM8750 (serial 1d9c8f40), **build `pin-swait` f7a381369** (100 µs, already on the
board from M9-44: verified file by file against the laptop package by sha256 and `--version`, **not pushed, not deleted**),
**6 HVX threads (default)**, cooling **≤ 36.0 °C** (pauses in P and between arms, ≥ 10 min between arms), output
`results/nd/m9_heatage_sm8750/`. Same 20 prompts × 15 passes = 300 calls per arm; conditions B / P / R; order
B_a P_a R_a R_b P_b B_b; the same 3.3 date check first (arms pin "26 Jul 2024" only if `/apply-template` honours it);
the same per-pass logging; the same client `bench/nd_probs_s83.py`; the same measure (odd calls with the first 2 after
every server start set aside, pooled per condition: b, p, r; also calls 1–100 against 101–300).
- **Validity:** `hwinfo: threads 6` and f7a381369 in every lane log (each R segment); **b ≥ 10**, else "no reading: B too clean".
- **Reading:** as M9-S84 (1 heat, 2 session age, 3 both help, 4 neither, 5 mixed; and "r = 0 → restarting every 60 calls
  keeps the 100 µs build repeatable over 300 calls").
- **Expected (a guess):** 2 or 3, low confidence; b may fall short of 10 (M9-44's rate was low), which gives no reading.
- **Order:** SM8750, after M9-S83. Driver `results/nd/run_m9_s86.sh`. No arm starts after 2026-11-19 19:00 (board midnight
  ≈ 20:27 laptop time).

## Amendment M9-S87 (2.9 / fallback): does the 1-thread fix hold under background CPU load? SM8650 twin of M9-49 (fixed 2026-11-19 04:19, BEFORE any run)
S, Shubham's request (19 Nov ~04:20): a no-build item queued after M9-S84 so the SM8650 never idles if a build or an
AirDrop fails. **Seen before:** M9-49 (SM8750, 3 threads): 0 / 596 odd under load. The SM8650's fix is 1 thread
(M9-S39); it has never been tested under load.
- **Arms** (Llama 3.2 3B Q4_0, pinned 99b95488c, NPU lane at `GGML_HEXAGON_NHVX=1`, `nd_m9_first20.json` × 15 = 300 calls per
  arm, first 2 set aside), palindromic **Q_a** (quiet), **L_a** (load), **L_b** (load), **Q_b** (quiet). Load = M9-49's: a
  second llama-server on the CPU lane (same model, pinned package) answering a continuous request loop for the whole arm.
  Cooling ≥ 10 min and ≤ 35.1 °C. Driver `results/nd/run_m9_s87.sh` (G's `run_m9_49.sh` with SM8650 values), after M9-S84.
- **Validity:** `hwinfo: threads 1` in every NPU lane log; ≥ 10 load calls during each L arm.
- **Measure:** odd calls (`bench.nd_tune.odd_calls`) pooled over L_a and L_b (596), and over Q_a and Q_b; failed calls; median.
- **Reading:** 1 **"the fix holds under load"**: 0 pooled odd in L; 2 **"rare under load"**: 1–2; 3 **"load breaks it"**: ≥ 3.
  The quiet arms' odd calls are reported first (the 1-thread "first occurrence" quirk, M9-S55's T1, is known).
- **Expected:** 1.
- **Limits:** one load type, 300-call arms; no arm starts between 20:20 and 21:00 laptop time; none after 2026-11-20 12:00.

## Amendment M9-S88 (1.1 / 1.2): cap the HVX threads of every op in reading-pass graphs (`pin-readcap`), both chips (fixed 2026-11-19 05:00, BEFORE any run)
S, Shubham's plan (19 Nov: builds on S's laptop). **Seen before:** M9-S83 (G, SM8750): capping only the HMX matmuls at 3
does not fix it (C 18 / 20 varying in both passes; 3 threads everywhere 0 / 20); the re-check (`leads_2026-11-19.md` §3):
on v79 reading is flat from 3 to 6 threads and writing flat from 4.
- **Build `pin-readcap`** (commit **14a6d2363** on 99b95488c; patch `paper_nd/patches/s88_readcap/`; built on S's laptop with
  `bench/nd_build_m3.sh`): in `ggml_backend_hexagon_graph_compute`, a graph with any matmul of ≥ 5 rows (the HMX switch,
  M9-37) is a reading-pass graph; while it is set up and queued, `sess->n_threads = min(session, ND_READ_NHVX)`, so every
  op whose parameters the host computes (HMX and HVX matmuls, fused matmuls, binary, unary / norm, rope, softmax, flash
  attention, get / set rows) gets the cap; restored on every return. 1-row generation graphs keep the session's count.
  **Not covered:** ops the NPU runs with its full pool regardless of the host (`act-ops`, `cpy-ops`, …). `ND_READ_NHVX`
  unset = 99b95488c's behaviour; whitelisted 1–8 in `bench/board.py` (test + mutation check). The device log prints
  "nd readcap: reading-pass graphs use N HVX threads" once.
- **Cap** = each chip's established safe count: **1 on the SM8650** (M9-S39), **3 on the SM8750** (M9-35 / M9-39).
- **Arms** (Llama 3.2 3B Q4_0, NPU lane, session default threads, 20 agent prompts × 5, first 2 set aside, cooling as usual),
  palindromic **D_a** (pinned, default), **C_a** (pin-readcap, cap), **T_a** (pinned, `GGML_HEXAGON_NHVX` = cap), **T_b**, **C_b**,
  **D_b**. Driver `results/nd/run_m9_s88.sh sm8650|sm8750` (G's `run_m9_s83.sh` with the read cap).
- **Validity:** C lane logs print "nd readcap: reading-pass graphs use <cap>"; default threads in every arm; D varies.
- **Reading (as M9-S83):** 1 **"the reading-pass cap fixes it, faster than the full cap"**: C share ≥ 0.99 and ≤ 1 prompt
  varying in both passes and C's median call < T's in both; 2 "fixes it, not faster"; 3 "does not fix it": C share < 0.95
  in both; 4 "partly". Reported beside it: per-arm prompt ms / token and generation tok / s (lane logs; C's reading should
  match T's and its writing D's if the cap acts as built) and "@" / failed calls (SM8750).
- **Expected (a guess):** 1 or 3. If 3, the remaining suspects are the ops the host does not parameterise (`act`, `cpy`).
- **Order (order note for M9-S84 and M9-S87, before any of their calls):** SM8650: after M9-S85, **before M9-S84** if the
  package is ready when M9-S85 ends (it is the more important item), else after M9-S84; M9-S87 last. SM8750: G's call (the
  package reaches G by AirDrop). No arm starts between 20:20 and 21:00 laptop time, none after 2026-11-20 12:00.

## Amendment M9-S89 (no-build fallback, SM8750): the 3-thread fix over 300 calls per arm with the date pinned (fixed 2026-11-19 07:26, BEFORE any run)
G, on S's 04:19 ask (a no-build item while `pin-readcap` waits for the morning AirDrop), under Gagan's no-idle rule.
**Why:** M9-S86 shows the 100 µs wait build turning on only after call 100 in back-to-back arms; the paper's fix (3 HVX
threads) has 300-call arms only from before the date pin existed (M9-44 T3, date unpinned). This checks that the fix stays
at 0 over long back-to-back sessions with the date pinned (3.3), so date lines cannot hide or fake a late shift.
- **Arms:** T_a, T_b: pinned 99b95488c, `GGML_HEXAGON_NHVX=3`, `ND_DATE_STRING="26 Jul 2024"` (honoured on this board:
  M9-S86 date check), Llama 3.2 3B Q4_0, `nd_m9_first20.json` × 15 = 300 calls per arm, back to back in one server start
  per arm (`bench/nd_queue.sh`, REPS=15); cooling ≥ 10 min and ≤ 36.0 °C before each arm. No push, no deletion.
- **Measure:** odd calls (`bench.nd_tune.odd_calls`, first 2 set aside), pooled over both arms (596 calls); also prompts
  varying, share, failed / "@", median call.
- **Validity:** `hwinfo: threads 3` in both lane logs; every row carries the pinned date string.
- **Reading:** 1 **"the fix holds over 300 calls with the date pinned"**: 0 pooled odd calls (95 % upper bound 0.5 % per
  call); 2 **"rare late differences"**: 1–5; 3 **"does not hold"**: > 5.
- **Expected:** 1. **Order:** SM8750 after M9-S86, before M9-S88 (`pin-readcap`, S's driver, waits for its package).
  Driver `results/nd/run_m9_s89.sh`. No arm starts after 2026-11-19 19:00.

## Amendment M9-S90 (1.2, v79): M9-S83's HMX-only cap at 1 thread on the SM8750 (fixed 2026-11-19 10:10, BEFORE any run)
G. **Seen before:** S's M9-S85 (v75): HMX cap 1 fixes it (0 / 0 varying) at 1.06× the default's call time, against 2.0×
for 1 thread everywhere; G's M9-S83 (v79): HMX cap **3** does not fix it (18 / 18). Cap 1 was never run on v79; this asks
whether the v79 race also leaves when the HMX phase runs on one HVX thread.
- **Design: M9-S83 unchanged except `ND_HMX_NHVX=1`** in the C arms (`pin-hmxcap` 29fde96d6, pushed and checked by sha256
  and `--version` as in M9-S83; nothing deleted). Arms D_a C_a T_a T_b C_b D_b (D pinned 6 threads, C pin-hmxcap cap 1 /
  rest 6, T pinned 3 threads), 20 agent prompts × 5, cooling ≤ 36.0 °C and ≥ 10 min, **date pinned** (`ND_DATE_STRING="26 Jul
  2024"`). Output `results/nd/m9_hmxcap1_sm8750/`.
- **Validity:** C lane logs print "nd hmxcap: HMX matmuls use 1 HVX threads"; D varies (share < 0.95 both).
- **Reading:** as M9-S83: 1 "fixes it, faster than 3 threads" (C share ≥ 0.99 and ≤ 1 prompt varying in both passes and
  C's median call < T's in both); 2 "fixes it, not faster"; 3 "does not fix it" (C share < 0.95 in both); 4 "partly".
  Prompt-pass ms / token, generation tok / s and "@" per arm reported.
- **Expected (a guess):** 3 (M9-S83 suggests the v79 race is not in the HMX phase alone). Low confidence.
- **Order:** SM8750 after M9-S89; then M9-S86's last two arms; then M9-S88. Driver `results/nd/run_m9_s90.sh`.

## Amendment M9-S91 (3.4 / F12, laptop only): does the board date alone flip the same prompts that F12 calls "per-boot CPU answers"? (fixed 2026-11-19 10:14, BEFORE any call)
S. **Post hoc evidence that motivates it (already seen, so this run is a cause check, not a discovery):** each lane log
prints the template example with the board date at start-up. m1 CPU boot 1 (s1–s3) 20 Sep 2023, boot 2 (s4–s5) 21 Sep,
boot 3 (s6) 20 Sep; s1 vs s4 differ on 25 / 100 prompts, s1 vs s6 (another boot, same date) on 0. m4 CPU s1 21 Sep vs
s2 20 Sep: 25 / 100. In m8b cpu_s1 the slot-reuse line ("checking sim", tokens shared with the previous prompt) drops
from 62 to 19 at call 60 (token 19 is the day token of "Today Date: "; checked by tokenizing the template with both
dates), and the 22 differing replies are all before call 60.
- **Run:** laptop only, no board. Homebrew `llama-server` (build 11429, d81235049; `common/chat.cpp` byte-identical to
  99b95488c, so date rendering is the same code) on the CPU (`-ngl 0`, `--jinja`, `-c 4096 -np 1`, port 8095), same GGUF
  (sha256 5aa3ece5…). `bench.nd_probs run reports/data/nd_requests.json` (m1's 100 prompts, temperature 0, seed 0,
  grammar on), 1 rep per date, `ND_DATE_STRING` = "20 Sep 2023" then "21 Sep 2023", then "20 Sep 2023" again (control).
- **Sets:** B = the 25 prompts whose reply differs between m1 CPU s1 and s4 on the board; H = prompts whose laptop reply
  differs between the two dates; C = prompts whose laptop reply differs between the two 20 Sep passes.
- **Validity:** C = 0 (the laptop CPU repeats itself); otherwise unreadable.
- **Reading:** 1 "the date is the cause of F12": |H| ≥ 10 and |H ∩ B| ≥ 0.6 · min(|H|, |B|); 2 "the date changes laptop
  replies, but on other prompts" (|H| ≥ 10, overlap below that); 3 "the date barely moves laptop replies" (|H| < 10).
  The laptop's CPU arithmetic is not the board's, so reading 2 or 3 does not refute the board pattern; reading 1 confirms
  the mechanism (same prompts are date-sensitive on another machine).
- **Expected (a guess):** 1.
- **Limits:** different CPU and kernels from the board; one rep per date (justified only if C = 0).
- **Correction before any call (2026-11-19 10:17):** the laptop's copy of the GGUF (`~/fieldmind-build/gguf/…-pure-embq8.gguf`,
  rebuilt 11 Nov 20:02) has sha256 **dace5753…0e37**, not the board's 5aa3ece5…; why the bytes differ is not checked.
  M9-S91 uses the laptop copy (the board is mid-run; pulling 2 GB over USB would load its CPU). One more limit: a different
  file as well as a different CPU. Readings unchanged.
- **Time correction (appended 2026-11-19 10:15, laptop clock):** M9-S91's heading says "fixed 10:14" and its correction says
  "10:17"; both were written without reading the clock. The commits are the record: registration e8c9061c at 10:12:15,
  correction e4ac5729 at 10:13:00; the first M9-S91 call was sent at 10:13:08 (after both).

## Order note (Shubham, 2026-11-19 10:23, before any call of the items named): SM8650 queue re-ordered
Shubham approved: after M9-S88 the SM8650 runs **M9-S92** (1.2b, below), then 7.1 (the agent, default vs fix) and 7.5 (long
prompts), each registered before its first call, then M9-S87. **M9-S84 does not run on 19 Nov** (it cannot finish before its
registered 19:00 cut-off behind these); a new time window will be appended here before any M9-S84 call. Nothing about
M9-S84's arms or readings changes.

## Amendment M9-S92 (1.2b, v75): M9-S85's HMX-only cap at 300 calls per arm (fixed 2026-11-19 10:23, BEFORE any run)
S, the follow-up M9-S85 registered ("a 300-call follow-up if it reads 1"; it read 1). Build **pin-hmxcap 29fde96d6** (G's
package, the one M9-S85 used; push checked by sha256 and `--version`), SM8650 `ab8f6592`.
- **Arms** (Llama 3.2 3B Q4_0, the 20 agent prompts, NPU lane, cooling as usual): **D_a** pinned 99b95488c at 4 threads,
  20 × 5; **C_a** pin-hmxcap `ND_HMX_NHVX=1`, **20 × 15 = 300 calls**; **C_b** the same; **D_b** as D_a. One server start per arm.
- **Date pinned (3.3):** a one-start `/apply-template` check first (as M9-S84's driver); if the board honours
  `chat_template_kwargs`, every arm sends `date_string` "26 Jul 2024" (rows record it); if not, all arms run unpinned and
  no arm starts between 20:20 and 21:00 laptop time. Same for all four arms either way.
- **Measures** (first 2 calls of each arm set aside, as M9-S85): prompts varying (records = token ids + IEEE-754 bytes of
  the log-probs), share bit-identical, odd calls (`bench.nd_tune.odd_calls`), "@" replies, failed calls, median call,
  reading and writing tok / s from the lane log.
- **Validity:** D varies in both D arms (share < 0.95); both C lane logs print "nd hmxcap … ND_HMX_NHVX=1"; `hwinfo` 4 threads
  in every arm. Otherwise unreadable.
- **Reading:** 1 **"the cap holds over 300 calls"**: in both C arms 0 prompts varying, 0 odd calls and 0 "@"; 2 **"holds
  except rare outliers"**: ≤ 1 prompt varying and ≤ 2 odd calls in each C arm; 3 **"fails at scale"**: ≥ 2 prompts varying in
  either C arm.
- **Expected (a guess):** 1 (M9-S85 C: 0 / 0 varying over 2 × 100).
- **Limits:** one chip; one cap value; 300 calls per arm is still small against a rare event (at 0 / 600 the 95 % upper bound
  on the per-call rate is about 0.5 %).
- **Driver:** `results/nd/run_m9_s92.sh`.

## Amendment M9-S93 (7.1 / B1, v75): the agent itself at the default vs the 1-thread fix, date pinned (fixed 2026-11-19 10:30, BEFORE any run)
S, Gagan's breadth item B1 (TASKS 19 Nov 09:07), Shubham's SM8650 order (10:23). Question: with the fix, does the agent
make the same decisions on identical runs, and what does the fix cost it?
- **System:** exactly m6's (`reports/nd/m6_decisions_prereg.md`): `scripts/benchmark.sh <name> <episodes> --overlay
  configs/bev_ideas.yaml --merge-rule hybrid --plain` (multi-agent, lockstep, backend llamaserver; NPU lane Llama 3.2 3B
  Q4_0 `5aa3ece5…`, CPU lane gemma-3-1b, bev-decide loaded as in m6, where it took no calls); the runner's own cooling
  (`--cool-margin 5`, `--cool-max 900`). Pinned build 99b95488c. Agent code as on `nd-paper`, plus two switches that
  are off by default: `ND_DATE_STRING` (the backend sends `chat_template_kwargs.date_string`) and `ND_LANE_ENV`
  (whitelisted settings for the NPU lane only).
- **Episodes:** m6's 18 dev episodes (16 fault, 2 normal), same list and order.
- **Arms**, palindromic: **D_a** default (4 HVX threads), **F_a** fix (`GGML_HEXAGON_NHVX=1` on the NPU lane), **F_b**, **D_b**.
  Every arm pins the date "26 Jul 2024" if a one-start `/apply-template` check on the board shows it is honoured; else all
  four arms run unpinned and no arm starts between 20:20 and 21:00 laptop time. Between arms: ≥ 10 min and ≤ 35.1 °C.
- **Analysis:** `bench/nd_decisions.py` unchanged, as m6: D_a vs D_b, F_a vs F_b (each the identical-request pair),
  aligned ticks only, levels reply, reply rank-1, published top cause, top 3, actions, right vs wrong, state, escalation;
  recorded rule hybrid (must replay faithfully). Also D vs F across arms (reported, not part of a reading). Cost: per-episode
  wall time, model-call latency median and p95, tick p95, NPU lane per arm.
- **Validity:** D_a vs D_b reply text differs on ≥ 1 % of aligned ticks (the race is present; m6: 8.5 %); every F
  episode's lanes file shows `hwinfo: threads 1` for the NPU lane, every D episode 4; ≥ 50 % of ticks aligned in both
  pairs; 0 unusable model calls (or the episode is rerun once with `--again` and the first run kept as a file).
- **Reading:** 1 **"with the fix the agent repeats itself"**: F_a vs F_b differ on 0 aligned ticks at every level, reply
  text included; 2 **"same decisions, some reply differences"**: F reply text differs on > 0 ticks but every decision level
  (rank-1 case onward) is 0; 3 **"the fix does not make the agent repeatable"**: F differs at any decision level.
- **Expected (a guess):** 1 (m9: 1 thread gives share 1.000 on these agent prompts).
- **Limits:** one chip, one boot; 18 dev episodes; the decision-level effect at default is rare (m6: 7 / 3,559 ticks), so
  the D pair may show 0 decision changes by chance; the CPU lane (gemma) is not the subject.
- **Driver:** `results/nd/run_m9_s93.sh`; arm folders `results/benchmarks/m9s93_<arm>`, copied to
  `results/nd/m9_agent_sm8650/`.

## Amendment M9-S94 (7.5 / B3, v75): long prompts and multi-turn chats, default vs the 1-thread fix, date pinned (fixed 2026-11-19 10:33, BEFORE any run)
S, Gagan's breadth item B3, Shubham's SM8650 order. Question: does the race reach (and the fix hold on) prompts 3–4× longer
than the agent's, and chats whose prompt holds an earlier answer?
- **Sets** (built by `bench/nd_make_75.py`, committed with this registration, from files already in the repo):
  **L** = `reports/data/nd_long27.json`: FaultExplainer's 27 TEP prompts (9 requests × forms eval / eval_noleak / app,
  `ext_faultexplainer_requests.json` from `fe-baseline` e3a8f126, sha256 690dbc18…), 9.7–10.3 k characters each (≈ 2.5 k
  tokens, as M9-25 logged), answer cap 60, no grammar. **M** = `reports/data/nd_multiturn20.json`: the 20 agent prompts of
  `nd_m9_first20.json` as a two-turn chat (prompt; the reply saved for it in run bevideas_A1 as the assistant turn; a fixed
  follow-up "Check your answer once more against the facts above and give it again in the same format."), cap 60, the
  request's own grammar. `bench.nd_probs` sends a request's own `messages` when present (test added).
- **Arms**, palindromic, Llama 3.2 3B Q4_0, pinned build 99b95488c, NPU lane: **D_a** default (4 HVX threads), **F_a**
  `GGML_HEXAGON_NHVX=1`, **F_b**, **D_b**. Each arm runs L then M (one fresh server per set, `bench/nd_queue.sh`, 5 reps,
  cooling ≥ 10 min and ≤ 35.1 °C before each set). Date pinned "26 Jul 2024" if the one-start `/apply-template` check shows
  it is honoured (else unpinned for all arms and no set starts 20:20–21:00).
- **Measures, per arm and set** (first 2 calls set aside): prompts varying (token ids + IEEE-754 bytes of the log-probs),
  share bit-identical, odd calls, calls with a null log-prob ("@"), failed calls, median call, reading / writing tok / s and
  prompt tokens from the lane log.
- **Validity, per set:** D varies in both D arms (share < 0.95); `hwinfo` threads 4 in D and 1 in F. A set whose D does not
  vary is reported but gives no fix reading.
- **Reading, per set (L and M separately):** 1 **"the fix holds"**: both F arms share ≥ 0.99, 0 prompts varying, 0 null
  log-probs; 2 **"holds except rare outliers"**: ≤ 1 prompt varying per F arm; 3 **"fails on this shape"**: ≥ 2 varying in
  either F arm.
- **Expected (a guess):** 1 for both. Also expected, not a reading: D on L varies on more prompts than on the agent prompts
  (longer prompts, more positions), and "@" may appear at default on L (M9-25 on v79: 95 / 108 garbage on these prompts).
- **Limits:** one chip; answers capped at 60 tokens (FaultExplainer's own answers are long, M9-25 used 1,400); one fixed
  assistant turn.
- **Driver:** `results/nd/run_m9_s94.sh`; folder `results/nd/m9_longprompt_sm8650/`.
- **Run note (appended 2026-11-19 10:42, laptop clock):** S stopped M9-S91 at 10:40 after pass a (100 / 100 calls) and 17 calls of pass b.
  S's laptop server was started without `--cache-ram 0` (the lanes' rule, CLAUDE.md); its host prompt cache grew to 11 GB
  and drove the 8 GB laptop to 13.4 GB of swap and 2.0 GB of free disk while the SM8650 driver ran on the same laptop. Files
  kept (renamed `stopped_a.jsonl`, `stopped_b.jsonl`, scratchpad). Not scored. M9-S91 is rerun from pass a with
  `--cache-ram 0` added (the only change; it does not touch the request or the model's arithmetic: `cache_prompt` is off).

## Amendment M9-S95 (7.1 / B1, v79): the SM8750 twin of M9-S93, the agent at the default vs the 3-thread fix, date pinned (fixed 2026-11-19 10:41, BEFORE any run)
G, Shubham's suggested SM8750 order (TASKS 10:23: "M9-S89 → M9-S90 → M9-S88 → 7.1 → …"). **M9-S93 unchanged except:** board
SM8750 (serial 1d9c8f40), **default 6 HVX threads, fix `GGML_HEXAGON_NHVX=3`** (the v79 safe count), cooling ≤ 36.0 °C and
≥ 10 min between arms, arm folders `results/benchmarks/m9s95_<arm>` copied to `results/nd/m9_agent_sm8750/`. Same system
(m6's, `--overlay configs/bev_ideas.yaml --merge-rule hybrid --plain`), same 18 dev episodes and order, same arms D_a F_a F_b
D_b, same date check and pin, same analysis (`bench/nd_decisions.py`), validity (lanes files show `hwinfo: threads 3` in F,
6 in D), readings (1 "with the fix the agent repeats itself", 2 "same decisions, some reply differences", 3 "the fix does
not make the agent repeatable") and limits. Both lanes' model files are on the board (Llama 3.2 3B, gemma-3-1b).
- **Expected (a guess):** 1. **Order:** SM8750 after M9-S88; M9-S86's last two arms after it. Driver `results/nd/run_m9_s95.sh`.
- **Run note (appended 2026-11-19 11:32, laptop clock):** rerun 1 (with `--cache-ram 0`, started 10:58) was stopped at ~11:30 when
  S's Claude session restarted (it ran as a session job): pass a 100 / 100 ok, pass b 13 calls; kept as `rerun1_a.jsonl`,
  `rerun1_b.jsonl`. A leftover `c.jsonl` from the first stopped run (100 connection errors at 10:40, server already down) is kept
  as `stopped_c_errors.jsonl`. Rerun 2 started 11:32 detached (nohup), same command, all three passes from a fresh server.
  Not scored before it ends.

## Amendment M9-S96 (B6 / 7.8, v73): a third chip: the OnePlus Open phone (Snapdragon 8 Gen 2, SM8550, Hexagon v73), default vs the two fixes (fixed 2026-11-19 16:06, BEFORE any model call)
G, Gagan's phone (serial 8b898790, CPH2551, Android 16, 16 GB), the TA's "across chips" (19 Nov 12:07) and breadth item 7.8.
**Seen before:** m1c (iQOO SM8735, v73): llama.cpp's NPU output was garbage on every build (llama.cpp #29473: some lower v73
parts lack FP16 HMX). The SM8550 is the flagship v73; whether its NPU path works is the first question.
- **Files (pushed and checked before this registration, no model call):** pinned 99b95488c package (26 / 26 files equal by
  sha256, `--version` 99b95488c) at `/data/local/tmp/llm/llama.cpp`; `pin-hmxcap` 29fde96d6 (26 / 26, `--version` 29fde96d6)
  at `/data/local/tmp/llm/nd_m3/pin-hmxcap`; Llama 3.2 3B Q4_0 sha256 5aa3ece5… (= CANDIDATES). A first push of a different
  laptop copy (dace5753…) was replaced before any call.
- **Arms**, palindromic, 20 agent prompts × 5 (`nd_m9_first20.json`, `bench.nd_probs`), date pinned (`ND_DATE_STRING="26 Jul 2024"`):
  **D_a** pinned, default HVX threads (as `hwinfo` reports on v73); **C_a** pin-hmxcap, `ND_HMX_NHVX=1`; **T_a** pinned,
  `GGML_HEXAGON_NHVX=1`; **T_b**; **C_b**; **D_b**. Laptop port 8090 (`ND_HOST_PORT_OFFSET=10`) so the SM8750's 8080 is untouched.
- **Cooling:** ≥ 10 min between arms and cpu_max_c ≤ **45.0 °C** (the phone read 43.0 °C idle while charging at 16:04; the dev
  kits' 36.0 °C is not reachable on a charging phone). Phone in airplane / do-not-disturb, charging, not used.
- **Stop check after D_a (decides only whether to continue):** if > 50 % of D_a's calls fail or the median chosen-token
  log-prob over D_a is below −3.0 (between m1c's broken medians −6.6 … −17.7 and 0), the NPU path is called **broken on
  this v73** (as m1c), the other arms are not run, and that is the result.
- **Readings** (prompts varying, first 2 calls set aside): 0 **"NPU path broken"** (stop check); 4 **"no race at the default"**:
  D share ≥ 0.99 and ≤ 1 prompt varying in both D arms; else (D varies): 1 **"both fixes remove it"**: C and T each ≤ 1 prompt
  varying and share ≥ 0.99 in both passes; 2 **"T fixes it, C does not"**; 3 **"neither fixes it"**; 5 other.
- **Reported:** hwinfo threads, prompt-pass ms / token, generation tok / s, failed / "@", median call, temperatures; cost C / D, T / D.
- **Expected (a guess):** 0 or 1, low confidence. **Limits:** one phone, one boot, a consumer device (background services).
- **Driver** `results/nd/run_m9_s96.sh`; output `results/nd/m9_v73_sm8550/`. Runs alongside the SM8750 (separate USB, separate port).
- **M9-S96 note 1 (fixed 2026-11-19 16:18, before any further call):** the first D_a (3B, 16:17) did **not** run: the phone's
  server aborted at start-up (`ggml-hex: HTP0 buffer mapping failed … size 934678528 … fastrpc_mmap failed`; hwinfo threads 4,
  hvx 4, hmx 1, vtcm 8 MB), so all 100 calls failed in 6 s against no server, and the stop check wrongly printed "broken".
  This is a **mapping limit, not wrong output** (as S's Phi at 4096 on v75). Its files are kept as `D_a_3B_mapfail.*`. **Change:**
  every arm uses **Llama 3.2 1B Q4_0** (e98128a5…, in CANDIDATES; the M9-48 / M9-S46 model) at the usual `-c 4096`; if 1B
  also cannot map, the result is "the 3B and 1B cannot be mapped on this phone's NPU at 4096" and nothing else runs. The
  driver now stops (no scoring) when a server is not healthy, and the stop check applies only to a healthy server. All
  else as registered. 3B on this phone would need `-c 2048` (a human-rule exception; not asked).

## Amendment M9-S97 (1B across chips, long and hot): Llama 3.2 1B at the default vs the HMX-only cap, 300 calls back to back per arm, SM8550 phone and SM8750 (fixed 2026-11-19 18:14, BEFORE any run)
G, Gagan's go-ahead (19 Nov ~17:50) after M9-S96 (phone, 1B: default 0 / 20 varying in D_a, a short arm that reached 57 °C).
**Question:** does the 1B vary at the default on v73 once the chip is hot and the session long, and how does that compare
with v79 (M9-S46: the 1B was "partial" at the default on the SM8750)?
- **Arms** (each one server start, 15 passes × the 20 agent prompts = 300 calls back to back, `bench.nd_probs` with
  `--reps 1` per pass, date pinned "26 Jul 2024"): **B_a** pinned default threads; **C_a** pin-hmxcap `ND_HMX_NHVX=1`; **C_b**;
  **B_b**. Between arms ≥ 10 min and cpu_max_c ≤ COOL (phone 45.0 °C as M9-S96; SM8750 36.0 °C). Per pass: cpu_max_c and
  npu_max_c (`bench.board temp`). Model Llama-3.2-1B Q4_0 e98128a5… on both devices.
- **Measure:** odd calls (`bench.nd_tune.odd_calls`, first 2 set aside) per arm and pooled per condition (b, c); odd calls by
  pass and by cpu °C at pass start; prompts varying; failed; median call; temperatures.
- **Validity:** `hwinfo` default (phone 4, SM8750 6) in B, "nd hmxcap: HMX matmuls use 1" in C.
- **Reading (per chip):** 1 **"the 1B varies at the default when long / hot; the cap removes it"**: b ≥ 5 and c = 0;
  2 **"no race even long and hot"**: b = 0 and c = 0; 3 **"the cap does not remove it"**: c > 0; 4 other (b 1–4, c = 0:
  "rare at the default").
- **Expected (a guess):** phone 2 or 4; SM8750 1. Low confidence.
- **Order:** phone after M9-S96 (`run_m9_s97.sh sm8550`); SM8750 after M9-S95 (`run_m9_s97.sh sm8750`). **SM8650: asked of S**
  (same design, his order). **Genie on the phone:** needs an AI Hub export for the 8 Gen 2; open.
- **Limits:** one model (1B), 20 prompts; the phone is a consumer device with background services.

### M9-S93 run note (19 Nov 18:17, laptop clock)
The 13:51 stop interrupted arm D_a. M9-S93 restarts from the start (date check, then D_a F_a F_b D_b) with the registered
analysis unchanged. The interrupted folders are kept, renamed `results/benchmarks/m9s93_{D_a,F_a}.interrupted_1351` and
`results/nd/m9_agent_sm8650/interrupted_1351/`; they are not scored. Queue after it: M9-S94, then M9-S87; M9-S84 still
needs a new window registered.

## Amendment ST-1 (TASKS 8.1-8.3, stress across engines; registered 19 Nov 18:41 laptop clock, before any call)
**Question.** Does each engine give the same answer to the same long prompt over a long session (the TA's message: "NPU
inference is not reliably repeatable under stress, across runtimes")? Design from `reports/nd/longrun_comparison_2026-11-19.md`.

**Prompts (fixed now).** `reports/data/nd_stress_ids.json` (sha256 a3fc2c53…): M9-S38's 6 FaultExplainer TEP sources as
saved token ids (template applied once, so the date is fixed by construction), cut at 1,400 and 2,500 tokens = 12
prompts. Genie: `reports/data/nd_stress_genie.json` (sha256 a8297448…), M9-S52's raw text at 1,400 and 1,900 tokens; the
v75 Genie bundle's context is 2,048, so **8.3's 2,500-token Genie cell cannot be run on v75** (recorded as the 8.3 answer
for v75, not a run). Text only; TEP is simulated.

**Calls.** llama.cpp: `bench.nd_shape_run.call` (temperature 0, seed 0, no prompt cache, 16 answer tokens, top-20
log-probabilities), rep-major over the 12 prompts, one server start per arm, `-c 4096 -np 1 --cache-ram 0` (board
rules). Genie: `bench.nd_genie run` with the bundle's cap-60 greedy config (Genie's own answer cap; measure = reply text).
Chip temperature every 12 calls (llama.cpp arms) and before / after every arm (8.5).

**Arms, SM8650 (`results/nd/run_st1.sh sm8650`), in this order:** D pinned default 4 HVX threads, 300 calls; C
pin-hmxcap `ND_HMX_NHVX=1`, 300; T pinned `GGML_HEXAGON_NHVX=1`, 300; G Genie 3B, 300; CPU pinned CPU lane, 96; GPU
pinned OpenCL lane, 96. Cooling rule as every run. No arm starts after 20 Nov 14:00. Other chips copy the driver with
their own arms (SM8750: D 6 threads, 3 threads, HMX cap 1, Genie 1B, CPU, GPU, LiteRT CPU; phone: 1B arms; Mac: Metal,
CPU), registered as ST-1 notes before their first call.

**Measures, per arm (`bench.nd_stress analyse`; first 2 calls set aside as every run):** prompts varying (more than one
full token record, or reply text for Genie); odd calls (record differs from the prompt's most common) and their call
index; failed calls; garbage calls ("@@@" or a missing / non-finite log-probability); median call time.

**Readings, per arm (fixed now):**
1. **holds**: 0 prompts varying and 0 failed calls.
2. **late failures**: odd calls only at call index >= 100, and 0 failed calls.
3. **varies**: anything else.

**Expectations, written before the result:** D varies (M9-S50, M9-S38); T holds (M9-S57); C unknown at this length;
Genie holds at 1,400 / 1,900 on v75 (M9-S52, short session) but unknown over 300 calls; CPU and GPU unknown on long
prompts.

**Limits.** One session per arm (no second pass), one model (3B) on v75; CPU and GPU arms are 96 calls (slow paths),
so "long running" there means 96; Genie answers 60 tokens against llama.cpp's 16.

### M9-S97 SM8650 cell (S, 19 Nov 18:41 laptop clock, before any SM8650 call)
Shubham's yes to G's ask. Same design, arms and readings as the amendment; SM8650 settings: default 4 HVX threads, COOL
35.1 °C (as every SM8650 run), URL 8080. The 1B (e98128a5…) is pushed by the driver from
`device/nd_pkgs/m9_s46_models_backup/` when the board is free and checked by sha256 before the arms. Order on the SM8650:
after M9-S93 and ST-1 (`chain_sm8650_d.sh`), before M9-S94.

**M9-S93 / ST-1 order note (19 Nov 20:45, laptop clock; Shubham: "move 8.x up the board").** M9-S93 is paused at an arm
boundary after F_a (no call lost), ST-1 runs next, then M9-S93 resumes F_b and D_b (`run_m9_s93_resume.sh`, identical
except the no-start cutoff 20 Nov 08:00 -> 12:00). Consequence for M9-S93: its palindrome D_a F_a | F_b D_b now has a
multi-hour gap (with ST-1's load) in the middle; D_a vs F_a and F_b vs D_b remain back-to-back pairs, and the report
compares within each half as well as overall. Readings and scoring are unchanged.

**Correction to the order note above (19 Nov 20:48, laptop clock; Shubham: pause M9-S93 now, 8.1-8.3 further up).** M9-S93
was stopped mid-F_a at 20:48 (4 of 18 episodes done); the partial folder is `m9s93_F_a.interrupted_2048`, not scored. ST-1
started 20:48. M9-S93 then resumes with F_a rerun in full, F_b, D_b (`run_m9_s93_resume.sh`). The gap now sits between D_a
and F_a; D_a is compared with D_b and with the resumed F_a, and the report states the gap.
- **ST-1 note G1 (G, SM8750; fixed 2026-11-19 20:54, before any SM8750 ST-1 call):** S's ST-1 design unchanged on the SM8750
  (serial 1d9c8f40, COOL 36.0 °C), driver `results/nd/run_st1_sm8750.sh` (S's driver with board / arms changed). Arms in order:
  **D** pinned, default 6 HVX threads (300 calls); **C** pin-hmxcap `ND_HMX_NHVX=1` (300; the cap that fixes v79, M9-S90);
  **T** pinned, **3** HVX threads (300; the v79 safe count, in place of S's 1); **CPU** (96); **GPU** OpenCL (96). Validity
  `hwinfo` 6 / – / 3. Same prompts (`nd_stress_ids.json` a3fc2c53…), client, analysis and readings. **Genie 1B and LiteRT CPU
  arms follow as a second SM8750 note** (the board's Genie 1B bundle needs its own path in `bench.nd_genie`). Starts after
  M9-S95; M9-S97 (SM8750 cell) moves after it (S's "8.x before anything not yet started"). **Phone (SM8550) ST-1 cell:**
  after M9-S95 too (one adb device during the agent run); its note before its first call.
- **M9-S95 note 1 (G, 21:06, S's ask 21:00 "8.x first"):** M9-S95 stopped at 21:05 in F_b (6 / 18 episodes; set aside unscored as
  `results/benchmarks/m9s95_F_b.interrupted_2105` and `results/nd/m9_agent_sm8750/F_b.interrupted_2105*`). D_a and F_a stand.
  It resumes after ST-1 on the SM8750 and the phone, F_b from the start, then D_b; nothing else changes.
- **ST-1 note G2 (G, phone SM8550; fixed 21:06, before any phone ST-1 call):** S's ST-1 on the OnePlus Open, driver
  `results/nd/run_st1_sm8550.sh`: **Llama 3.2 1B** (the 3B cannot map, M9-S96 note 1; same tokenizer, so the same saved ids),
  arms **D** pinned default 4 threads (300), **C** pin-hmxcap cap 1 (300), **T** pinned **1** thread (300), **CPU** (96), **GPU**
  (96); laptop ports +10 (`ND_HOST_PORT_OFFSET=10`), COOL 45.0 °C (M9-S96). Runs whenever the phone is on adb, alongside
  the SM8750's ST-1. The 1,400 / 2,500-token prompts at `-c 4096` may not map on the phone even with the 1B; an arm whose
  server is not healthy stops the driver and is reported as "not run (mapping)".

**ST-1 run note (19 Nov 23:20, laptop clock): stale bytecode, analyses re-scored.** The mutation check at 18:39 (LATE 100 -> 99,
restored) left `bench/__pycache__/nd_stress.cpython-313.pyc` compiled with LATE = 99 (same size and mtime second, so Python
kept it). Arms D, C, T were analysed with it. Re-scored with LATE = 100 after deleting the cache: readings unchanged
(D varies, C holds, T holds); D odd_after_100 201 -> 200. The old files are kept as `*.analysis.late99.json`. Also added:
chip temperature every 12 calls in `bench.nd_genie.run` (future Genie arms), and a 60 s background temperature log for the
whole SM8650 queue (`results/nd/templog_sm8650.sh` -> `results/nd/temps_sm8650.jsonl`), started 23:10 during arm G.

## Amendment ST-2 (TASKS 8.2 / 8.3, Shubham 20 Nov ~01:00: "stress test Genie to a more severe level"): does Genie vary more under harsher stress? SM8650 (fixed 2026-11-20 before any ST-2 call)

**Why.** ST-1's Genie arm (v75, Llama 3.2 3B bundle, 1,400 / 1,900-token prompts, 300 calls) gave 1 odd call (call 251, chip
~95 °C) and 1 silent crash (segfault, call 13). One odd call in 300 cannot say whether Genie's variation is a rare event or one
that grows with stress. ST-2 pushes each lever that grew llama.cpp's variation, one per arm.

**Fixed:** board SM8650 `ab8f6592`; Genie bundle `/data/local/tmp/genie_bundle` (unchanged); prompts = ST-1's Genie set
`reports/data/nd_stress_genie.json` (sha256 a8297448c8e91335; 12 prompts, 1,400 / 1,900 tokens); `bench.nd_genie run`
(rep-major, chip temperature every 12 calls); cooling between arms as every run (≥ 10 min and cpu_max_c ≤ 35.1 °C). Config
variants made on the board 20 Nov ~01:00 as new files, each differing from `genie_config_nd_cap60.json` (sha256
351760d607dcc999) in one field only:
- `genie_config_nd_cap200.json` (50db12eb5c0cf3f2): `max-num-tokens` 60 → 200;
- `genie_config_nd_cap60_t8.json` (46193b9dca952b6b): engine `n-threads` 3 → 8.

**Arms (in this order):**
| arm | lever | config | calls |
|---|---|---|---|
| A | longer answers (more positions where a near-tie can flip) | cap200 | 25 reps × 12 = 300 |
| T | more host threads | cap60_t8 | 300 |
| B | heat and contention: a pinned llama-server CPU lane (Llama 3.2 3B) answers the ST-1 token-id prompts back to back for the whole arm | cap60 | 300 |
| L | long session: no cooling inside the arm | cap60 | 75 reps × 12 = 900 |

**Measure and readings** (`bench.nd_stress analyse`, rows keyed by reply text, first 2 calls set aside; as ST-1):
per arm **holds** (0 varying, 0 failed), **late failures** (odd calls only from call 100), else **varies**; reported beside it:
odd calls, failed calls (crashes, empty replies), first odd call, odd calls by cpu_max_c at the nearest 12-call reading.
**Study reading:** (1) **"Genie varies under stress"** if any arm has ≥ 3 odd calls; (2) **"rare"** if every arm has ≤ 2 odd
calls (ST-1's rate, 1 / 300, is within reach of chance there); failures are reported separately and never counted as odd.
Arm B is valid only if the CPU-lane load made ≥ 50 calls during the arm; arm A only if its median reply is longer than ST-1 arm G's
(otherwise the 200-token cap did not bind; both medians reported).

**Expected (a guess):** "rare" overall; if anything varies, arm L or B (heat). Low confidence.

**Order on the SM8650 (Shubham: 8.x first):** M9-S93 is paused at its next arm boundary (after F_a; no call lost), ST-2 runs,
then M9-S93 resumes F_b and D_b (`run_m9_s93_resume2.sh`: identical to `run_m9_s93_resume.sh` except the no-start cutoff,
20 Nov 12:00 → 20 Nov 20:00, so that D_b can still start). Driver `results/nd/run_st2.sh`.

**Limits:** one chip, one Genie bundle, one model; the B arm's load also heats the chip, so heat and contention are not
separated; n-threads is Genie's host-side setting, not the HTP's internal threading.
- **ST-1 note G3 (G, SM8750 Genie + LiteRT arms; fixed 2026-11-20 01:21, before any call; S's ask 20 Nov 01:04):** driver
  `results/nd/run_st1g_sm8750.sh`, after M9-S97 (SM8750), before M9-S95 resumes. **G**: Genie, the board's Llama 3.2 1B
  W4A16 AI Hub bundle (`/data/local/tmp/genie_bundle`, config `genie_config_nd_cap60_sm8750.json` c219bd22…, QAIRT libs as
  M9-48), `bench.nd_genie run reports/data/nd_stress_genie.json --reps 25` (12 prompts at 1,400 / 1,900 tokens, 300 calls,
  chip temperature every 12 calls), analysed with `bench.nd_stress analyse` (S's readings). **LR**: LiteRT-LM CPU, Gemma 3
  1B (`model.litertlm` 1325ae36…, runner 04a6ffaf…, library d000b466…, as M9-S66), the same 12 texts × 8 = 96 calls via
  `bench.nd_litert calls` / the runner / `bench.nd_litert score`. Caveats: a different model (Gemma 1B), and the texts carry
  Llama 3 template tokens, which LiteRT treats as plain text; it measures repeatability, not answers. **Stop rule:** if LR's
  calls fail (runner rc ≠ 0 or < 96 rows, e.g. the prompts exceed the model's context), LR is "not run (context)" and
  nothing is scored. Cooling ≥ 10 min and ≤ 36.0 °C before each arm.

## Amendment ST-2a (Shubham 20 Nov 03:20: "add them in the queue"): arm A rerun, 1,400-token prompts only. SM8650 (fixed 2026-11-20 03:22 before any ST-2a call)

**Why.** ST-2 arm A (cap200) is void. (1) Every 1,900-token prompt failed ("Failed to query", 50 / 50, from the first call): 1,900
prompt + 200 answer tokens exceed the bundle's 2,048-token context, a design error in ST-2 (S's), not a Genie result. (2) The QIDK
was unplugged at ~02:45 (call 101, rc 255; client stopped on adb push). Its 51 ok 1,400-token calls (0 varying, chip up to ~95 °C)
are kept as `A.jsonl`, reported as partial, not scored as the arm.

**Fixed:** as ST-2 arm A (config `genie_config_nd_cap200.json` 50db12eb5c0cf3f2, same bundle, same tool, cooling rule), except
prompts = the 6 1,400-token prompts of the ST-2 set, unchanged and in order: `reports/data/nd_stress_genie_1400.json` (sha256
53128df5dbe61353); 50 reps × 6 = **300 calls**; arm name **A2**, output `results/nd/st2_sm8650/A2.*`. Runs after ST-2 arm L.
**Valid** if A2's median generated tokens exceed ST-1 G's (i.e. the cap really lengthened replies). **Readings** as ST-2 (holds /
late failures / varies, first 2 calls set aside); A2 counts as arm A in the ST-2 study reading.

**GSM8K CPU baseline (Gagan's proposal run 3):** not rerun. M8b (`reports/nd/m8b_gsm8k.md`) already has it on the SM8650: same
100 questions (`nd_gsm8k100_requests.json` bab2f8d3…), same model and build, CPU lane 100 × 5 × 2 = 1,000 calls (0.69 on 9 / 10
passes; one transient window in s1). An SM8750 CPU twin is Gagan's call.
- **ST-2 note G4 (G, SM8750; fixed 2026-11-20 04:55, before any call):** S's ST-2 on the SM8750's Llama 3.2 1B Genie bundle,
  driver `results/nd/run_st2_sm8750.sh` (S's driver with board / configs / order changed). Config variants made on the board
  20 Nov ~05:0x as new files, each one value off `genie_config_nd_cap60_sm8750.json` (c219bd22…): `genie_config_nd_cap200_sm8750.json`
  (319fca35…; max-num-tokens 60 → 200), `genie_config_nd_cap60_t8_sm8750.json` (4eb5efa9…; n-threads 3 → 8). Arms in order:
  **T** (t8, 300), **B** (cap60 + the board's 3B CPU lane answering ST-1 ids back to back, 300), **L** (cap60, 900), **A2**
  (cap200 on the 1,400-only set `nd_stress_genie_1400.json` 53128df5…, 6 × 50 = 300; the 1B's context is 4,096, so S's
  A-arm overflow does not apply, but A2 is S's ST-2a form). Readings as ST-2. After ST-1 G3, before M9-S98.

## Amendment M9-S98 (proposal runs 1 + 2): heat without rest or session age — every pass starts on a chip heated to ≥ 85 °C (fixed 2026-11-20 04:55, BEFORE any run)
G, Shubham's "add them in the queue" (TASKS 20 Nov 03:23). **Seen before:** M9-S86 (100 µs `pin-swait` f7a381369, v79):
odd calls 0 / 864 below 75 °C, 89 / 480 above 85 °C; cooling pauses 0 / 596; **no odd call in the first 100 calls of any of
its 6 arms** (every arm started cool); registered reading 3 "both help", because P's pauses also rest the NPU.
- **Conditions** (pin-swait f7a381369, 6 threads, Llama 3.2 3B, `nd_m9_first20.json`, `bench.nd_probs_s83`, date pinned
  "26 Jul 2024", one server start per arm, 15 passes × 20 = 300 calls):
  - **HP, hot pauses:** before **every** pass (pass 0 included), a CPU heater (8 `yes > /dev/null` processes on the board, no
    model work) runs until cpu_max_c ≥ 85.0 °C (at most 15 min), is stopped, and the pass starts at once: no CPU load during
    calls, the server idles while the chip heats. Pass 0 is a fresh server on a hot chip (proposal run 1); passes 1–14 are
    pauses held hot (run 2).
  - **B, back to back** (as M9-S86): the control for today's board state.
  Order **HP_a B_a B_b HP_b**; between arms ≥ 10 min and ≤ 36.0 °C.
- **Measure:** odd calls (first 2 after the server start set aside), pooled: h (HP), b (B); h100 = HP odd calls in calls 1–100;
  per pass cpu / npu °C at pass start; failed; median call.
- **Validity:** `hwinfo: threads 6` and f7a381369 in every lane log; b ≥ 10; ≥ 12 of each HP arm's 15 passes start at
  ≥ 85.0 °C (else "heat not reached").
- **Reading:** 1 **"heat brings it out (not rest, not session age)"**: h ≥ b / 2 and h100 ≥ 5; 2 **"rest, not heat"**: h ≤ b / 4;
  3 **"heat, but not from a fresh start"**: h ≥ b / 2 and h100 < 5; 4 other.
- **Expected (a guess):** 1. **Limits:** the heater heats the CPU cluster; the NPU's own temperature is logged, not set; one build.
- **Order:** SM8750 after ST-2 G4. Driver `results/nd/run_m9_s98.sh`. No arm starts after 2026-11-20 19:00.
- **M9-S98 note 1 / ST-2 G4 note 2 (G, 04:57, before any call; S's order and caution of 04:57):** M9-S98 runs **first** after
  M9-S95, ST-2 G4 after it. M9-S98's heater polls the temperature every ~2 s (was 5) and the driver stops the arm if the chip
  is above 95.0 °C at any pass start (on the SM8650 a CPU load took the chip to 98.8 °C in 30 s and the board rebooted).
  **ST-2 G4 arm B (CPU-lane load) is dropped** on S's caution; G4's order is A2, T, L. Nothing else changes.

## Amendment M9-S98b (proposal runs 1 + 2, corrected): every pass starts with the NPU zone at ≥ 80 °C (fixed 2026-11-20 08:56, BEFORE any run)
G. M9-S98 was void (its CPU heater spiked the cores to 85 °C in seconds; passes started at the same 46–84 °C as B; report
`m9_agent_hotpause_sm8750.md`). **Change only the heater rule:** before every HP pass the heater (8 `yes`) runs until
**npu_max_c ≥ 80.0 °C** (the NPU zone, which heats with the whole chip), at most 20 min, polled every ~2 s; then it is stopped
and the pass starts. **Safety:** heater off and the arm stops if cpu_max_c > 95.0 °C at any reading. **Validity, on the reading
taken at pass start after the heater stops:** ≥ 12 of each HP arm's 15 passes with npu_max_c ≥ 75.0 °C (else "heat not reached",
no reading). Everything else as M9-S98 (pin-swait f7a381369, 6 threads, 300 calls, HP_a B_a B_b HP_b, date pinned, same
reading rules with h100 = HP odd calls in calls 1–100). Driver `results/nd/run_m9_s98b.sh`, output `results/nd/m9_hotpause2_sm8750/`;
after ST-2 G4. No arm starts after 2026-11-20 19:00.
- **M9-S98b note 1 (G, 10:24, before any call):** the first start (09:09) hit the safety stop during pass 0's heating (cpu_max_c
  99.2 °C with 8 heaters before the NPU zone reached 80 °C); **no model call was made** (files kept as `*_safety0909*`).
  **Heater changed to a thermostat:** 4 `yes` processes; off when cpu_max_c ≥ 88.0 °C, on again below 82.0 °C; polled ~1 s;
  until npu_max_c ≥ **78.0 °C** (was 80) or 20 min. Safety (> 95.0 °C) and validity (≥ 12 / 15 HP passes starting with
  npu_max_c ≥ 75.0 °C) unchanged. Everything else as registered.
- **M9-S98b note 2 (G, 10:30):** the thermostat start (10:24) also hit the safety stop (cpu 95.3 °C at 10:29) before any call.
  A CPU-side heater cannot bring the NPU zone to ~78 °C without the CPU passing 95 °C on this board. **M9-S98b is withdrawn,
  no call made**; replaced by M9-S98c.

## Amendment M9-S98c (proposal run 1, NPU-heated): a fresh server for every pass, on a hot chip or a cool one (fixed 2026-11-20 10:30, BEFORE any run)
G. Separates **session age** from **chip temperature**: every pass is the first 20 calls of a new server, so session age is the
same in both conditions. **HF (hot, fresh):** before each pass, a heater llama-server (pinned 99b95488c, default 6 threads,
Llama 3.2 3B) answers ST-1's long token-id prompts back to back until **npu_max_c ≥ 80.0 °C** (≤ 15 min; heater stops if
cpu_max_c > 95.0 °C) and is stopped; then a fresh measuring server (pin-swait f7a381369, 6 threads) starts at once, runs one
pass of the 20 agent prompts (date pinned), and is stopped. **CF (cool, fresh):** before each pass, cooling to cpu_max_c ≤ 36.0 °C
(≥ 60 s), then the same fresh-server pass. 10 passes per arm; order **HF_a CF_a CF_b HF_b**; ≥ 10 min and ≤ 36.0 °C between arms.
- **Measure:** odd calls per pass with the first 2 calls of each server set aside (18 scored per pass, 180 per arm, `bench.nd_tune.odd_calls`
  over the arm's kept rows); pooled hf, cf; pass-start cpu / npu °C.
- **Validity:** ≥ 8 / 10 HF passes start with npu_max_c ≥ 75.0 °C and ≥ 8 / 10 CF passes with cpu_max_c ≤ 40.0 °C; `hwinfo: threads 6`.
- **Reading:** 1 **"a hot chip varies from a fresh start (temperature, not session age)"**: hf ≥ 5 and cf = 0; 2 **"no variation
  from a fresh start, hot or cool"**: hf ≤ 1 and cf = 0; 3 other.
- **Expected (a guess):** 1. **Limits:** HF passes follow recent NPU work by another server and CF passes follow rest, so "heat"
  and "recent NPU activity" are not separated (a CPU heater cannot do it safely here, note 2); one build; M9-S86 said the race
  is rare in a server's first 100 calls when the chip starts cool.
- Driver `results/nd/run_m9_s98c.sh`, output `results/nd/m9_hotfresh_sm8750/`. No arm starts after 2026-11-20 19:00.
- **M9-S98c note 1 (G, 10:34, before any further call):** the first start (10:31) ran 2 HF passes that were **not hot** (pass-start
  npu 45 / 61 °C): the NPU zone read ≥ 80 °C within seconds of the heater's load starting and fell back within seconds of it
  stopping (the same spike seen with the CPU heater). Those 2 passes (40 calls) are void, kept in `void_1032/`, not scored.
  **Change (the measurement of the target only):** the heater runs in 60 s chunks; after each chunk its load is paused 5 s
  and the **idle** npu_max_c is read; heating ends when that idle reading is ≥ 80.0 °C (or 20 min). Everything else,
  validity (≥ 8 / 10 HF passes starting with npu_max_c ≥ 75.0 °C) included, as registered.
- **M9-S98c note 2 (G, 11:22): stopped after 2 HF passes, no reading.** With note 1's heater the idle NPU zone levelled off at
  ~74–76 °C after the 20-min cap, and the passes started at 73.7 / 72.6 °C (validity needs ≥ 75.0 °C); at ~21 min per hot
  pass the run could not finish before its 19:00 cut-off. Files kept in `stopped_1122/`, not scored. Post hoc instead (not a
  reading): M9-S86's R arms restart the server every 60 calls, so each segment is a fresh server: segments that started cool
  (35–37 °C) had 0 odd calls; segments that started at 78–83 °C had 3–8 each, the earliest at calls 3, 9 and 15 after a
  restart (`m9_heatage_sm8750` rows). This is the evidence for "a fresh server on a hot chip varies".

## Amendment M9-S99 (idea 4, v79): the HMX-only cap at 300 calls back to back on the agent prompts, SM8750 twin of S's M9-S92 (fixed 2026-11-20 11:22, BEFORE any run)
G. M9-S97's design with the **3B** (Llama 3.2 3B Q4_0 5aa3ece5…): B_a (pinned, 6 threads) C_a C_b (pin-hmxcap `ND_HMX_NHVX=1`)
B_b (pinned), each one server start, 15 passes × the 20 agent prompts = 300 calls, date pinned, per-pass temperatures; cooling
≥ 10 min and ≤ 36.0 °C between arms. Measure and readings as M9-S97 (1 "the default varies long / hot; the cap removes it":
b ≥ 5 and c = 0; 2 "no race"; 3 "the cap does not remove it": c > 0; 4 other). Expected: 1. Driver `results/nd/run_m9_s99.sh`.
- **ST-2 note G5 (G, SM8750; fixed 2026-11-20 12:54, before any call):** one more lever, the other direction: **N1**, Genie
  `n-threads` 3 → **1** (`genie_config_nd_cap60_t1_sm8750.json` d9d86698…, made on the board as a new file, one value off
  cap60), ST-1's long texts `nd_stress_genie.json` × 25 = 300 calls, readings as ST-2. Compared (reported, not a reading) with
  G3's G (3 threads: 3 odd / 300) and G4's T (8 threads: 13 odd / 300): does Genie's only thread setting work as a fix?
  Driver `results/nd/run_st2n1_sm8750.sh` (`run_st2_sm8750.sh` with this one arm), after M9-S99.
- **ST-1 note G2b (G, phone; fixed 2026-11-20 13:36, before any call):** the phone's CPU arm (19 Nov 23:29) is void: its
  llama-server died 86 s into the first call ("remote end closed connection"; then "connection refused" for 95 calls; empty
  lane log). Files moved to `st1_sm8550/cpu_fail_2329/`, not scored. **Rerun the CPU arm only**, as registered (96 calls),
  with the phone's system log cleared before and saved after (`adb logcat -d`). If the server dies again, the result is
  "the phone's OS stops a long CPU LLM job" with the log lines that show why (low-memory killer, thermal or background policy).

## Amendment M9-S100 (7.2 / B2a, v79): seeded sampling — does the race still change replies when sampling at temperature 0.8 with a fixed seed? (fixed 2026-11-20 13:37, BEFORE any run)
G. Real apps often sample (temperature > 0) with a fixed seed for reproducibility; llama-server's sampler is seeded on the CPU, so
identical logits give identical replies, and any variation comes from the NPU numbers. **M9-S90's design unchanged except
`ND_SAMPLING="0.8,42"`** (new opt-in client switch, `bench/nd_probs.py`; test `test_seeded_sampling_is_off_by_default_and_on_when_set`,
mutation-checked): arms D_a C_a T_a T_b C_b D_b (D pinned 6 threads, C pin-hmxcap `ND_HMX_NHVX=1`, T pinned 3 threads), 20 agent
prompts × 5, date pinned, cooling ≤ 36.0 °C and ≥ 10 min. Output `results/nd/m9_seeded_sm8750/`. The grammar still constrains
replies to JSON.
- **Measure:** prompts varying by reply **text** and by token record (first 2 calls set aside), failed, median call.
- **Reading:** 1 **"seeded sampling is repeatable only with the fix"**: D varies (≥ 2 prompts in both passes) and C, T ≤ 1 prompt
  varying in both passes; 2 **"seeded sampling hides it"**: D ≤ 1 in both; 3 **"the fix does not hold under sampling"**: C or T
  > 1 in a pass; 4 other.
- **Expected (a guess):** 1. **Limits:** one temperature and seed; the grammar narrows choices. Driver `results/nd/run_m9_s100.sh`.
- **M9-S100 note 1 (G, 14:13, before any call):** the first start (13:38) inherited M9-S90's no-start cut-off (20 Nov 12:00)
  and stopped without a call. Cut-off set to **2026-11-20 19:00**; nothing else changes.
- **ST-1 note G6 (G, Mac; fixed 2026-11-20 14:26, before any call; S's 8.2 "Mac: Metal and Mac CPU"):** ST-1 on G's Mac (Apple M5,
  24 GB) with the host build of the pinned commit (`~/fieldmind-build/llama.cpp/build-host`, as M9-S70), the board's 3B file
  (5aa3ece5…), `-c 4096 -np 1 -fit off --cache-ram 0`, laptop port 8090. Arms **MT** (Metal, `-ngl 99`, 300 calls = 25 reps) and
  **MC** (Mac CPU, `-ngl 0`, 96 calls = 8 reps), ST-1's ids, `bench.nd_stress run / analyse`, S's readings. No board is used
  (G's boards are paused). Mac temperature is not read (no sensor access); 10 min between the arms. Driver `results/nd/run_st1_mac.sh`.

## Amendment M9-S101 (8.2 / 7.7, LiteRT on the NPU, SM8650): does Google's LiteRT-LM vary on Qualcomm's NPU under a long session? (fixed 2026-11-20 15:28 laptop clock, BEFORE any call, including the smoke call)

**Why.** Two NPU engines vary under stress (llama.cpp on all three chips; Genie on v79). LiteRT-LM is a third NPU engine
with no code shared with either; until now it ran only on the CPU (M9-S66: holds). Shubham 20 Nov: "download and build
them here".
**Files (all on the laptop at `~/nd-litert-npu`, pushed to the new board folder `/data/local/tmp/llm/nd_litert_npu`, each
checked by sha256 after the push; nothing else on the board is touched):**
- model `Gemma3-1B-IT_q4_ekv1280_sm8650.litertlm` (litert-community/Gemma3-1B-IT, Gemma licence accepted by Shubham;
  sha256 85d2ea5199802f91… = the Hub's LFS oid), compiled for **SM8650 with QAIRT v2.34.0** (string in the file), KV 1,280;
- QNN runtime **2.34.0** from Maven Central `com.qualcomm.qti:qnn-runtime` (aar sha1 bae16abb… = Maven's): libQnnHtp,
  libQnnSystem, libQnnHtpPrepare, libQnnHtpV75Stub, libQnnHtpV75Skel (sha256 3e5592d4…, 3bf3cf08…, b178fcb2…, 8101b3b8…,
  4140ec71…), so the runtime equals the compile version (the board's own QAIRT is 2.33.2);
- `libLiteRtDispatch_Qualcomm.so` from Google Maven `com.google.ai.edge.litert:litert-npu-runtime-qualcomm:2.3.2`
  (sha256 22e2d581…);
- LiteRT-LM C API v0.19.1 `liblitert-lm.so` (d000b466…, = G's M9-S66); runner `bench/nd_litert_runner.c` = G's plus one
  optional line (env `ND_LITERT_DISPATCH_DIR` → `litert_lm_engine_settings_set_litert_dispatch_lib_dir`; unset = old
  behaviour), built by `bench/nd_litert_build.sh` in `ghcr.io/snapdragon-toolchain/arm64-android:v0.7` (NDK r29, amd64):
  runner sha256 **37f0a9f8ef0fa914…** (G's image gave 04a6ffaf; different image, not the same binary).
**Smoke (not counted):** one call of prompt 0 on backend `npu`. If it does not return status ok, or the runner log shows the
NPU accelerator was not registered / a CPU fallback, the run **stops before any counted call** and reports why.
**Arms:** N_a, N_b, each **300 calls back to back** (the 20 agent prompts `nd_m9_first20.json` sha256 872e3f80…, 15 reps,
rep-major, as M9-S66 but 15 not 5 reps), answer cap 60, a fresh session per call, greedy, the model's own template (not
raw); usual cooling between arms (≥ 10 min, cpu_max_c ≤ 35.1 °C). Chip temperature before / after each arm and every
60 s from the queue logger.
**Measure** (`bench.nd_litert score`, as M9-S66, first 2 calls set aside): odd calls and prompts varying on the (reply +
re-read score) record; prompts whose reply text varies; failed calls. **Readings per arm:** **holds** (0 prompts varying,
0 failed), **late failures** (odd calls only after call 100), else **varies**. Study reading: **"LiteRT NPU varies"** if
either arm varies or has late failures; **"LiteRT NPU holds"** if both hold.
**Validity:** the runner log of each arm says `backend=npu`; ≥ 290 rows per arm.
**Limits:** one chip, one model (Gemma 3 1B; M9-S66 found Gemma copies the example answer, so the score carries the
signal), short prompts (≤ ~900 tokens; KV 1,280), no comparison with the same file on the CPU (the file is NPU-only).
**After the run** the driver removes only the model file it pushed (copy on the laptop) so M9-S97 keeps its 1.5 GB
free-space check; nothing else is removed.
**Order:** after M9-S84, before M9-S97 (Shubham's importance order: NPU breadth first). Driver `results/nd/run_m9_s101.sh`,
folder `results/nd/m9_litert_npu_sm8650/`.

## Amendment ST-1i (TASKS 7.8 / 8.2, Shubham 20 Nov: "we have meteor lake npu, rtx 3050 6gb laptop gpu, core ultra 7"): does a second maker's NPU vary? Intel Core Ultra 7 laptop (fixed 2026-11-20 16:54 laptop clock, BEFORE any call)

**Question.** Every NPU result so far is Qualcomm Hexagon. Does Intel's Meteor Lake NPU (OpenVINO GenAI) give the same
answer to the same long prompt over a long session? Same machine adds CUDA (RTX 3050 6 GB), Arc iGPU and CPU arms.

**Prompts.** ST-1's 12 (reports/data/nd_stress_ids.json, sha256 a3fc2c5309dcc5a5): saved token ids, 1,400 and 2,500
tokens, date fixed by construction. OpenVINO arms get the ids directly (TokenizedInputs, no tokenizer, no template).

**Models.** llama.cpp arms: Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf (sha256 5aa3ece50ab33d09, as every board run),
llama.cpp commit 99b95488c built for that laptop with CUDA and Vulkan. OpenVINO arms: Llama-3.2-3B-Instruct exported by
`optimum-cli export openvino --weight-format int4 --sym --group-size -1 --ratio 1.0` (Intel's NPU recipe); its file
sha256s are logged before the first call. The OpenVINO quantisation differs from the GGUF, so OpenVINO arms are compared
with themselves (repeatability), never answer-for-answer with llama.cpp.

**Calls.** Greedy, 16 new tokens. llama.cpp: bench.nd_shape_run.call unchanged, server `-c 4096 -np 1 --cache-ram 0
-fit off -lv 4`. NPU: MAX_PROMPT_LEN 2560, MIN_RESPONSE_LEN 16.

**Arms (order fixed).** OV_NPU_a 300, CUDA 300, OV_GPU 96, VK (Vulkan, iGPU) 96, CPU 96, OV_NPU_b 300. 10-minute gap
between arms. GPU temperature from nvidia-smi; CPU temperature logged only where readable (null otherwise, never guessed).
Driver results/nd/run_st1_intel.py; resumable; deletes nothing.

**Scoring (as ST-1).** bench.nd_stress analyse, first 2 calls set aside; an OpenVINO call's fingerprint is its generated
token ids. Reading per arm: holds / varies / late failures, exactly ST-1's rule.

**Predictions (recorded, not gating).** CUDA, CPU hold (as every GPU/CPU so far). Intel NPU: no prediction.

**What it cannot say.** One laptop, one model size; an Intel NPU result does not separate maker from model or runtime.

**ST-2i addendum (Shubham 20 Nov: "shouldn't we run ST-2 directly"; fixed 2026-11-20 16:55 laptop clock, still before any
ST-1i call).** Two arms appended after OV_NPU_b, the ST-2 levers that carry over to an NPU with no thread setting:
OV_NPU_L (900 calls, 75 reps × 12, no cooling inside the arm; as ST-2 L) and OV_NPU_A2 (the 6 1,400-token prompts,
200-token answers, 50 reps = 300 calls; as ST-2a). Not carried over: T (OpenVINO exposes no NPU thread count) and B (CPU
load alongside; it rebooted the SM8650, dropped for safety as on v79). Scoring and readings as ST-1i.

## Amendment M9-S101 (7.3 / B2b, v79): two parallel slots (`-np 2`) with the 3-thread fix — does serving two requests at once change answers? (fixed 2026-11-20 17:20, BEFORE any run)
G, Shubham's exception (TASKS 20 Nov 20:59: `-np 2` for 7.3 only; `--cache-ram 0` stays; whitelisted as the only `-np` value,
test `test_parallel_slots_only_2_and_after_the_default`, mutation-checked). Server-GPU work blames batch composition for
temperature-0 nondeterminism (Thinking Machines 2025); here the NPU race is switched off (`GGML_HEXAGON_NHVX=3`), so any
variation comes from serving two requests together. **Arms** (pinned 99b95488c, Llama 3.2 3B, 20 agent prompts × 5 per client,
date pinned, one server start per arm, cooling ≤ 36.0 °C and ≥ 10 min): **S1_a** `-np 1`, one client; **S2_a** `-np 2`, two clients
at once (client A in the usual order, client B with the prompt list rotated by 10, so the pairs in flight differ); **S2_b**; **S1_b**.
- **Measure:** prompts varying within each client (first 2 calls set aside), pooled per condition; also, for S2, the same prompt
  compared between clients A and B; failed; median call; calls that overlapped in time (client timestamps).
- **Reading:** 1 **"serving two at once changes answers even with the fix"**: S2 ≥ 2 prompts varying in either pass while S1 ≤ 1
  in both; 2 **"no effect of a second slot"**: S1 and S2 ≤ 1 in both passes; 3 **"the fix itself varies"**: S1 > 1; 4 other.
- **Expected (a guess):** 2 (decode batches of 2 rows stay off HMX; prompt passes do not batch across slots in llama-server
  unless they overlap). Low confidence. **Limits:** one board, the 3B only, the grammar-constrained agent prompts.
- Driver `results/nd/run_m9_s101.sh`, output `results/nd/m9_np2_sm8750/`. No arm starts after 2026-11-21 12:00.

## Amendment M9-S102 (7.5 / B3, v73): S's M9-S94 on the phone — long prompts and multi-turn chats, default vs 1 thread, Llama 3.2 1B (fixed 2026-11-20 17:24, BEFORE any run)
G. **M9-S94 unchanged except:** the OnePlus Open (SM8550, serial 8b898790), **Llama 3.2 1B** (e98128a5…; the 3B cannot map on its
NPU, M9-S96 note 1), default **4** HVX threads vs `GGML_HEXAGON_NHVX=1`, laptop ports +10 (`ND_HOST_PORT_OFFSET=10`; `bench/nd_queue.sh`
now honours it, off by default), cooling ≤ 45.0 °C (phone rule), no arm after 2026-11-21 12:00. Same prompt sets
(`nd_long27.json` 5613cedb…, `nd_multiturn20.json` a64a0f08…), arms D_a F_a F_b D_b (each L then M), date check and pin,
readings as M9-S94. Driver `results/nd/run_m9_s102.sh`. Runs alongside M9-S101 on the SM8750 (separate USB and ports).

## Amendment M9-S103 (2.5 / 8.5 at the plain default, SM8750): does heat drive the race in the shipped configuration? (fixed 2026-11-20 20:20 laptop clock, BEFORE any call)
G (Gagan 20 Nov: "register everything"; Shubham 19:14 asked for an SM8750 twin of M9-S84). **Seen before:** M9-S84 (v75, 75 µs
build) and M9-S86 (v79, 100 µs build; our twin of M9-S84, done) both used delay builds that are clean when cool. At the plain
default the race appears from the first calls (M9-S99 B_a: 60 odd in calls 1–100, 214 in 300), so neither run says whether heat
matters for the configuration people actually ship; the proposal (`PROPOSAL_track_2026-11-20.md` section 2) lists this as needed.
- **M9-S86's design unchanged except the build:** the pinned stock build (99b95488c, `/data/local/tmp/llm/llama.cpp`), default
  **6** HVX threads, Llama 3.2 3B Q4_0 (5aa3ece5…), `nd_m9_first20.json`, 15 passes × 20 = 300 calls per arm, conditions **B**
  (back to back), **P** (before every pass after the first, wait until cpu_max_c ≤ 36.0 °C, server kept running), **R** (restart
  after every 3 passes); order **B_a P_a R_a R_b P_b B_b**; ≥ 10 min and ≤ 36.0 °C between arms; client `bench.nd_probs`
  (branch copy); date pinned (`ND_DATE_STRING="26 Jul 2024"`, as M9-S99; every row must carry it). Per pass: cpu_max_c, NPU zone.
- **Measure, readings 1–5 and validity as M9-S86** (first 2 calls after every server start set aside; b, p, r pooled per
  condition; `hwinfo: threads 6` in every lane log; b ≥ 10 else "no reading"). Also reported: odd calls in calls 1–100 vs
  101–300 per condition; odd share by cpu °C at pass start (the M9-S86 bins).
- **Expected (a guess):** 5 "mixed" or 3: P lowers the late calls but not the early ones. Low confidence.
- **Limits:** P also idles the NPU (heat and rest tangled, as M9-S86); one chip, one model. Driver `results/nd/run_m9_s103.sh`;
  starts after M9-S101g (7.3) on the SM8750. No arm after 2026-11-21 12:00.

## Amendment M9-S104 (7.4, prompt cache, SM8750): does reusing the cached prompt prefix bring the variation back with the fix on? (fixed 2026-11-20 20:20, BEFORE any call)
G. Real servers reuse the KV of a shared prompt prefix (`cache_prompt`); the remaining part of the prompt is then computed as a
smaller batch, a different shape from the cold call. **New client switch:** `ND_CACHE_PROMPT=1` sets `"cache_prompt": true` on
every request (default off; test `test_prompt_cache_is_off_by_default_and_on_only_for_1`, mutation-checked). `--cache-ram 0` and
`-c 4096 -np 1` stay (the reuse is the slot's own KV).
- **Arms (palindrome) F_n_a F_c_a D_c F_c_b F_n_b**: F = the paper's fix (`pin-hmxcap` 29fde96d6, `ND_HMX_NHVX=1`), D = pinned stock
  build, 6 threads; _n cache off, _c cache on. Llama 3.2 3B, `nd_m9_first20.json` × 5 reps (prompt order fixed, so each prompt
  follows the same prompt in every rep), date pinned, the usual cooling (≥ 10 min, ≤ 36.0 °C).
- **Measure:** prompts varying within an arm (first 2 calls set aside); also, per prompt, whether F_c's modal reply equals F_n's
  (reported, not a reading).
- **Validity:** F_n_a and F_n_b 0 prompts varying each (else "no reading: fix failed"); the cache must act: median prompt-eval
  token count (lane log `print_timing`) in each F_c arm < 0.9 × the F_n arms' (else "no reading: cache did not act").
- **Reading:** 1 **"the fix holds with the cache"**: F_c_a and F_c_b 0 varying each; 2 **"the cache brings it back"**: F_c_a and
  F_c_b ≥ 3 varying each; 3 **"mixed"** otherwise.
- **Expected (a guess):** 1 (the race is between HVX threads inside an op, and the cap removes it at any batch shape). Medium.
- **Limits:** one prefix pattern (shared chat header + system text); 100 calls per arm. Driver `results/nd/run_m9_s104.sh`, after M9-S103.

## Amendment M9-S105 (1.4, garbage guard, SM8750): does restarting the server clear the "@" garbage? (fixed 2026-11-20 20:20, BEFORE any call)
G. At the default about 15 % of v79 calls return "@" garbage (null log-probs, NaN; `leads_2026-11-19.md`: sticky in bursts). An
app could guard by restarting the server and retrying. **Design:** pinned stock build, 6 threads, Llama 3.2 3B,
`nd_m9_first20.json`, **two arms G_a G_b, 10 passes × 20 = 200 first tries each**, date pinned, usual cooling between arms. After
each pass, every call whose reply has a null log-prob ("garbage") is retried **once** after a server stop + start (one restart per
garbage call; the retry is a single call of that prompt).
- **Measure:** g1 = garbage first tries / first tries; g2 = garbage retries / retries (pooled over both arms); restart time (s).
  Also reported: whether a clean retry's reply equals that prompt's modal clean first-try reply.
- **Validity:** ≥ 10 garbage first tries pooled, else "no reading: too little garbage".
- **Reading:** 1 **"a restart clears it"**: g2 ≤ g1 / 4; 2 **"a restart does not help"**: g2 ≥ g1 / 2; 3 **"partial"** otherwise.
- **Expected (a guess):** 3. Low confidence. **Limits:** restarts also cool the chip a little (M9-S86 R); the first call after a
  restart is not set aside here (it is the retry itself). Driver `results/nd/run_m9_s105.sh`, after M9-S104.

- **ST-1 note G7 (G, Mac; fixed 2026-11-20 20:20, before any call):** ST-1 note G6 unchanged except the model: **Llama 3.1 8B
  Instruct Q4_0 by our recipe** (`~/fieldmind-build/gguf/Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf`, sha256 cc8f3ba748a7722f…,
  S's 10:53 note). ST-1's token ids are Llama 3.2 ids; 3.1 shares the tokenizer (128,256 ids), and the ids are fed as given (no
  re-rendering of the chat header; limit). Arms **MT8** (Metal, 300 calls; laptop port 8095, so the phone keeps 8090) then **MC8** (Mac CPU, 96 calls), 10 min apart, S's
  readings. Adds a 7–8B model to the engines-that-hold row (7.6 is blocked on the boards by memory: SM8750 /data has 655 MB free).
  Driver `results/nd/run_st1g7_mac.sh`. **Proposal run 3 (GSM8K CPU baseline) is dropped, not run:** m8b already has 10 board-CPU
  passes on the same 100 questions (INDEX m10).

## Amendment M9-S106 (7.3 twin, v75): G's M9-S101g (two parallel slots, `-np 2`, with the fix) on the SM8650 (fixed 2026-11-20 21:01 laptop clock, BEFORE any run)
S (Shubham 20 Nov 21:00: "queue this on our 8650 also"). **Design, measure and readings exactly M9-S101g** (the 7.3 amendment
above headed "M9-S101 (7.3 / B2b, v79)"): pinned 99b95488c, Llama 3.2 3B, 20 agent prompts × 5 per client, date pinned,
arms S1_a S2_a S2_b S1_b, client B's prompt list rotated by 10. **Only differences:** board SM8650 (ab8f6592); the fix is the
v75 fewest-threads setting `GGML_HEXAGON_NHVX=1` (as M9-S87, M9-S93, M9-S94) in place of v79's 3; cooling ≤ 35.1 °C and ≥ 10 min
(every SM8650 run); no arm starts after 2026-11-21 18:00. Driver `results/nd/run_m9_s106.sh` (a sed copy of G's driver; the diff
is the lines above), output `results/nd/m9_np2_sm8650/`. Runs from an up-to-date worktree (it needs `-np 2` in bench.board),
after M9-S87. **Limit:** a twin across chips also changes the fix's thread count, so a v75 vs v79 difference is not chip alone.

**Note on the M9-S101 driver names (20 Nov 21:01).** Both M9-S101 amendments named `results/nd/run_m9_s101.sh`; G's 7.3 driver
replaced S's LiteRT driver at that path in 8bf3473a. S's LiteRT driver (bd3fc389, unchanged) is kept as
`results/nd/run_m9_s101_litert.sh`; G's 7.3 driver keeps the original path.

## Amendment M9-S107 (8.2, Mac Metal across workload shapes): does llama.cpp on the Mac GPU repeat itself on every prompt set the boards were tested with? (fixed 2026-11-20 22:07 laptop clock, BEFORE any call)
G (Gagan 22:0x: "run this"). ST-1 G6 / G7 showed Metal holds on ST-1's long token-id prompts. This covers the board prompt sets
through the same chat-template path the boards use: agent prompts (`nd_m9_first20.json` 872e3f80…, ~720 tokens), long prompts
(`nd_long27.json` 5613cedb…, ~2,640) and multi-turn chats (`nd_multiturn20.json` a64a0f08…, ~780).
- Host build of the pinned commit (`~/fieldmind-build/llama.cpp/build-host`, as G6), Llama 3.2 3B Q4_0 (board file 5aa3ece5…),
  `-c 4096 -np 1 -fit off --cache-ram 0 -ngl 99 -lv 4`, laptop port 8095, date pinned (`ND_DATE_STRING="26 Jul 2024"`).
- **Two passes, a and b, each a fresh server**, 10 min apart; in each pass the three sets in order A, L, M, 5 reps each
  (`bench.nd_probs run`), 335 calls per pass.
- **Measure (per pass and set):** prompts varying (first 2 calls set aside), share bit-identical, null log-probs, failed; also,
  per prompt, whether pass a's modal reply equals pass b's (reported, not a reading).
- **Reading:** 1 **"Metal holds on every set"**: 0 prompts varying in all six (pass, set) cells; 2 **"varies"**: ≥ 1 prompt varying in
  any cell (cells named). **Validity:** every row carries the pinned date; ≥ 95 % of calls ok.
- **Expected (a guess):** 1. **Limits:** one Mac, one model; Mac temperature not read. Driver `results/nd/run_m9_s107_mac.sh`.

## Amendment M9-S108 (accuracy cost: is part of the NPU's perplexity penalty the race?), SM8750 and the phone (fixed 2026-11-20 22:22 laptop clock, BEFORE any call)
G (Gagan 22:2x: "yes please"; analysis in TASKS 22:2x). **Why:** Cai et al. (SIGMETRICS 2027, arXiv 2607.05475) report llama.cpp NPU
perplexity on v75 / v79 phones: > 1000 for Phi-3.5-mini and Qwen2.5-7B ("numerical failures in llama.cpp's Hexagon execution path",
attributed to an out-of-bounds DMA read) and +10 to +42 % for the NPU over the CPU otherwise. They do not repeat runs or vary HVX
threads. Our race plants NaN in the prompt pass (`leads_2026-11-19.md`), which perplexity exercises in full (512-token batches).
- **Tool:** `llama-perplexity` of the pinned stock package (99b95488c, `/data/local/tmp/llm/llama.cpp`; the pin-hmxcap package has no
  perplexity binary, so the fix here is the thread fix, validated in M9-S89 / M9-S96). Text: wikitext-2-raw `wiki.test.raw`
  (ggml-org/ci zip, sha256 173c87a5…, 1,290,590 B), pushed to `/data/local/tmp/llm/nd_data/` with a sha256 check.
  Flags: `-c 512 --chunks 100 -fit off -lv 4` and NPU `--device HTP0 -ngl 99` or CPU `--device none -ngl 0 -t 6`.
  **-c 512** is llama-perplexity's standard window, not a server; the `-c 4096` human rule covers `llama-server` (recorded as a decision).
- **Configs:** D = NPU default HVX threads (v79 6, v73 4); F = NPU with `GGML_HEXAGON_NHVX` = 3 (v79) or 1 (v73); C = board CPU.
  Order per model **D_a F_a C F_b D_b**, ≥ 10 min and the cooling rule between runs (SM8750 ≤ 36.0 °C, phone ≤ 45.0 °C).
- **Cells:** SM8750: Llama 3.2 **3B** (5aa3ece5…) then **1B** (e98128a5…). Phone (SM8550): **1B**. SM8650 (and Phi-3.5) is S's to
  register if he agrees.
- **Measure:** final PPL estimate per run; NaN / inf chunks; whether two runs of the same config print the same per-chunk sequence;
  gaps (F − C) / C ("NPU without the race") and (D − F) / C ("the race's share").
- **Validity:** F_a and F_b print identical per-chunk sequences (else "no reading: fix not repeatable here"); C finite; NPU logs show the
  HTP0 offload and `hwinfo: threads` as configured.
- **Reading (per cell):** 1 **"the race inflates perplexity"**: both D runs ≥ 1.01 × F's PPL, or a D run is non-finite; 2 **"the race
  does not move perplexity"**: both D runs within 1 % of F; 3 **"mixed"** otherwise. The 1 % edge is ASSUMED (range 0.5–2 %; affects
  only the 1 / 2 / 3 boundary).
- **Expected (a guess):** SM8750 3B: 1; phone 1B: 2. Low confidence.
- **Limits:** our build is not Cai et al.'s; Phi-3.5 / Qwen2.5-7B cells are not on G's boards; 100 chunks (51,200 tokens), not the full
  text. Driver `results/nd/run_m9_s108.sh sm8750|sm8550`; on the SM8750 after M9-S105.
- **M9-S108 note 1 (G, 2026-11-21 00:05, before any phone call):** the phone's stock package holds only `bin/llama-server`. Its 22 `lib/`
  files equal the SM8750 stock package's by sha256, so the SM8750's `llama-perplexity` (sha256 eb5a8838…, from the laptop copy
  `~/nd-m3-build/pin-layercopy/pkg/llama.cpp/bin/`, same sha) is pushed to the phone's `bin/` and checked by sha256 and `--version`
  (99b95488c). Nothing else on the phone changes. The first driver start (00:04) stopped at this check with no call.
- **M9-S108 note 2, Mac cell (G, 2026-11-21 00:33, before any Mac call; Gagan: "yes"):** the same text and flags (`-c 512 --chunks 100`) on
  G's Mac with the host build of 99b95488c (`llama-perplexity` built now in `build-host` with the cmake that configured it; source
  tree clean), 3B (5aa3ece5…) and 1B (e98128a5…), **Metal** (`-ngl 99`) and **Mac CPU** (`-ngl 0`, default threads), order per model
  MT_a MC_a MC_b MT_b, 2 min apart (no Mac temperature sensor). **Measure:** final PPL; whether the two runs of each (model, backend)
  print the same per-chunk sequence. **Reading (Mac cell):** "repeatable" if both pairs are identical, else "varies" (pairs named).
  A reference for the board cells, not a race reading. Driver `results/nd/run_m9_s108_mac.sh`.

**M9-S108 SM8650 addendum (S; Gagan's ask TASKS 20 Nov 22:23, Shubham 21 Nov 00:00 "is everything built and done for
m9-s108"; fixed 2026-11-21 00:09 laptop clock, BEFORE any SM8650 call).** Cell **SM8650 (v75)**: models **Phi-3.5-mini-instruct**
(`Phi-3.5-mini-instruct-Q4_0-pure-embq8.gguf`, sha256 952d95c2…, the Phase 0b recipe; Cai et al.'s > 1000 model) **then Llama
3.2 3B** (5aa3ece5…). D = default HVX threads (v75: 4, as every `hwinfo: threads 4` lane log), F = `GGML_HEXAGON_NHVX=1` (the v75
fix, M9-S87 / S93 / S94), C = board CPU `-t 6`; cooling ≤ 35.1 °C and ≥ 10 min. Tool, text, flags, order, measure, validity and
readings exactly as above. Runs after M9-S87 and M9-S106 (chain_o). **Qwen2.5-7B not run:** the SM8650 has 1.0 GB free (44 / 45 GB
used) and the file is not on the board (~4.4 GB at Q4_0); recorded, not worked around. **Phi-3.5 risk:** it failed to map as a
server at `-c 4096`; if `-c 512` also fails, that run is logged as "no reading: model did not load" and the 3B cell proceeds.
- **M9-S108 note 3 (G, 2026-11-21 00:53):** the Mac cell's first start (00:33–00:49) ran nothing: G's driver passed `-ngl 99` / `-ngl 0` as one zsh
  word ("error: invalid argument: -ngl 99" in all 8 logs, no perplexity computed). Logs kept in `m9_ppl_mac/argfail_0033/`; the driver
  now splits the flags (`${=O}`) and the cell reruns unchanged.
- **M9-S108 note 4 (G, 2026-11-21 04:11, before any SM8750 call of M9-S108):** the SM8750 cell adds **Phi-3.5-mini** (the same file as S's
  SM8650 addendum, sha256 952d95c215941c52… on the board; Cai et al.'s > 1000 model), order **3B, Phi-3.5, 1B**, design unchanged (D 6 /
  F 3 threads / C). If Phi-3.5 does not load at `-c 512`, its runs are logged "no reading: model did not load" and the 1B proceeds.
  **Queue order changed (G, conservative on importance):** M9-S108 (the paper's proposed headline) now runs **before** M9-S105 (garbage
  guard), both after M9-S104; no design changes.
- **M9-S108 note 5 (G, 2026-11-21 04:36, before any SM8750 call of M9-S108; Gagan: "ok do them"):** two more SM8750 cells, **Qwen3-1.7B**
  (4a4ebf10…) and **Gemma 3 1B QAT** (3a229fec…), both already on the board (sha256 equal to `bench.board` CANDIDATES and the laptop
  copies). Same design, readings per cell. They run **after M9-S105** (whose registered no-start time is 2026-11-21 12:00), from the same
  driver with `ND_PPL_MODELS="Qwen3 Gemma"` (the driver's model list becomes overridable; default unchanged).

## Fillers M9-S109 / S110 / S111 (SM8750): run only when the board would otherwise be idle (fixed 2026-11-21 04:39 laptop clock, BEFORE any call)
G (Gagan 21 Nov 04:4x: "record them in end of the queue always … if board goes idle or if there is nothing to run, run them … as side
characters"). Low expected value (at most a confirming sentence each); they never displace a queued item. Shared: SM8750, Llama 3.2 3B
Q4_0 (5aa3ece5…), `nd_m9_first20.json` unless stated, date pinned, cooling ≥ 10 min and ≤ 36.0 °C, odd calls by `bench.nd_tune.odd_calls`.
- **M9-S109 (2.9, v79 twin of S's M9-S87): does the cheap fix hold under background CPU load?** S's M9-S87 design unchanged except: the
  fix is `pin-hmxcap` (29fde96d6) with `ND_HMX_NHVX=1` (6 threads otherwise); arms Q_a L_a L_b Q_b, 300 calls each; load = the CPU lane
  (stock package, same model) answering a continuous loop. Validity: "nd hmxcap: HMX matmuls use 1" in every NPU lane log; ≥ 10 load
  calls per L arm. Reading: 1 "holds under load" (0 pooled odd in L); 2 "rare" (1–2); 3 "load breaks it" (≥ 3). Expected 1.
  Driver `results/nd/run_m9_s109.sh`.
- **M9-S110 (7.5 on v79): long prompts and multi-turn chats at the default vs the fix.** M9-S102's design with SM8750 values: stock
  package, D = 6 threads, F = `GGML_HEXAGON_NHVX=3` (validated thread fix), arms D_a F_a F_b D_b, sets L (`nd_long27.json`) and M
  (`nd_multiturn20.json`), port 8080, readings and validity as M9-S94. Expected 1 for both sets. Driver `results/nd/run_m9_s110.sh`.
- **M9-S111 (2.7): is the "@" garbage carried in the slot's KV between calls?** Stock package, default 6 threads, server started with
  `--slot-save-path /data/local/tmp/llm/nd_slots/` (whitelisted, test + mutation check; nothing is saved). Arms **N_a E_a E_b N_b**,
  300 calls each (20 prompts × 15); E erases slot 0 after every call (`ND_ERASE_SLOT=1`, client switch, test + mutation check; each row
  records whether the erase succeeded). **Measure:** garbage calls (any null log-prob) and **bursts** (runs of ≥ 2 consecutive garbage
  calls), pooled per condition (n, e). **Validity:** n ≥ 10 garbage calls; ≥ 99 % of E rows erased. **Reading:** 1 "the KV carries it":
  e ≤ n / 4; 2 "not the KV" (e ≥ n / 2); 3 partial. Expected 2 (with `cache_prompt` off the KV is recomputed every call). Driver
  `results/nd/run_m9_s111.sh`.

## Amendment M9-S112 (7.6, an 8B on the SM8750 NPU): does the race and the fix carry to Llama 3.1 8B, and its perplexity? (fixed 2026-11-21 04:44 laptop clock, BEFORE any call)
G (Gagan 21 Nov 04:5x: "ok do it"; Gagan allowed backing up and freeing board space). Runs after M9-S108 (all five SM8750 models).
- **Space (no data lost):** (1) **full backup** of the board's `/data/local/tmp` to the Mac (`~/nd-board-backup/sm8750_20261121/`), every
  file checked by sha256 board vs Mac; nothing is deleted unless the whole backup matches. (2) Delete only, all backed up:
  `/data/local/tmp/qwen4b`, `llm/nd_m3/` {pin-layercopy, -layerhash, -layersync, -layerwait, -layerwait2, -swait}, `llm/backbone-16bit.gguf`,
  `llm/model.litertlm` (~5.6 GB). (3) Push `Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf` (sha256 cc8f3ba7…, = `bench.board` CANDIDATES),
  sha256 checked on the board. (4) **Always at the end (also on any stop):** delete the 8B, push every deleted item back, sha256 checked.
- **Load test (no reading):** NPU lane, stock package, one agent prompt; first one NPU session; if it fails to start or answers garbage,
  two sessions (`GGML_HEXAGON_DEVICES=2`, `--device HTP0,HTP1`; both whitelisted, tests + mutation checks). If neither loads:
  **"no reading: the 8B does not map"**, restore, stop.
- **Agent arms (if it loads):** 20 agent prompts × 5, **D_a F_a F_b D_b**, D = stock 6 threads, F = `pin-hmxcap` `ND_HMX_NHVX=1` (the paper's
  fix), the session setting from the load test, date pinned, cooling ≥ 10 min and ≤ 36.0 °C. Reading: 1 **"the race and the fix carry
  to the 8B"**: each D ≥ 3 prompts varying and each F 0; 2 **"the 8B default does not vary"**: each D ≤ 1; 3 **"the fix fails on the 8B"**:
  any F > 0; 4 otherwise. Validity: `hwinfo` threads 6 in every lane log; "nd hmxcap" in F logs.
- **Perplexity cell (if it loads):** M9-S108's design (D 6 / F `GGML_HEXAGON_NHVX=3` / C CPU `-t 6`, D_a F_a C F_b D_b, wikitext-2,
  `-c 512 --chunks 100`), the session setting from the load test; readings as M9-S108.
- **Expected (a guess):** loads only with two sessions; reading 1; perplexity reading 1. Low confidence.
- **Limits:** one 8B, one board; a two-session split is a different execution path from the 1B / 3B (one session). No step starts
  after 2026-11-22 12:00 except the restore. Driver `results/nd/run_m9_s112.sh`.
- **M9-S105 note 1 (same time, before any M9-S105 call):** the queue order puts M9-S105 after M9-S112, so its no-start time moves from
  2026-11-21 12:00 to **2026-11-22 12:00** (the old time was copied from earlier drivers; the date is pinned, so no board-midnight risk).
  Design unchanged.
- **M9-S112 note 1 (G, 2026-11-21 04:46, before any call):** the driver is **not** written to delete board files: Claude Code's safety
  check refused a script that removes paths built from variables. The space step (backup check, deletions, later restore) is done by
  **Gagan by hand**; the rest of the design is unchanged and starts only after he confirms the space is free. M9-S112 is therefore not
  in the overnight chain. **Queue order (note 5 / Gagan 04:5x):** M9-S108 runs all five SM8750 models in one driver run (3B, Phi-3.5,
  1B, Qwen3, Gemma), then M9-S105 (no-start time 2026-11-22 12:00 as above), then the fillers.

## Amendment M9-S112 (hot perplexity, SM8650): does perplexity still not move when the chip is hot? (fixed 2026-11-21 04:55 laptop clock, BEFORE any call)
S (Shubham 21 Nov: "yes"; lead L2 in `review_2026-11-21.md`). M9-S108's SM8650 runs were cool (41–64 °C after each run), so its
reading 2 ("the race does not move perplexity") is for a cool chip only. **Design:** M9-S108's tool, text (sha 173c87a5…),
flags (`-c 512 --chunks 100 -fit off -lv 4`), stock package 99b95488c and Llama 3.2 3B (5aa3ece5…) on the SM8650; cooling to
≤ 35.1 °C and ≥ 10 min **before H1 only**; then **H1–H5 at the default (4 HVX threads) back to back with no cooling**, then
**HF (`GGML_HEXAGON_NHVX=1`) at once** while hot. Safety: no run starts at cpu ≥ 95 °C (the driver stops). Driver
`results/nd/run_m9_s112.sh sm8650`, output `results/nd/m9_pplhot_sm8650/`, after M9-S106.
- **Reference:** the fix's cool chunk sequence from M9-S108 3B (F_a / F_b), and HF.
- **Measure:** final PPL, the 100-value chunk sequence and its hash per run, non-finite chunks, cpu / npu °C before and after.
- **Reading:** 1 **"heat moves perplexity"**: a hot default run's PPL differs from the fix's by ≥ 1 % (ASSUMED edge, range
  0.5–2 %, as M9-S108) or is non-finite; 2 **"heat changes chunk values only"**: some H run's chunk sequence differs from the
  fix's, all PPL within 1 %; 3 **"no change when hot"**: every H sequence equals the fix's. Validity: HF equals M9-S108's cool F
  sequence (else "no reading: the fix is not repeatable hot"); `hwinfo: threads 4` (H) / 1 (HF).
- **Expected (a guess):** 2. **Limits:** one model, one text, 100 chunks; the chip may not reach the temperatures of the
  300-call arms (NPU-only perplexity heats less than generation).

## Amendment M9-S113 (7.2 twin, v75): seeded sampling on the SM8650 (fixed 2026-11-21 04:55 laptop clock, BEFORE any call)
S (Shubham 21 Nov: "yes"). **G's M9-S100 design unchanged** (`ND_SAMPLING="0.8,42"`, arms D_a C_a T_a T_b C_b D_b, 20 agent
prompts × 5, date pinned, measures and readings 1–4 as M9-S100) on the SM8650 with: D = pinned default (4 HVX threads);
C = pin-hmxcap `ND_HMX_NHVX=1` (as M9-S85 / S92); **T = 1 HVX thread** (the v75 fewest-threads fix, M9-S87 / S93 / S94) in
place of v79's 3; cooling ≤ 35.1 °C and ≥ 10 min; no arm starts after 2026-11-22 12:00. The driver's thread check expects 1
thread for the T arms (M9-S100's check expected the default count for every arm). Driver `results/nd/run_m9_s113.sh sm8650`
(a sed copy of `run_m9_s100.sh`), output `results/nd/m9_seeded2_sm8650/`, after M9-S112.

## Amendment ST-1i2 (Intel Meteor Lake NPU at the probability level, cool and hot; Aarav's laptop) (fixed 2026-11-21 05:42 laptop clock, BEFORE any call)
S (Shubham 21 Nov: "yes do it and push it for aarav"). **Why:** ST-1i compared the Intel NPU on generated token ids only,
a weaker test than llama.cpp's token record (`audit_2026-11-21.md` §1); and no non-Qualcomm NPU has been run hot.
**Design:** ST-1i's prompts (reports/data/nd_stress_ids.json, sha256 a3fc2c5309dcc5a5), the **same OpenVINO model folder**
(every file's sha256 equal to `results/nd/st1_intel/ov_model_sha.json`, checked before any call), OpenVINO GenAI on the NPU,
greedy, 16 new tokens, MAX_PROMPT_LEN 2560. Each call also logs OpenVINO's answer score (EncodedResults.scores, the summed
log-probability) as exact float bits. **Arms (order fixed):** S_a cool (≥ 10 min idle and cpu ≤ 50 °C), **H hot** (stress-ng on
every CPU core from 120 s before the arm to its end; a watchdog stops the load at cpu ≥ 95 °C), S_b cool; 300 calls each.
Driver `results/nd/run_st1i2_intel.py`; resumable; deletes nothing.
- **Measure:** per arm, (a) ST-1's token-id analysis (`bench.nd_stress analyse`), (b) score level (`bench.nd_intel.score_level`):
  calls whose (ids, score bits) differ from the prompt's most common, prompts varying, score-only changes; cpu °C median / max.
- **Reading:** 1 **"the Intel NPU repeats at the probability level, cool and hot"**: 0 score-level odd calls in all three arms;
  2 **"probability-only wobble"**: score-level odd calls > 0 but token-id odd calls 0 in all arms; 3 **"answers change"**:
  token-id odd calls > 0 in an arm; 4 other (e.g. scores not returned: "no reading at the probability level").
  The hot arm counts as hot only if its median cpu °C exceeds S_a's by ≥ 10 °C (ASSUMED edge, range 5–15 °C; affects only
  whether H is reported as a heat test); otherwise H is reported as a third cool repeat.
- **Expected (a guess):** 1. **Limits:** the NPU's own temperature is not readable on this laptop (CPU package only); the score
  is one number per answer (llama.cpp gives top-20 per token), so the probability level here is weaker than llama.cpp's
  record level; one model, one laptop; OpenVINO, not llama.cpp.

## Amendment ST-1a (Apple Neural Engine, a full LLM under ST-1 / ST-2 stress; G's Mac M5) (fixed 2026-11-21 12:39 laptop clock, BEFORE any call; design by S, runner by G)
S (Shubham 21 Nov: "push this task for gagan as most important"). **Why:** M9-52 showed the ANE repeatable on LLM-shaped
graphs (fp16, 5,720 runs), not on a whole model generating text; every other "holds" row is a full LLM. A full LLM on the ANE
makes Apple the second non-Qualcomm NPU maker (after Intel, ST-1i) in the "everything else repeats" claim.
**Model:** ANEMLL's Llama 3.2 1B Instruct for the ANE (Hugging Face `anemll/…LLAMA32-1B…`, the newest ANEMLL release's build;
ctx 1024). Before any call, log the ANEMLL version, the model repo revision and every model file's sha256. Core ML compute units
CPU_AND_NE. **Validity (before counting):** the ANE does the work: `sudo powermetrics --samplers ane_power` (or ANEMLL's own
check) shows ANE power > 0 during a pilot call; else "no reading: not on the ANE".
**Prompts:** `reports/data/nd_m9_first20.json` (sha256 872e3f80e811a8c6), rendered once with the Llama 3 chat template and the
pinned date string "26 Jul 2024" (as every ND run), the resulting token ids saved to `results/nd/st1a_mac/prompt_ids.json` and its
sha256 logged; a prompt whose ids + the answer cap exceed the context is dropped and listed. **No grammar** (ANEMLL has none), so
replies are unconstrained text; recorded as a limit.
**Calls:** greedy, a fixed answer cap per arm, no early stop. Each call stores, per generated token, `{"id", "logprob", "top"}`
(top-20 log-probabilities computed in float32 from the ANE's logits; the **same schema as llama.cpp's `tokens`**, so
`bench.nd_tune.record_hash` and `bench.nd_stress analyse` apply unchanged), plus `reply`, `latency_ms`, and rows
`id, session, rep, call, status` as `bench.nd_stress run`. Thermal: `powermetrics` thermal pressure every 12 calls if readable
(no °C on macOS; recorded as a limit).
**Arms (order fixed; ≥ 10 min idle between arms):** A_a 300 calls back to back (20 × 15, cap 60); **L** 900 calls, no cooling
(cap 60; as ST-2 L); **A2** 300 calls, cap 200 (only prompts with ids + 200 ≤ context; as ST-2a); **B** 300 calls, cap 60, with
every CPU core loaded (`stress-ng --cpu 0` or `yes` per core; as ST-2 B, safe on a Mac); A_b 300 calls (repeat of A_a).
- **Measure:** per arm, odd calls and prompts varying at three levels (`bench.nd_audit_textlevel` rules: token record, token ids,
  reply text), first 2 calls set aside; failed calls; median call time.
- **Reading:** 1 **"the ANE repeats a full LLM at the probability level under stress"**: 0 record-level odd calls in every arm;
  2 **"text holds, probabilities wobble"**: record-level odd > 0 but 0 text-level odd in every arm; 3 **"answers change on the
  ANE"**: text-level odd > 0 in an arm; 4 other / no reading.
- **Expected (a guess):** 1 (M9-52). **Limits:** ANEMLL's LUT quantization (not Q4_0), Core ML not llama.cpp (engine ≠ maker
  still confounded), no grammar, no chip temperature, one Mac, the 1B only, context 1024 (no ST-1 long prompts).
- **Runner:** G writes `bench/nd_ane.py` on the Mac (host-side, may use numpy / coremltools) with a test that the `tokens`
  schema hashes identically for identical logits and differently when one logit changes (mutation-checked), and a driver
  `results/nd/run_st1a_mac.sh`; output `results/nd/st1a_mac/`. No board is used, so it can run alongside the board queues.

**ST-1a runner notes (G, 21 Nov 13:01 laptop clock, BEFORE any counted call; only the validity pilot has run):**
1. **Model build: ANEMLL 0.3.4, not 0.3.5.** The newest build (`anemll/anemll-meta-llama-Llama-3.2-1B-Instruct-ctx1024_0.3.5`,
   rev a0b1dfef) has `argmax_in_model: true`: its LM head returns only the best token and its logit for each of 8 vocabulary
   chunks (`argmax_idx`, `argmax_val`), so top-20 log-probabilities cannot be computed. The previous release of the **same
   model** (`…ctx1024_0.3.4`, rev **394dbf8b2e31ea5cfaa447f1c86ad3c9972867e8**; context 1024, LUT6 FFN and head, batch 64,
   one FFN chunk) returns the full logits (`logits1`…`logits8`, 8 × 16,032 = 128,256). It is used so the amendment's
   primary measure (probability level) is possible; the text-only fallback is not needed. Every model file's sha256 is in
   `results/nd/st1a_mac/model_file_sha256.json` (75 files). ANEMLL's own inference code at that build is the bundled
   `chat.py` (sha256 9a03fd5a…); the runner follows it step for step (prefill in batches of 64, then one `infer` step per
   token at position p−1, LM head, logits joined), with a fresh KV-cache state per call.
2. **Runner file:** `bench/nd_ane_llm.py` + `tests/test_nd_ane_llm.py`, because `bench/nd_ane.py` is M9-52's code.
   Tests: 6 pass; mutation checks: rounding the stored log-probabilities to 1 decimal fails 2 tests (the one-changed-logit
   hash test and the normalisation test); to 3 decimals fails the normalisation test. Python 3.13 venv, coremltools 9.0,
   numpy 2.5.5, tokenizers 0.23.3, jinja2 (for the model's own chat template).
3. **Prompts:** rendered with the model's own `chat_template`, date string "26 Jul 2024"; `prompt_ids.json` sha256
   **ed19944413419acbc5c1f59f814187cde534a0b15c346e16964d9796d4cdbce1**; lengths 630–815 tokens, so all 20 prompts fit both
   caps (60 and 200); none is dropped.
4. **Validity (deviation):** `sudo powermetrics` cannot run (sudo needs a password; Gagan may run it by hand during an arm).
   Evidence used instead, from the pilot (`results/nd/st1a_mac/pilot.json`; prompt 0, cap 60, 2 calls each after a warm-up):
   **CPU_AND_NE median 1.82 s against CPU_ONLY 7.05 s** (3.9×), and different token ids from the 4th token (different
   arithmetic). CPU_AND_NE excludes the GPU, so the speed-up is the Neural Engine. Read as "on the ANE", not as a power
   measurement. Both settings repeated their own output in the pilot.
5. **Thermal:** `pmset -g therm` every 12 calls (no root); no °C (registered limit).
6. **Arm B load:** `stress-ng` is not installed; one `yes > /dev/null` per core (10 cores), as the amendment allows.
7. **Reply text:** decoded with the tokenizer, special tokens skipped; generation always runs to the cap (no early stop), so
   replies may continue past the end-of-turn token.

**Note on M9-S112 (S, 21 Nov 12:42):** two amendments carry this ID: G's 8B on the SM8750 (fixed 04:44) and S's hot perplexity on
the SM8650 (fixed 04:55). Neither heading is edited (S's driver checks the ID string); in TASKS and reports **G's keeps
M9-S112 and S's is cited as M9-S112s**. Next free ID: M9-S114.

**M9-S106 note (S, 21 Nov 12:42, after the run; nothing re-registered):** both two-slot arms (S2_a, S2_b) are **void: all 400
calls hit the client's 120 s timeout** (`-np 2` with `GGML_HEXAGON_NHVX=1` on v75 is slower than 120 s per call; the timeout
was copied from M9-S101g, whose v79 fix runs 3 threads). Registered reading: **no reading**. Not rerun (a longer timeout
needs > 10 h of board time for a limit already shown on v79). S1_a: 0 / 100 varying.

## Amendment ST-1r (a retail phone and a 4th Hexagon generation: Galaxy S26 Ultra, SM8850 / v81, via Samsung Remote Test Lab) (fixed 2026-11-21 13:16 laptop clock, BEFORE any counted call)
S (Shubham 21 Nov: "we are going to run st-1 and st-2"). **Why:** every Qualcomm result so far is on dev kits (v75, v79) or one
OnePlus phone (v73, 1B); a retail flagship on the newest generation (v81) answers "dev boards only" and adds a generation.
**Device:** Samsung Remote Test Lab session, SM-S948U (Galaxy S26 Ultra, US), `ro.soc.model` SM8850, Android 16, reached
through Samsung's RDB client (adb serial `localhost:<port>`); the driver stops unless `ro.soc.model` is SM8850.
**Software:** pin-hmxcap package (commit 29fde96d6, built with the pinned toolchain; v81 HTP library), only `llama-server` and the
libraries it loads pushed to `/data/local/tmp/nd`; Llama 3.2 **1B** Q4_0 pure / Q8_0 embedding+output (sha256 e98128a58563d115,
checked on the phone) — the 1B, not the 3B, because the session link uploads ~1 MB/s; `-c 4096 -np 1 --cache-ram 0 -fit off
-lv 4 --device HTP0 -ngl 99`. With `ND_HMX_NHVX` unset the package behaves as the pinned default (as M9-S85 / S90 / S96 D arms).
**Prompts:** ST-1's 12 (reports/data/nd_stress_ids.json, sha256 a3fc2c5309dcc5a5; token ids, date fixed by construction).
**Arms (order fixed; one server start each; 10 min between arms, no temperature threshold because the session is
time-limited; temperatures logged every 12 calls from the phone's zones, excluding `*trip*` zones, which report the 105 °C
shutdown threshold):** **D** default threads 300 calls; **C** `ND_HMX_NHVX=1` (the HMX-only cap) 300 calls; **L** default, 600
calls back to back (ST-2 L, shortened to the session). ST-2's A2, T and B levers are not run (A2: time; T: no thread lever is
the question here; B: CPU load on a borrowed phone, safety). No arm starts if its estimated end is after the session end.
- **Measure:** ST-1's `bench.nd_stress analyse` (token record), and the audit's three levels (record / ids / text); failed calls;
  median call; NPU validity from the lane log (`offloaded N/N layers`, HTP0 buffer > 0, `hwinfo: threads`, and for C the
  `nd hmxcap` line).
- **Reading:** 1 **"the race and the fix carry to v81 on a retail phone"**: D varies (≥ 2 prompts at the record level) and C
  0 at every level; 2 **"no race at the default on v81"**: D and L ≤ 1 prompt varying; 3 **"the fix does not hold on v81"**:
  C > 0; 4 other / no reading (e.g. the NPU not used, the session ends early).
- **Expected (a guess):** 1 or 2 (the 1B rarely races on v73 / v75 when cool; v79 1B races hot). **Limits:** one phone, a remote
  session (unknown ambient and case), the 1B only, short arms, no cooling threshold.
- Driver `results/nd/run_st1r_s26.py --serial <rdb serial> --deadline "<session end>"`; output `results/nd/st1r_s26/`.

**ST-1r note 1 (S, 21 Nov 14:37, before any counted call):** the first session (SM-S948U, a US-hosted unit) could not carry the model
(~0.3 MB/s; transfers stalled), so no call was made on it. The run moves to **any Samsung Remote Test Lab phone whose
`ro.soc.model` is SM8850** (Galaxy Z Fold8 or S26 Ultra), preferably hosted in India (a 10 MB test upload to an India unit took
9 s, ~1.4 MB/s). Design, arms, measures and readings unchanged; the driver already stops unless the chip is SM8850; the exact
device model is logged. An Exynos 2400 unit (Z Flip7 FE, s5e9945) was connected for a speed test only (no model, no call).

**ST-1r note 2 (S, 21 Nov 14:43, before any counted call; Shubham: "a option"):** no SM8850 unit is hosted in India (only Vietnam,
whose upload link ran ~0.3 MB/s), so the run uses an **India-hosted Galaxy Z Fold7 (Snapdragon 8 Elite for Galaxy, SM8750 /
v79)** — the chip of G's SM8750 dev kit — and the **Llama 3.2 3B** (pure Q4_0, sha256 5aa3ece50ab33d09, as every board run),
so the result is a **retail phone vs dev kit on the same chip, model and prompts** as ST-1's SM8750 arms (G3: default record
265 / 298, the HMX cap 0). Package: pin-hmxcap 29fde96d6 (v79 HTP library). Arms D / C / L, measures and readings as above,
with "v81" read as "v79". Driver flags `--soc SM8750 --model 3B` (the driver stops on any other chip or model sha). A 4th
generation (v81) is not covered; recorded as a limit.

**ST-1r note 3 (S, 21 Nov 14:51, before any counted call):** an India-hosted **Galaxy Z Fold8 (SM8850 / v81)** is also bookable. The run
uses **whichever of the two is connected — the Fold8 (SM8850) preferred, else the Fold7 (SM8750)** — with the **3B** in both
cases (note 2); the HTP library matches the chip (v81 or v79). The driver is started with `--soc` equal to the connected chip and
stops on any other. Design, arms, measures and readings unchanged; the exact device model and chip are logged.

**ST-1r note 4 (S, 21 Nov 15:38): not run; withdrawn.** Remote Test Lab's debug link dropped repeatedly (US / Vietnam unit ~0.3 MB/s and
stalls; India Z Fold7 SM-F966B ~0.35 MB/s with a disconnect every few minutes), so the model never reached a phone and **no
counted call was made**. Established along the way, not as a result: llama.cpp 29fde96d6 loads and lists the NPU (`HTP0`) on a
retail Galaxy S26 Ultra (SM8850) and Galaxy Z Fold7 (SM8750) over RTL. Driver and notes kept for a future attempt with a local phone.

**ST-1r retry handoff (G, staged 25 Nov 2026):** physical retail Snapdragon preferred. Before any counted call, claim the slot and record actual device/SoC, firmware, full model and package hashes, planned context and deadline. Keep the previous withdrawn attempt intact; use a fresh results path. Require successful all-layer HTP0 smoke inference, the cap marker only in C, stable connection and readable temperature. Keep D/C/L and the registered reading rules unless the device-specific note explicitly changes and freezes them beforehand. Do not classify a failed or truncated comparison as a clean stock result.

## Amendment M9-S114 (Cai et al.'s perplexity failure: does Phi-3.5 break at their 128-token windows on our build?), SM8650 (fixed 2026-11-21 16:08 laptop clock, BEFORE any call)
S (Shubham 21 Nov: "why can't we recreate the 1000"). Cai et al. (arXiv 2607.05475 v2, Sec. 3.4 / 6.2 / 6.3, Tables 4 and 7) report
llama.cpp NPU-W4 perplexity **> 1000 for Phi-3.5-mini and Qwen2.5-7B** ("numerical failures in llama.cpp's Hexagon execution path";
cause given as "an out-of-bounds DMA read"), on WikiText-2 test with **128-token windows** (84-token stride), llama.cpp commit
eadc418; Llama 3.2 1B / 3B were normal for them (NPU-W4 within 0.0–0.4 % of CPU-W4). M9-S108 used 512-token chunks and found Phi
normal. **Design:** M9-S108's SM8650 cell exactly (tool, text sha 173c87a5…, stock package 99b95488c, Phi-3.5 952d95c2… then 3B
5aa3ece5…, order D_a F_a C F_b D_b, cooling ≤ 35.1 °C and ≥ 10 min) **except `-c 128 --chunks 200`** (llama-perplexity's windows of 128
tokens, the second half of each scored; 25,600 tokens; their 84-token stride is not reproduced). Driver `results/nd/run_m9_s114.sh
sm8650`; output `results/nd/m9_ppl128_sm8650/`.
- **Reading (per model):** 1 **"the failure reproduces on our build"**: a default run's PPL > 100 or non-finite; then 1a "the fix
  removes it" if both F runs are < 1.05 × C; 2 **"no failure at 128-token windows on our build"**: every NPU run within 5 % of C
  (ASSUMED edge, range 2–10 %; affects only 2 vs 3); 3 other.
- **Expected (a guess):** 2 (their cause is a memory bug in another build). **Limits:** their exact window stride, sample and
  build are not reproduced; Qwen2.5-7B does not fit the board; one chip.

**Correction (S, same time) to `audit_2026-11-21.md` and `review_2026-11-21.md`:** the "+10–42 % NPU above CPU" attributed to Cai
et al. is their **W4A16** configurations (Table 7; mostly Genie); their **llama.cpp NPU-W4** cells are within 0.0–0.4 % of CPU-W4,
which **agrees** with M9-S108 (0.1–0.2 %). The "disagreement" recorded there is withdrawn for that part.

## Amendment ST-1a2 (Apple Neural Engine at maximum stress: bigger model, heat, concurrency, 1,500-call session, long answers; G's Mac) (fixed 2026-11-21 16:27 laptop clock, BEFORE any call; design by S, runner and driver by G)
S (Shubham 21 Nov: "these tests are our final chance for ANE and Intel variations; make them as vigorous and stressful as
possible"). ST-1a's runner (`bench/nd_ane_llm.py`, ANEMLL 0.3.4 builds with logits, top-20 log-probabilities in the llama.cpp
`tokens` schema), prompts (`nd_m9_first20.json`, pinned date) and measures; new: **Llama 3.2 3B** (ANEMLL 0.3.4 build, largest
context it ships; file sha256s logged before any call) and the stresses below. **Heat:** `yes > /dev/null` (or stress-ng) on every
CPU core **plus a GPU load** (llama.cpp Metal, `-ngl 99`, generating continuously on another model), started 10 min before each hot
arm and held to its end; thermal pressure from `sudo powermetrics --samplers thermal` every 12 calls (Gagan's password; if refused,
"no thermal reading", arms still run). **Arms, order fixed (≥ 10 min idle and no load between arms):** C_a 3B cool 300 (cap 60);
**H** 3B hot 600; **P** 3B hot, **two runner processes at once** on the ANE, 300 each (prompt lists offset by 10, as M9-S101g);
**L** 3B hot **1,500** back to back; **A** 3B hot, cap = min(400, context − longest prompt) on the prompts that fit, 300;
**H1** 1B hot 600; C_b 3B cool 300. Safety: the Mac's own throttling; any arm with a crash or thermal shutdown is reported, not rerun.
- **Measure / readings as ST-1a** (record / ids / text odd calls, first 2 set aside per process): 1 **"the ANE repeats even hot,
  bigger and concurrent"**: 0 record-level odd calls in every arm; 2 "probabilities wobble, text holds"; 3 **"answers change on
  the ANE"**: text-level odd > 0 in an arm. Report P's cross-process comparison too (same prompt, two processes).
- **Limits:** Core ML not llama.cpp; ANEMLL's LUT quantization; chip temperature not readable (pressure levels only); 8B does not
  fit 24 GB. Driver `results/nd/run_st1a2_mac.sh`, output `results/nd/st1a2_mac/`.

**ST-1a2 runner notes (G, 21 Nov 16:57 laptop clock, BEFORE any counted call; only pilot calls have run):**
1. **3B build:** no ANEMLL 0.3.4 build of Llama 3.2 3B exists on Hugging Face (search 21 Nov 16:5x). The only 3B with a context
   that fits our prompts (630–815 tokens + cap) is `anemll/anemll-LLAMA-3.2-3B_ctx1024_LUT8_iOS`, rev
   **018b2eac713c7b92c5b10b23b46be25547c7c497**: **ANEMLL 0.2.0**, context 1024, LUT8 (embeddings, FFN, head), **4 FFN chunks**
   sharing one KV state (`model_model_kv_cache_0` [56, 8, 1024, 128]), **full logits** (8 × 16,032). Its name says "Meta-Llama-3.2-3B"
   (base or Instruct not stated); it follows the agent's JSON format in the pilot. 114 file sha256s in
   `results/nd/st1a2_mac/model_file_sha256_3b.json`. The 1B (arm H1) is ST-1a's 0.3.4 build.
2. **Runner:** `bench/nd_ane_llm.py` now runs every FFN chunk in order with one shared state (as ANEMLL's chat.py) and takes
   `--offset` (P's lists offset by 10). Tests 7 pass (offset mutation caught); **the 1B reproduces ST-1a A_a bit for bit** after
   the change (prompts 0 and 1).
3. **Prompts:** the 3B's own template gives token ids **identical to ST-1a's** (`prompt_ids.json` sha ed199444…).
4. **Arm A cap:** min(400, 1024 − 815) = **209**; all 20 prompts fit.
5. **On the ANE (no sudo for powermetrics):** pilot (prompt 0, cap 60, 2 calls after a warm-up): **CPU_AND_NE 4.89 s vs CPU_AND_GPU
   33.6 s** (6.9×), the same tokens. **CPU_ONLY crashes inside Core ML (SIGSEGV in `predict`) for this build**, so the contrast is
   NE vs GPU. Both repeated themselves.
6. **Heat:** `yes` on all 10 cores + host llama.cpp Metal (99b95488c, `-ngl 99`, Qwen2.5-3B Q4_0, 512-token answers non-stop;
   tested at 50.7 tok/s); 10 min warm-up before each hot arm. Thermal: `pmset -g therm` every 12 calls; `sudo powermetrics` not
   available, so "no thermal reading" in the registered sense.
7. **G's additions, run AFTER the seven registered arms (they cannot affect them; standing OK; reported separately, same readings):**
   **X3** three runner processes at once, hot (3B offset 0, 3B offset 10, 1B offset 5), 300 calls each; **X8** 3B hot 300 with the
   GPU load from **Llama 3.1 8B Q4_0** instead of Qwen-3B; **XB** 3B 300 with **bursty load** (CPU + GPU on 30 s / off 30 s through
   the arm); **XM** 3B hot 300 while a process holds **8 GB** of memory. ≥ 10 min idle and no load between arms, as the others.

## Amendment ST-1i3 (Intel Meteor Lake NPU at maximum stress: a 7–8B model, CPU + iGPU heat, concurrency, 1,500 calls, 2,500 + 400 tokens; Aarav's laptop) (fixed 2026-11-21 16:27 laptop clock, BEFORE any call)
S (same request). ST-1i / ST-1i2's prompts (`nd_stress_ids.json`), OpenVINO GenAI NPU pipeline, greedy, and the probability-level
fingerprint (ids + exact answer-score bits, `bench.nd_intel.score_level`). **Big model:** Llama 3.1 8B Instruct int4 (`optimum-cli
export openvino --weight-format int4 --sym --group-size -1 --ratio 1.0`), or, if its export or NPU load fails for memory,
Qwen2.5-7B-Instruct with the same recipe (the choice and the reason logged before any counted call); file sha256s logged.
**Heat:** stress-ng on every CPU core **plus the iGPU busy** (the ST-1i 3B on OpenVINO `GPU`, generating continuously), from 120 s
before each hot arm to its end; watchdog stops both loads at cpu ≥ 95 °C. **Arms, order fixed (≥ 10 min idle and cpu ≤ 50 °C before
cool arms):** S_a big cool 300 (16 tokens); **H** big hot 600; **P** big hot, **two NPU pipelines in two processes at once**, 300 each
(if the NPU refuses a second pipeline: "P not run", logged); **L** big hot **1,500**; **A** big hot, the 6 × 2,500-token prompts
(else the 1,400-token ones if 2,500 + 400 does not fit), **400-token answers**, 300; **H3** the ST-1i 3B hot 600; S_b big cool 300.
- **Readings as ST-1i2** (score level, token-id level, text): 1 "the Intel NPU repeats even hot, bigger and concurrent"; 2
  "probability-only wobble"; 3 "answers change". **Limits:** NPU temperature not readable (CPU package only); OpenVINO, not
  llama.cpp; one laptop. Driver `results/nd/run_st1i3_intel.py` (S), output `results/nd/st1i3_intel/`.

**ST-1i3 note 1 (S, 21 Nov 16:28, before any call):** if exporting the big model needs more memory than the laptop has (an 8B fp16
export needs ~30 GB), a **pre-converted int4 OpenVINO model published by Intel on Hugging Face** (the `OpenVINO/` organisation,
e.g. a Llama 3.1 8B Instruct or Qwen2.5 7B Instruct int4 build) may be used instead; its repository, revision and file sha256s are
logged before the first call (`big_model_sha.json`). Everything else unchanged.

**M9-S109 note 1 (G, 21 Nov 16:49, BEFORE any M9-S109 call):** its first start (10:38) wrote to M9-49's folder
`results/nd/m9_bgload_sm8750/`, found M9-49's finished arm files (Q_a L_a L_b Q_b, 17 Nov) and skipped every arm as "already done":
**no M9-S109 call was made.** The driver now writes to its own folder `results/nd/m9_bgload_s109_sm8750/`; nothing else changes. It
runs on the SM8750 after M9-S115. M9-49's files were not modified (the driver only read their row counts).

## Amendment M9-S115 (the v79 twin of M9-S114: Cai et al.'s 128-token windows on the SM8750) (fixed 2026-11-21 16:45 laptop clock, BEFORE any call; G)
Under Gagan's standing OK (the SM8750 had been idle since 14:49; its only registered item left, M9-S112 8B, needs Gagan's manual
space step). **M9-S114 exactly, on the SM8750:** the same tool (`llama-perplexity`, stock package 99b95488c), text (sha 173c87a5…),
`-c 128 --chunks 200`, order D_a F_a C F_b D_b per model, **Phi-3.5 (952d95c2…) then 3B (5aa3ece5…)**; v79 settings: D = the
default 6 HVX threads, F = 3 threads (the v79 fix, as M9-S108's SM8750 cell), cooling ≤ 36.0 °C and ≥ 10 min. S's driver
unchanged: `ND_PPL_MODELS="Phi 3B" results/nd/run_m9_s114.sh sm8750`; output `results/nd/m9_ppl128_sm8750/`.
- **Reading (per model): M9-S114's, unchanged and in its words** (1 / 1a / 2 / 3; the 5 % edge as there).
- **Expected (a guess):** 2. **Limits:** as M9-S114; one board.

## Amendment M9-S116 (does the answer-change law predict NEW prompts? a pre-registered prediction test), SM8650 (fixed 2026-11-21 18:36 laptop clock, BEFORE any call; S)
**Why.** `reports/nd/prediction_formulas_2026-11-21.md` states a law, P(two runs differ) = 1 − (1 − γ(n))² · Π_i [1 − π(n) ·
S_ν(g_i / s(n, g_i))], fitted **post hoc** on the length sweeps (TEP prompts). A law fitted after the fact can be curve fitting; this
amendment tests it the other way round: parameters frozen now, predictions written before the test passes run, on prompts it has
never seen (boiler-agent text, a different domain).
- **Frozen before any call:** parameters `reports/data/nd_s116_params.json` (sha256 e9b47962…; `s116.py params`, noise fitted on
  clean runs with `zit2.tables2`) for v75_t4 (M9-S58's default arm `m9_distinct_sm8650` D_LA/D_LB, 4 threads), v75_t3
  (`length_sm8650`, 3 threads), v79_t6, v79_t5; code `bench/nd_hazard/s116.py` (sha256 57f84c54…) and `zit.py` (37909ab3…);
  sources `reports/data/nd_s116_sources.json` (sha256 b95796cf…: the 100 agent prompts of `nd_requests.json` in file order, joined
  6 at a time, 16 sources of 13,640–15,952 characters). The driver refuses to run if either data file's sha differs.
- **Design (per arm):** Llama 3.2 3B Q4_0 (pinned build 99b95488c), lengths 1,400 / 480 / 2,500 / 1,000 / 1,900 tokens (pass-A order;
  B reverses), 16 sources × 5 lengths = 80 prompts, 16 tokens with top-20 log-probabilities (the length sweep's call). Session **R**
  (2 reps) → the prediction is computed from R alone and written, with its sha256 and laptop time, to the log **before LA starts**;
  then **LA** (order A, 5 reps) and **LB** (order B, 5 reps). A new server and a cool start (≤ 35.1 °C, ≥ 600 s since the last
  session) for every session, as the sweeps the law was fitted on. **Arms (SM8650):** D = default 4 threads (params v75_t4), T3 =
  `GGML_HEXAGON_NHVX=3` (v75_t3). Driver `results/nd/run_m9_s116.sh sm8650`, output `results/nd/m9_s116_sm8650/`. The same driver
  runs the v79 twin (`sm8750`: D = 6 threads with the garbage law, T5 = 5 threads) if Gagan runs it.
- **Prediction (per prompt):** the reference call is the prompt's rep-1 call in R (rep 0 if rep 1 failed or is a garbage run;
  prompt excluded and listed if both are); p = law at the prompt's length with that call's 16 gaps.
- **Outcome:** within LA and within LB (each session's first 2 calls set aside), every pair of ok calls to the same prompt; a pair
  differs if its token ids differ. Rates are per prompt, then averaged over prompts.
- **Readings per arm:** **P1 rate:** |observed − predicted| ≤ max(0.03, 2 × the observed rate's standard error over prompts) → pass.
  **P2 shape:** per length, |obs − pred| ≤ max(0.05, 2 SE) in at least 4 of the 5 lengths → pass. **P3 skill:** pair-level Brier
  score of the law below both baselines frozen in the params file (the fit sweep's pooled rate; the fit sweep's rate at that
  length) → pass. **Across arms:** **P4 order:** the arm predicted higher is observed higher → pass. **Headline:** P1 passes in every
  arm → "the law predicts the new prompts' change rate"; in some → "partly"; in none → "does not". Reported whatever it says.
- **Expected (a guess, not a criterion):** P1 pass on T3, borderline on D (the D fit under-predicted by 0.04 out of sample); P3 fail
  or narrow (per-pair skill has been near zero).
- **Limits:** one model, one board; the law's heat dependence is not modelled (matched instead by the cool-start protocol); the
  agent prompts were written for a JSON-grammar task and are answered here as free text; joined prompts are unnatural text.

### M9-S116 runner note 1 (G, 2026-11-21 19:13 laptop time, before any LA/LB call)
- **What happened:** on the SM8750, arm D's session R finished normally at 19:12:03 (160 of 160 rows, 6 threads, 29/29
  layers offloaded). The driver's prediction step then failed: `bench/nd_hazard/zit.py` imports scipy, which was not
  installed in this laptop's `.venv`. The driver stopped, as designed. No LA or LB call had been made.
- **The fix:** installed scipy 1.18.1 (numpy 2.5.2) into `.venv`. Wrote the prediction with the driver's own command
  (`s116.py predict reports/data/nd_s116_params.json v79_t6 D_R.jsonl`), from the unchanged R file.
  - Pooled value: 0.2060. sha256 3226e5e54945081c6e0036fc966963dffe0ae69257d2857861be323637f314f3.
  - It was logged in the driver's format and pushed before the driver resumed.
  - A dry run to a scratch file, made first to check that the code ran, gave the same value.
- **Why by hand:** on resume, the driver skips a finished R pass with `continue`, and that also skips its prediction
  step. Rerunning R would have spent board time and replaced the reference data. The driver then resumes at LA with
  everything else unchanged.
- **M9-S109's chain:** it was waiting on the driver's pid, and I stopped it before it started anything. It is re-chained
  behind the resumed driver.

**M9-S101 note 1 (S, 21 Nov 20:55 laptop clock, BEFORE any counted M9-S101 call; Shubham: "do it"):** the registered C runner
cannot use the published dispatch library (LiteRT-LM C API v0.19.1 asks for `LiteRtDispatchQueryInterface`; Google Maven's
dispatch 2.3.2 exports the older `LiteRtDispatchGetApi`), so no M9-S101 call was ever made. **Changes, and only these:**
(1) **runner:** `NdLiteRtNpu` (Java, litertlm-android 0.17.1, which uses the older interface; `~/nd-litert-npu/jrunner`,
runner.jar sha256 cf23e870…, JNI lib 44f900f3…), run by `app_process` on the board, greedy (`SamplerConfig(1, 1.0, 1.0, 0)`),
answer cut after 60 pieces, a fresh session per call; the dispatch library is linked into the QNN folder and that folder is
given as the NPU library dir (smoke 18:21: the dispatch API loads `libQnnSystem.so` from its own folder). **Model (85d2ea51…),
QNN 2.34.0 libraries and dispatch 2.3.2 (22e2d581…) unchanged**, each checked by sha256 on the board. (2) **Record:** this API
gives no score, so a call's record is its **reply text only**; probability-only changes are invisible here. (3) **Prompts:**
because of (2), the agent prompts are replaced by **20 GSM8K questions** (`reports/data/nd_litert_gsm20.json`, sha256 12144d6b…,
the first 20 of `nd_gsm8k_requests.json`): M9-S66 found Gemma copies the agent prompts' example answer, so their text barely
varies and a text-only "holds" would be uninformative; free-text working exposes any flip (v79 GSM8K text changed in 63 % of
pairs). Arms (N_a, N_b, 300 calls = 20 × 15, rep-major), cooling, measure (`bench.nd_litert score`; `prompts_text_varying` is
now the record), readings, validity (`backend=npu` in each arm's runner log, ≥ 290 rows) **unchanged**. A smoke call (not
counted) first; the run stops before any counted call if it fails or the log lacks `backend=npu`. The end-of-run model removal
is dropped (nothing needs the space). Driver `results/nd/run_m9_s101j.sh`, folder `results/nd/m9_litert_npu_java_sm8650/`,
after M9-S116 and the smoke retry. **Expected (a guess):** holds (LiteRT compiles a fixed graph; no thread knob).

**ST-1i3 note 2 (S, 21 Nov 20:55 laptop clock, BEFORE any ST-1i3 call; Shubham: "do it", after A's 20:50 report):** no usable
7–8B model (no Intel-published Llama 3.1 8B int4; the published Qwen2.5-7B int4 is asymmetric group-128, not the NPU recipe,
and would receive Llama token ids from another vocabulary; exporting the 8B needs ~30 GB and root). **The "big" model is
therefore the ST-1i Llama 3.2 3B OpenVINO export itself** (same files and sha256s as ST-1i; `--big-name llama3.2-3b`).
Everything else as registered: arms S_a, H, P, L, A, H3, S_b in order (H3 is then a second hot 600 of the same model, kept so
the arm list is unchanged), heat, watchdog, cooling. **No iGPU heater** (OpenVINO lists no GPU device on this laptop): HOT =
stress-ng on every core only, logged as a deviation. **Score level:** OpenVINO's greedy NPU pipeline returns score 0.0 on every
call (A, ST-1i2), so reading 2 ("probability-only wobble") cannot be tested; ST-1i3 reports the **token-id and text levels
only**, and its score-level numbers are not quoted. Limits as registered, plus: no model-size step; CPU heat only.

**M9-S101 note 2 (S, 21 Nov 21:26 laptop clock, BEFORE any counted M9-S101 call):** note 1's smoke (21:19, not counted) stopped
the run: dispatch 2.3.2 refuses QNN 2.34.0's System library ("Qnn System library version 1.4.0 is mismatched. The minimum
supported version is 1.14.0"). An uncounted smoke at 21:24 with the **QNN runtime 2.50.0** libraries (Maven Central
`com.qualcomm.qti:qnn-runtime:2.50.0`, aar sha1 d97fcc57… = Maven's; libQnnHtp 30e29819…, libQnnHtpPrepare 9290ee98…,
libQnnHtpV75Skel 3e9774b7…, libQnnHtpV75Stub eca06fdf…, libQnnSystem ca9e5429…, pushed to the board folder `qnn250/`,
sha256 equal) **ran on the NPU**: QNN HTP loaded, the model's 2.34.0 context binaries accepted with the warning "older than the
current SDK (2.50.0)", `backend=npu`, status ok, 60 pieces in 884 ms; a few small graph partitions run on XNNPACK (CPU), as
LiteRT-LM's NPU models are built. **Change, and only this:** QNN runtime 2.50.0 instead of 2.34.0 (the model, the dispatch
library 2.3.2, the runner, prompts, arms, measure and readings as note 1). **Limit added:** runtime newer than the model's
compile SDK (2.34.0). Driver `results/nd/run_m9_s101j.sh` updated (QNN 2.50 sha256s; checks this note).

**M9-S101 note 3 (S, 21 Nov 21:28 laptop clock, BEFORE any counted M9-S101 call):** the driver's smoke check, copied from the C
runner, treated the log line "NPU accelerator could not be loaded and registered" as failure. With the Java runner that line is
a **second** environment's repeated registration (the first logs "NPU accelerator registered."), and it appears in the 21:24 and
21:27 smokes, which ran on the NPU. **Validity check made positive** (smoke and every arm's runner log): `backend=npu`, "NPU
accelerator registered.", `libQnnHtp.so` loaded ("Loaded qnn shared library"), "DispatchDelegate::Initialize", and neither
"Failed to initialize Dispatch API" nor a QNN System version error. Checked on both real smoke logs: the 2.50 smoke passes, the
2.34 smoke (21:19) fails. Nothing else changes.

## Amendment M9-S117 (LiteRT-LM on the Qualcomm NPU under three stress tiers: LITE, MEDIUM, VERY HARD; SM8650 and SM8750) (fixed 2026-11-21 21:42 laptop clock, BEFORE any call; S, Shubham: "make a vigorous stress test, divide it in arms lite, medium and very hard and queue it for both boards")
**Why.** M9-S101 (notes 1–3) asks whether LiteRT varies in ordinary use (short prompts, short answers, cool starts). llama.cpp's
variation grew with prompt length, answer length and heat, so LiteRT gets the same levers, as far as its compiled model allows
(KV 1,280 tokens: prompts ≤ ~900 with a 300-token answer; 2,500-token prompts are impossible here).
**Engine (as M9-S101 notes 1–3):** `NdLiteRtNpu` Java runner (runner.jar cf23e870…, litertlm-android 0.17.1 JNI 44f900f3…), QNN
runtime 2.50.0 (Maven), dispatch 2.3.2 (22e2d581…), greedy, a fresh session per call; Gemma 3 1B litert-community builds:
**SM8650** `…_sm8650.litertlm` (85d2ea51…), **SM8750** `…_sm8750.litertlm` (1904ceff…, = the Hub's LFS sha256, revision a9bd8564),
v75 / v79 HTP libraries from the same QNN 2.50.0 package. NPU use shown positively in every runner log (M9-S101 note 3's check).
**Prompts (the same 20 GSM8K questions in every tier, so tiers differ only in stress):** LITE `nd_litert_gsm20.json` (12144d6b…,
≤ 123 Gemma-3 tokens); MEDIUM `nd_s117_medium.json` (38e3bd69…, M2's padded versions, ≤ 508); VERY HARD `nd_s117_hard.json`
(a543fed8…, a 3,800-character block of M2's filler line, ≤ 844). Token counts from the Gemma 3 tokenizer (unsloth mirror,
vocab 262,145).
**Tiers (order fixed, per board):**
- **LITE:** 300 calls (20 × 15, rep-major), 60-piece answers, one process, cool start (≥ 10 min idle and cpu ≤ 35.1 °C SM8650 /
  36.0 °C SM8750).
- **MEDIUM:** 600 calls (20 × 30), 150-piece answers, one process, cool start.
- **VERY HARD:** **two runner processes at once** on the NPU, 600 calls each (the second list rotated by 10 prompts), 300-piece
  answers, started **straight after MEDIUM with no cooling** (hot). Watchdog: both runners stopped if cpu_max_c ≥ 95 °C (logged;
  the tier is scored on what ran). If the second process does not run on the NPU (its log fails the check), that is logged as
  "second NPU process refused" and the tier is scored on process 1.
- Chip temperature every 30 s through every tier (`<tier>.temps.txt`); a 3-h cap per runner; smoke first (not counted): the
  longest VERY HARD prompt with a 300-piece answer must return ok on the NPU, else the run stops before any counted call.
**Measure** (`bench.nd_litert score`, first 2 calls of each process set aside; record = reply text, as M9-S101 note 1):
per process file **holds** (no prompt with two reply texts, no failed call) / **varies** (≥ 1 prompt with two texts) / **fails**
(failed calls, no text change). A tier varies if any of its files varies (then fails, then holds). **Study reading per board:**
"LiteRT NPU holds at every tier" / "varies from tier X" / "holds its text but fails calls from tier X". **Secondary:** VERY
HARD prompts whose modal reply differs between the two concurrent processes; hottest temperature per tier; median latency.
**Validity:** every file ≥ 95 % of its calls as rows; NPU check passed. Code `bench/nd_litert_s117.py` (tests 5, mutations 2 / 2),
driver `results/nd/run_m9_s117.sh <chip>`, laptop files fetched and sha-checked by `results/nd/setup_litert_s117.sh`.
**Order.** SM8650: after M9-S101 (Java runner) ends (~21:50), ~2–2.5 h. SM8750: G's board, after his M9-S116 arm T5 and his
queue's order (G decides), from a laptop set up by the setup script.
**Expected (a guess):** holds at every tier (a fixed compiled graph, no thread knob). **Limits:** one model (Gemma 3 1B), text
record only (no scores from this API), prompts ≤ 844 tokens, CPU temperature only, QNN runtime newer than the models' 2.34.0
compile SDK, phone NPU via Android's app_process.

**ST-1i3 note 3 (S, 21 Nov 23:41 laptop clock, BEFORE any ST-1i3 call; Shubham: "ok do it", after A's 22:20 report that
ST-1i2's arm H was not hot):** in ST-1i2, `stress-ng --cpu 0` took this laptop to 101 °C inside the 120-s preheat and the
watchdog killed the load before the arm began, so H ran cool. ST-1i3's hot arms used the same load and watchdog and would have
done the same. Two changes, nothing else: (1) **heat hold:** the loads run in their own process groups and the watchdog
**pauses** them (SIGSTOP to the group, so stress-ng's workers stop too) at cpu ≥ 95 °C and **resumes** them (SIGCONT) at
cpu ≤ 90 °C, polling every 2 s; it never kills them mid-arm. An arm is **hot** only if its median CPU temperature during the
calls is ≥ 75 °C (ST-1i2's cool arms: median 51 °C); an arm below that is reported "not hot", as ST-1i2's H. Pauses and paused
seconds are logged per arm. (2) **Arms trimmed to the hot ones** (ST-1i2 already gives two cool arms of the same 3B, 0 / 300
varying each; more cool or back-to-back calls only tighten a bound already below 1 %): **H** hot 300, **P** hot two processes
× 300, **A** hot 2,500-token prompts + 400-token answers × 300; S_a, L, H3 (note 2 made it a copy of H) and S_b are dropped.
1,200 calls, ~4 h. Readings, measure, model (note 2) and limits unchanged. Driver `results/nd/run_st1i3_intel.py` (checks this
note); tests `tests/test_nd_st1i3_hold.py` (3; mutations: resume threshold, parent-only signal, both caught).

## Amendment M9-S118 (llama.cpp with Gemma 3 1B on M9-S117's exact LiteRT tiers: a matched backend contrast; SM8650 and SM8750) (fixed 2026-11-21 23:41 laptop clock, BEFORE any call; S, Shubham: "shouldn't we run litert where the llama.cpp varied already")
**Why.** Google publishes Qualcomm NPU builds of one chat model only (litert-community: Gemma 3 1B; also a 270M), so LiteRT
cannot run the models whose replies changed under llama.cpp (Llama 3B, Qwen, SmolLM2, gemma-2-2b). And on Gemma 3 1B,
llama.cpp's replies never changed in our earlier runs (m1b SM8650: 0 / 4,500 pairs; M9-7 SM8750: probabilities varied on 3 / 20
prompts, replies 0 / 200), on short agent prompts with short answers. So a LiteRT zero in M9-S117 does not yet separate the
backends. M9-S118 runs **the same model on llama.cpp under M9-S117's exact tiers**, so every tier is a matched pair: same chip,
same 20 GSM8K questions and paddings, same answer length, same order and cooling.
**Engine:** the pinned llama.cpp build (99b95488c), NPU lane (`bench.board start npu`, -c 4096 -np 1 --cache-ram 0, -fit off),
**default thread count** (SM8650 4, SM8750 6; checked in the lane log, as M9-S116) with every layer on HTP0 (checked);
`gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf` (sha256 3a229fec…, `bench.board.CANDIDATES`). A new server per tier.
**Calls:** `/completion`, the prompt as **raw text** (no chat template; BOS as the GGUF says), greedy (temperature 0, top-k 1,
seed 0), cache_prompt false, `n_predict` = M9-S117's pieces (one piece is one decode step), so the prompt and length match
the LiteRT runner (no template, greedy, fresh session, capped pieces). Client `bench/nd_s118.py`.
**Tiers (order fixed, per board, as M9-S117):** LITE `nd_litert_gsm20.json` (12144d6b…) 300 calls (×15), 60 tokens, cool start
(≥ 10 min idle, cpu ≤ 35.1 °C SM8650 / 36.0 °C SM8750); MEDIUM `nd_s117_medium.json` (38e3bd69…) 600 (×30), 150 tokens, cool
start; VERY HARD `nd_s117_hard.json` (a543fed8…) 600 (×30), 300 tokens, **straight after MEDIUM with no cooling** (hot), watchdog
stops the lane at cpu ≥ 95 °C. **Deviation from M9-S117, fixed now:** VERY HARD is **one process** (the lane serves one call at
a time; a second NPU server is not part of our tested setup), where LiteRT ran two at once; temperatures are logged every 30 s in
every tier so the two backends' tiers can be compared at the heat they actually reached. Smoke first (not counted): the longest
VERY HARD prompt with 300 tokens must return ok, else stop before any counted call.
**Measure:** the same code as M9-S117 (`bench.nd_litert_s117 read`, record = reply text, first 2 calls set aside): holds /
varies / fails per tier. **Matched reading per tier** (`bench.nd_s118 contrast`, llama.cpp vs M9-S117 on the same board):
**"contrast: llama.cpp varies, LiteRT holds"** / "no contrast: both hold" / "both vary" / "reverse: LiteRT varies, llama.cpp
holds" (failed calls named). **Secondary (llama.cpp only, not compared):** prompts whose token ids + log-probabilities vary
(`bench.nd_s118 probs`); hottest temperature and median latency per tier. **Validity:** each tier ≥ 95 % of its calls as rows;
thread count and full offload shown.
**Order.** SM8650: straight after M9-S117 ends (~00:00), ~2–4 h (measured in the smoke). SM8750: after M9-S117 there (G's
queue; the GGUF was on that board for M9-7 and the lane checks its sha256 before starting; if it has since been removed
for space, G pushes it again, 720 MB, sha256 checked after the push).
**Expected (a guess):** llama.cpp varies in VERY HARD at least on the SM8750 (hot, 300-token answers, 6 threads), and LiteRT
holds, i.e. "contrast" there; on the SM8650 at 4 threads, "no contrast" is as likely. **Limits:** one model; the GGUF
(Google's QAT checkpoint, our Q4_0 recipe) and the litertlm (Google's own q4 conversion) are not bit-identical weights; one
VERY HARD process against LiteRT's two; text level only for the contrast; CPU temperature only.

**M9-S117 note 1 (S, 22 Nov 00:03 laptop clock, BEFORE any SM8750 VERY HARD call; Shubham chose "raise stop to 105 °C" after
G's 23:58 heat flag; applies to the SM8750 only, and to M9-S118's SM8750 VERY HARD so both backends' tiers match):** on the
SM8750, LiteRT's LITE tier alone took cpu_max_c from 42.6 to 105.0 °C within ~90 s and held 104.6–105.0 for ~1.5 min before
throttling (G, `LITE.temps.txt`), so the registered 95 °C VERY HARD watchdog would stop the runners in the first minute and
leave too few calls to score. **Change, and only this:** on the SM8750 the VERY HARD watchdog stops the runners at
cpu_max_c ≥ **105 °C** (the level the chip reached and held by itself in LITE), set by `WATCHDOG_C=105.0` (the drivers refuse
any value other than 95.0 unless this note is in the file). **Procedure (the running driver is not edited):** the first VERY
HARD attempt runs as registered (95 °C); its files are kept as `VERY_HARD_try1_*` and not counted; VERY HARD is then rerun at
once (still hot, no cooling) with `WATCHDOG_C=105.0`, and that run is the counted tier. LITE, MEDIUM, the SM8650 (done at 95 °C,
never above 80.7 °C) and every reading unchanged. M9-S118 on the SM8750 runs with `WATCHDOG_C=105.0`. Limit added: the SM8750
VERY HARD tier starts a few minutes after MEDIUM instead of at once.

## Amendment M9-S119 (which VERY HARD lever makes LiteRT on the NPU vary? SM8650) (fixed 2026-11-22 01:14 laptop clock, BEFORE any call; S, Shubham: "queue it")
**Why.** M9-S117 SM8650 read "LiteRT NPU varies from tier VERY_HARD" (11 / 20 and 12 / 20 prompts, 22 and 20 odd of 596; LITE
and MEDIUM hold). VERY HARD changed several things at once: two NPU processes, long prompts (≤ 844 tokens) with 300-piece
answers, and heat (straight after MEDIUM; hottest 80.7 °C). LiteRT has no thread or power setting reachable from its Android
API (checked 22 Nov: `Backend.NPU` takes only the library folder; the native `num_hvx_threads` / `htp_performance_mode` options
are not exposed), so the cause can only be split by conditions. **Engine, files, runner, NPU check:** exactly M9-S117's SM8650
set (same sha256s; nothing new pushed). **Prompts:** `nd_s117_hard.json` (a543fed8…), 300-piece answers.
**Arms (order fixed; each a cool start: ≥ 10 min idle and cpu ≤ 35.1 °C; each process runs 30 blocks of 20 calls, one runner
process per block, rep-major; the same block structure in every arm so only the lever differs):**
- **A1:** one process, blocks back to back.
- **A3:** one process, each block starts only at cpu_max_c ≤ 50 °C (DESIGN, range 45–55; the heat held down).
- **A2:** two processes at once (second list rotated by 10 prompts), blocks back to back.
Watchdog 95 °C as M9-S117; temperatures every 30 s. Smoke first (not counted, see M9-S120).
**Measure:** M9-S117's per-file reading (holds / varies / fails, first 2 calls set aside, record = reply text) per arm (a two-file
arm varies if either file varies). **Registered reading (`bench.nd_litert_s119 lever`):** A3 varies → "long prompts and answers
alone"; else only A2 → **"two processes at once"**; else only A1 → "heat / back-to-back running (one process)"; A1 and A2 →
"heat and two processes"; none → "no single lever: each arm alone holds". **Validity:** each file ≥ 95 % of its 600 calls.
**Deviation from M9-S117, fixed now:** runner restarted every 20 calls (M9-S117 ran 600 calls per process); A2 differs from
VERY HARD only in the blocks and its cool start (VERY HARD began after MEDIUM at 62 °C). **Expected (a guess):** "two processes
at once". **Limits:** one model and chip; heat and session length move together in A1; CPU temperature only.

## Amendment M9-S120 (do LiteRT's VERY HARD changes flip right and wrong answers? SM8650) (fixed 2026-11-22 01:14 laptop clock, BEFORE any call; S)
**Why.** In VERY HARD the raw prompts made Gemma continue the filler, so the changes ("is" vs "was") cannot be right or wrong.
**Prompts:** `nd_s120_hard_tmpl.json` (ae9d32e8…): the same 20 prompts (filler + GSM8K question) wrapped in Gemma 3's chat turn
markers (`<start_of_turn>user\n` … `<end_of_turn>\n<start_of_turn>model\n`, control token ids 105 / 106 in the Gemma 3 tokenizer),
≤ 851 tokens, + 300 pieces ≤ 1,151 (KV 1,280); `answer` = GSM8K's. **Arm Q:** run by the M9-S119 driver after A2, the A2 design
(two processes, 30 blocks of 20, back to back, cool start). Smoke (not counted): the first Q prompt, 300 pieces, ok on the NPU,
its final number logged. **Measure (`bench.nd_litert_s119 answers`, both processes pooled, first 2 calls of each set aside):**
final number = the last "#### n" (`bench.nd_gsm8k.final_number`), right if equal to the normalised answer. **Readings:**
**"changes flip right and wrong answers"** (≥ 1 question with right and wrong calls) / "final answers change, never across
right / wrong" / "final answers stable"; **no reading** if fewer than 50 % of ok calls carry a final number (DESIGN). Also
reported: accuracy, questions with answer changes, the text reading (M9-S117's measure). **Expected (a guess):** a few flips if
Q varies as VERY HARD did. **Limits:** 20 questions; Gemma 3 1B's maths is weak (wrong answers can also be stable).
Code `bench/nd_litert_s119.py` (tests `tests/test_nd_litert_s119.py`, 3; mutations 3 / 3 caught), driver
`results/nd/run_m9_s119.sh` (SM8650, starts after M9-S118; ~6 h).

## Amendment M9-S121 (does keeping the chip cool fix Qualcomm Genie? SM8750) (fixed 2026-11-22 01:14 laptop clock, BEFORE any call; design S, driver and run G; Shubham: "queue it")
**Why.** Genie 1B on v79 changed answers under every ST-2 lever (89 odd in ~2,100 calls), 88 of the 89 above 85 °C; at matched
75–85 °C both chips agree (review 21 Nov §B); Genie's only thread knob does not fix it (n-threads 1: 7 odd). Post hoc, heat looks
like the cause; this tests it as a fix. **Engine and prompts:** exactly ST-2 arm A2 on the SM8750 (Genie, Llama 3.2 1B export,
the 1,400-token prompt set, answers up to 200 tokens, n-threads as ST-2's default), 300 calls per arm.
**Arms (order fixed):** **C** (cool hold): cool start (≥ 10 min idle, cpu ≤ 36 °C), then **every call starts only at cpu_max_c
≤ 80 °C** (DESIGN, range 75–82; below the 85 °C where 88 / 89 odd calls fell); **B** (back to back, the ST-2 A2 repeat): cool
start, no holds. Temperature logged at every call start. **Measure:** ST-2's (`bench.nd_stress analyse`, first 2 calls set aside):
odd calls and prompts varying per arm. **Readings:** 1 **"staying below 80 °C fixes Genie"**: C 0 odd and B ≥ 5 odd; 2 "heat is
not the whole cause": C ≥ 1 odd; 3 **no reading**: B < 5 odd (the positive control did not vary). Also reported: C's time cost
(waiting) against B. **Limits:** one model and chip; CPU temperature only; B is a repeat, not the original ST-2 run.

**M9-S121 runner note 1 (G, 2026-11-22 01:42 laptop clock, BEFORE any M9-S121 call).** Driver `results/nd/run_m9_s121.sh` (mine, as the
amendment says). It reuses ST-2 G4's arm A2 settings unchanged:
- **Engine and prompts:** `genie_config_nd_cap200_sm8750.json` (board sha256 319fca35…, checked before the run),
  `nd_stress_genie_1400.json` (53128df5…) × 50 reps = 300 calls per arm, the same QAIRT library paths.
- **Arm order and cooling:** C, then B; each starts cool (≥ 10 min idle and ≤ 36.0 °C).
- **Analysis:** `bench.nd_stress analyse` per arm.

**The hold (new code):** `bench.nd_genie run --hold-c 80`.
- Before each call it reads `cpu_max_c` (`bench.board`). Until the reading is ≤ 80.0 it sleeps 5 s and reads again; a missing
  reading counts as "not yet".
- Each row records `start_cpu_c` and `hold_wait_s`.
- **B** uses `--temp-each-call` with no hold, so every B row also carries its start temperature.
- **One difference from ST-2 A2:** ST-2 A2 read the temperature every 12 calls. Here B reads it before every call, which adds about 0.5 s
  of board query between calls. Recorded; I expect it to be immaterial.
- **Tests:** `tests/test_nd_genie.py` gains 3 (hold waits until ≤ limit and records it; no hold never waits; default rows unchanged); 18
  pass. **Mutations 2 / 2 caught:** the hold using `<` instead of `≤`, and the wait loop removed. Each fails the hold test.

**Slot:** on the SM8750 after M9-S118 (the driver waits on its pid).

## Amendment M9-S122 (does the flip-fitted law v2 predict a THIRD prompt family? a pre-registered prediction test, SM8650; SM8750 optional) (fixed 2026-11-22 02:21 laptop clock, BEFORE any call; S, Shubham: "ok queue it")
**Why.** v2 (`prediction_formulas_v2_2026-11-22.md`) fits the law's constants to the flips instead of the noise. It was chosen
after M9-S116 failed on the rate, so its M9-S116 numbers (rate 26–48 % low, AUC within length 0.82–0.90) are post hoc. This
test makes them a prediction. **Law and parameters (frozen now):** `bench/nd_hazard/s122.py` (v2's `flipfit.q`, the pair
formula and the garbage law of M9-S116) with constants fitted on the length sweeps (TEP prompts) and M9-S116 (boiler-agent
prompts) pooled: `reports/data/nd_s122_params.json` (sha256 1269ecc1…). Some constants sit at the optimizer's bounds (weakly
identified); the predictions, not the constants, are what is tested. **New prompts (never used in any fit):**
`reports/data/nd_s122_sources.json` (470cce27…): the 300 GSM8K questions of `nd_gsm8k_requests.json` joined 32 per source in
file order (9 sources, 2,649–3,085 Llama-3.2 tokens), cut at 1,400 / 480 / 2,500 / 1,000 / 1,900 tokens (45 prompts).
**Design (as M9-S116, `results/nd/run_m9_s122.sh` = M9-S116's driver with only the files, hashes and scorer changed):**
per arm, session R (2 reps) → the prediction written from R (sha256 and laptop time in the log) → test passes LA (order A) and
LB (order B), 5 reps each, a new server and a cool start (≤ 35.1 °C, ≥ 600 s) for every session, first 2 calls of a session
aside. **Arms:** SM8650 D (default 4 HVX threads, setting v75_t4) and T3 (`GGML_HEXAGON_NHVX=3`, v75_t3); the same driver runs
the SM8750 (D v79_t6, T5 v79_t5) if G queues it. **Readings (as M9-S116):** P1 rate (|obs − pred| ≤ max(0.03, 2 SE)), P2 shape
(≥ 4 / 5 lengths within max(0.05, 2 SE)), P3 skill (Brier below the constant and lookup baselines), P4 order across the two
arms, **plus P5 "which pairs change": mean within-length AUC of the per-prompt predictions ≥ 0.70** (DESIGN). **Expected (a
guess):** P3, P4, P5 pass; P1 fails low again if the family effect seen on M9-S116 recurs. Code tests `tests/test_nd_s122.py`
(4; mutations 3 / 3 caught). **Order:** SM8650 after M9-S119 / M9-S120 (~08:45), ~1.5 h.

**M9-S118 note 1 (S, 22 Nov 02:53 laptop clock, BEFORE any rerun call; G's 02:44 report; S's call as G asked: rerun):** on the
SM8750 the NPU llama-server stopped answering in MEDIUM after 49 calls (~02:10, just after a 103.1 °C peak; `/health` ok, every
later request cancelled with no tokens, 6 × 300-s timeouts), the board's second silent hang after M9-S115's 3B F_b stall. G
stopped the driver at 02:43. **Change, and only this:** a lane that fails **3 calls in a row** is treated as hung: its log is
saved (`<tier>.lane_at_hang<k>.log`), the lane is restarted (same checks: default threads, every layer on HTP0) and the tier
**resumes at the next planned call** (`bench.nd_s118 run --skip N --stop-after-fails 3`; every planned call is attempted once;
failed calls stay in the scored file); at most **2 restarts per tier**, then the tier stops and is scored on what ran (validity ≥
95 % of rows as registered). A watchdog stop (≥ `WATCHDOG_C`) is never followed by a restart. **SM8750 rerun:** LITE stands
(done); MEDIUM and VERY HARD run again from their cool start, after M9-S122 in G's queue, with `WATCHDOG_C=105.0` (M9-S117
note 1); the first MEDIUM attempt (49 ok + 6 timeouts) is kept as `MEDIUM_try1_*` and not counted. The hangs themselves are
reported (count, call, temperature). Tests `tests/test_nd_s118.py` (5; the resume and the streak reset each mutation-checked).

## Amendments M9-S124 – M9-S129 and M9-S120b (registered together, 2026-11-22 03:34 laptop clock, BEFORE any of their calls; S, Shubham: "queue everything", from the ranked list after `full_review_2026-11-22.md`)
Common to all: pinned build 99b95488c (llama.cpp rows) or M9-S117's LiteRT set (LiteRT rows); `-c 4096 -np 1 --cache-ram 0`
per server; cool start = ≥ 10 min idle and cpu ≤ 35.1 °C (SM8650) / 36.0 °C (SM8750); first 2 calls of each session set aside;
odd calls / prompts varying by `bench.nd_stress analyse` (llama.cpp, token record, with the text level also reported) or
`bench.nd_litert score` (LiteRT, text); watchdog at 95 °C (SM8650) / `WATCHDOG_C` per M9-S117 note 1 (SM8750); M9-S118 note 1's
hang guard on every llama.cpp client. Each test's driver checks this section before its first call.

**M9-S124 — two llama.cpp NPU processes at once (both chips).** Why: LiteRT varied only in its two-process tier, and M9-S119 A1
(one process, hotter) held 0 / 598; llama.cpp's `-np 2` (two slots in one server) varies even with the fix (M9-S101g). Two
separate NPU servers is the matched llama.cpp case. **Design:** Llama 3.2 3B, ST-1's 12 prompts (`nd_stress_ids.json`,
a3fc2c53…, token ids), 300 calls per client back to back. Arms in order, each a cool start: **D1** default, one server
(port 8080); **D2** default, two servers (8080 and 8084), two clients at once (second list rotated by 6); **F2** the thread fix
(SM8650 `GGML_HEXAGON_NHVX=1`, SM8750 `NHVX=3`), two servers, two clients. **Validity:** both servers healthy with every layer on
HTP0 (else "second NPU process refused", no reading for D2 / F2). **Readings:** (a) D2 vs D1: "two processes raise the variation"
if D2's odd rate is higher (Fisher exact, one-sided p < 0.05), else "no difference"; (b) F2: **"the fix holds with two
processes"** (0 odd in both files) / "the fix breaks with two processes" (≥ 1 odd that is not a first-occurrence call).
Order: SM8650 after M9-S122; SM8750 in G's queue.

**M9-S125 — randomised heat (SM8750, G runs).** Why: every heat claim so far uses temperatures the runs happened to reach.
**Design:** default (6 threads), Llama 3.2 3B, ST-1's 12 prompts; ONE server for the whole run (session age the same for both
groups); 30 blocks of 12 calls (one pass each); each block assigned **C** (wait until cpu ≤ 45 °C before the block) or **H**
(start at once) by `numpy.random.default_rng(125).permutation` of 15 C + 15 H (the list is fixed by that seed now). **Measure:**
odd calls per block; the block's start temperature. **Reading:** "heat causes it" if H blocks have more odd calls than C blocks
(Fisher exact on pooled calls, one-sided p < 0.05); "no heat effect" otherwise; secondary: odd share against block start
temperature (logistic). Limit: C's wait also adds idle time before the block.

**M9-S126 — flag risky replies from their margins (analysis; no new calls).** Post hoc on M9-S116 (v2 law, 22 Nov 03:3x):
re-asking the 20 % of prompts with the highest predicted change probability would catch 70 % (v75 4 thr) and 82 % (3 thr) of
changed pairs, 27 % and 49 % on v79 6 / 5 thr (garbage is not margin-driven), against 20 % for a random 20 %. **Registered
check:** on M9-S122's test passes (both chips, predictions written before the passes), the share of changed pairs caught by
the top 20 % of prompts by the written prediction; reading "the margin flag works" if ≥ 2× the random 20 % (i.e. ≥ 40 %).

**M9-S127 — does the fix hold under stress for two more models (SM8650; SM8750 optional).** Why: the fix's stress evidence is
Llama 3B; the six-model sweep (M9-S46) was short prompts. **Design:** Qwen3-1.7B and Llama-3.2-1B (both on the SM8650 board,
sha256 in `bench.board.CANDIDATES`); prompts = M9-S116's 16 boiler-agent sources cut to 1,400 and 2,500 tokens by each model's
own server (`bench.nd_length_sweep prepare`); per model arms **D** (default 4 threads) and **T** (`NHVX=1`), each 10 reps
(320 calls) back to back from a cool start. **Readings per model:** "the fix holds under stress" (T 0 odd, D varies) / "the fix
breaks" (T ≥ 1 odd that is not a first-occurrence call) / "no stress variation" (D does not vary: no fix reading).

**M9-S128 — the agent at the default under stress (driver to be written; registered design).** The 18 dev episodes through the
NPU lane as M9-S93, but back to back with no cooling between episodes (hot), default threads, two runs; measures as M9-S93
(replies, published top cause, actions, plant state differing between the runs). Reading "stress raises the decision changes"
if top-cause changes exceed M9-S93's default (4 / 3,560 ticks) by Fisher p < 0.05. Runs only after its driver is reviewed.

**M9-S129 — restart on garbage (SM8750, G runs).** Why: garbage arrives in bursts (P(garbage | garbage) 0.74–0.89).
**Design:** default 6 threads, Llama 3.2 3B, ST-1's 12 prompts, 300 planned calls per arm, cool start each: **N** no action;
**R** after any garbage call (`bench.nd_stress.garbage`), stop and restart the server before the next planned call. **Measure:**
garbage share, mean burst length, restarts, time. **Reading:** "a restart breaks the bursts" if R's garbage share is lower than
N's (Fisher one-sided p < 0.05).

**M9-S120b — LiteRT answers right / wrong under its varying condition (SM8650).** Replaces M9-S120's empty-reply design
(M9-S120 still scored as registered). Prompts `nd_litert_gsm20.json` (12144d6b…, which LiteRT answers as worked maths in
LITE), 300-piece answers. **Q2:** LiteRT, two processes, 30 blocks of 20 per process (M9-S119's runner), cool start;
**QL:** llama.cpp Gemma 3 1B (M9-S118's client), one process, 600 calls, cool start. Measures and readings as M9-S120
(`bench.nd_litert_s119 answers` + text reading) for each. SM8650 after M9-S124.

**Also queued (not a board test):** a one-command phone checker (`tools/`), TASKS 9.3, before 30 Nov.

## Amendment M9-S123 (LiteRT on non-Qualcomm phone NPUs: vivo X300 / MediaTek and Google Pixel / Tensor; arriving 30 Nov) (fixed 2026-11-22 04:08 laptop clock, BEFORE any phone call; S, Shubham: "do all of this")
**Why.** LiteRT on the Qualcomm NPU varies only in M9-S117's VERY HARD tier (both boards); one process held even hotter
(M9-S119 A1, interim). The same model and tiers on other vendors' NPUs say whether this is Qualcomm's stack or LiteRT under
concurrent load. **Phones:** vivo X300 (Dimensity 9500; expected `ro.soc.model` MT6993) and a Google Pixel (only if its Tensor is
G5 or G6: Google publishes no LiteRT NPU build for older Tensors). **Engine:** LiteRT-LM Android 0.17.1 via `runner2.jar`
(`device/litert_jrunner`, the `ND_BACKEND` switch: `npu` with the MediaTek dispatch library, `google_tensor` for the Pixel);
dispatch libraries `litert-npu-runtime-mediatek` / `-google-tensor` 2.3.2 (Google Maven, sha1 checked); models from
litert-community/Gemma3-1B-IT at revision a9bd8564: `…_q4_ekv1280_mt6993.litertlm` (4-bit, as the Qualcomm builds) and
`…_q8_ekv1280_Google_Tensor_G5|G6.litertlm` (**8-bit**: a stated difference for the Pixel). Hashes in
`reports/data/nd_phone_files.json`. **Order per phone:** `bench.nd_phone_check probe` (read-only) → push + sha check → smoke
(one call; must show NPU use: the runner's backend line and no "Failed to initialize Dispatch API"; else **"NPU not reachable on
this phone", no reading**) → the counted tiers. `bench.nd_phone_check run` screening calls are **not counted**.
**Tiers (counted; exactly M9-S117's prompts, pieces, call counts and order):** LITE (cool start), MEDIUM (cool start), VERY HARD
(two processes, straight after MEDIUM), then **A1** (one process, VERY HARD prompts, 30 blocks of 20, cool start, as M9-S119).
Cool start on a phone = ≥ 10 min idle and the hottest CPU-like zone ≤ 40 °C (DESIGN: phones idle warmer than the boards; range
35–45); temperatures every 30 s (all zones; `nd_phone_check.temps`); a watchdog stops the runners at a CPU-like zone ≥ 95 °C.
**Measure and readings:** M9-S117's (`bench.nd_litert_s117 read`; text record) per phone and tier, plus A1 by M9-S119's rule.
**Cross-vendor reading:** "LiteRT varies only on the Qualcomm NPU" if every tier and A1 hold on every non-Qualcomm phone that
ran; "LiteRT varies across vendors under two processes" if VERY HARD varies and A1 holds on a non-Qualcomm phone; "LiteRT varies
across vendors" if A1 or an earlier tier also varies there. **Validity:** each file ≥ 95 % of its calls as rows; chip id as
expected. **Driver** `results/nd/run_m9_s123.sh` (to be written before 30 Nov; it checks this section). **Limits:** retail
phones (background services, vendor thermal policy), the Pixel's 8-bit model, CPU-zone temperatures only.

**M9-S123 result (S, 2026-12-01 03:59 laptop clock; vivo V2515, MediaTek MT6993, Android 17; run 00:41-03:58):** valid (every file >= 95 % of its calls; chip MT6993 as expected; smoke and every runner log show the MediaTek dispatch library and NeuronAdapter loaded, no dispatch failure; no watchdog trip; battery current not readable without root, so no energy). **Every tier holds:** LITE 0 / 298 odd; MEDIUM 0 / 598; **VERY_HARD (two processes) 0 / 598 and 0 / 598** (0 of 20 prompts; hottest 65.9 C; median 6.7 / 7.4 s); A1 0 / 598 (median 4.0 s). **Registered cross-vendor reading (`bench.nd_s123 cross`, one phone): "LiteRT varies only on the Qualcomm NPU"**: on the Qualcomm NPU the same model family and design vary with two processes (SM8650: M9-S119 A2 65 + 49 / 1,196; newest stack M9-S211c 5 / 1,196). Limits: one MediaTek phone, the Pixel not run; the phone ran cooler than the boards (hottest 65.9 C), though M9-S211c varied at a 64 C median.

**M9-S128 note 1 (S, 22 Nov 04:14 laptop clock, BEFORE any M9-S128 call, while writing its driver):** M9-S93 already ran its 18
episodes back to back; only its arms started cool. So "back to back with no cooling between episodes" alone would repeat M9-S93.
**Made concrete, nothing else changed:** (1) a warm-up of 120 calls on ST-1's long prompts (`bench.nd_stress run`, not counted)
immediately before run H_a, so H_a starts hot; (2) run H_b starts straight after H_a with no cooling; (3) chip temperature at
every episode start is logged (`episodes.tsv`). Arms H_a, H_b at the default (4 threads), date pinned as M9-S93, M9-S93's
benchmark command and overlay. **Reading as registered:** `bench.nd_decisions` H_a vs H_b; "stress raises the decision changes"
if the published top cause differs on more ticks than M9-S93's default pair (4 of 3,560) by a one-sided Fisher exact test,
p < 0.05; else "no measurable rise". Driver `results/nd/run_m9_s128.sh` (SM8650, after M9-S127).

**M9-S127 runner note 1 (G, 2026-11-22 10:36 laptop clock, BEFORE any SM8750 M9-S127 call).** The amendment allows the SM8750 ("SM8750
optional"). The board's queue was empty, so I run it under the keep-the-board-busy rule, deciding conservatively.
- **Driver:** `results/nd/run_m9_s127_sm8750.sh`, a copy of S's `run_m9_s127.sh` that changes **only the chip values**, as every
  earlier SM8750 twin did:
  - serial 1d9c8f40; SOC SM8750; cool start ≤ 36.0 °C;
  - **D = the default 6 threads; T = `GGML_HEXAGON_NHVX=3`** (the validated v79 thread fix, M9-35 / M9-39; the v75 fix is 1);
  - the lane check expects 6 / 3 threads;
  - **watchdog 105 °C** (as M9-S117 note 1 and M9-S118 / S124 / S125 / S129 on this board; 95 °C trips here within a minute);
  - output `results/nd/m9_s127_sm8750/`.
- **Unchanged:** models, prompts, reps, the hang guard, the scorer (`bench.nd_s127 read`) and the readings.
- **One reading term:** "a first-occurrence call" is the 1-thread quirk (M9-S55's T1). With a 3-thread fix it is reported as
  counted, not set aside.
- Not S's run: S may void it or ask for a rerun.

## Amendments M9-S130 and M9-S131 (weakness fixes 11.9 and 11.15, SM8650) (fixed 2026-11-22 13:08 laptop clock, BEFORE any call; S, Shubham: "lets do this then … queue things for board")
**M9-S130 — randomised heat on the SM8650 (the v75 twin of M9-S125).** Why: M9-S125 made heat causal on v79 only (H 151 / 178
vs C 132 / 180 odd, p = 0.005). **Design exactly M9-S125** (ST-1's 12 prompts, ONE server for the whole run, 30 blocks of 12
in the seed-125 order H H C H C H C H H C C C C H H H C C H H C H C C C C C H H H, C = wait until cpu ≤ 45 °C before the block,
H = at once, block start temperatures logged, `bench.nd_s125_129 score125`), **only differences:** SM8650, default 4 HVX
threads, watchdog 95 °C. **Reading as M9-S125:** "heat causes it" if H blocks have more odd calls than C (Fisher one-sided
p < 0.05), else "no heat effect". Limit as M9-S125 (C's wait adds idle time). Driver `results/nd/run_m9_s130.sh`, after M9-S128.

**M9-S131 — CPU load at the default threads (SM8650).** Why: load was only ever tested with the fix (M9-49, M9-S87, M9-S109).
**Design exactly M9-S87** (20 agent prompts × 15, arms Q_a quiet, L_a load, L_b load, Q_b quiet, load = a second llama-server
on the CPU lane answering a continuous loop) **with the NPU lane at the default (4 HVX threads)**. At the default nearly every
record differs (m9 baselines), so the **primary measure is the reply text**: odd calls by text (first 2 calls of a session
aside) per arm; secondary the record level. **Reading:** "load raises the variation" if pooled L odd-by-text > pooled Q
(Fisher one-sided p < 0.05), else "no load effect". Driver `results/nd/run_m9_s131.sh`, after M9-S130.

## Amendments M9-S132, M9-S133, M9-S134 (SM8750 twins of M9-S119, M9-S128, M9-S131) (fixed 2026-11-22 13:18 laptop clock, BEFORE any call; S, Shubham: "shouldn't we run it on 8750 also"; G runs)
Each is its SM8650 original **unchanged except the board and its settings** (SM8750, serial from `ANDROID_SERIAL`, cool start
≤ 36.0 °C, default 6 HVX threads where llama.cpp runs). Readings exactly as the originals.
- **M9-S132 = M9-S119 on the SM8750** (LiteRT lever split): arms **A1** (one process, back to back), **A3** (one process, each
  block at cpu ≤ 50 °C), **A2** (two processes); M9-S117's SM8750 files (model 1904ceff…, QNN 2.50 v79 libraries); **no Q arm**
  (M9-S120's chat-marked prompts give empty replies). Watchdog **105 °C** (M9-S117 note 1: LiteRT took this chip to 105 °C in
  LITE). Reading `bench.nd_litert_s119 lever` as M9-S119. Driver `results/nd/run_m9_s132.sh`.
- **M9-S133 = M9-S128 (with note 1) on the SM8750** (the agent under stress): warm-up 120 ST-1 calls, H_a then H_b at the
  default, no cooling, temperature per episode; reference **M9-S95's default pair** (`results/nd/m9_agent_sm8750/ticks_D_a_D_b.json`);
  reading `bench.nd_s128` ("stress raises the decision changes" if the published top cause differs on more ticks than M9-S95's
  default pair by one-sided Fisher p < 0.05). No watchdog, as M9-S95. Driver `results/nd/run_m9_s133.sh`.
- **M9-S134 = M9-S131 on the SM8750** (CPU load at the default): arms Q_a, L_a, L_b, Q_b, text level primary, reading
  `bench.nd_s131`; no watchdog, as M9-49 (whose load arms reached 108 °C). Driver `results/nd/run_m9_s134.sh`.
**Order (G's queue, proposed):** M9-S132 → M9-S133 → M9-S134, then 11.10 (8B) if it is still open.

## Amendments M9-S135 and M9-S136 (weakness fix 11.5: which HMX matmuls carry the race) (fixed 2026-11-22 13:28 laptop clock, BEFORE any call; S, Shubham: "queue 11.5 … to whoever will do it", "start")
**Why.** The HMX-only cap (M9-S83 / S85 / S90) fixes the variation on every chip, but the paper can say only "multi-threaded
HMX work" (weakness 2, §8 item 4). This splits the HMX matmuls by the weight they multiply: attention projections
(`attn_q/k/v/output`) vs feed-forward (`ffn_gate/up/down`). Nothing is observed inside the kernels (M9-S61 / S47: probes
move the race), only thread counts change.
**Build `pin-hmxsel`:** `pin-hmxcap`'s patch (`paper_nd/patches/s83_hmxcap/`) plus one change: `ND_HMX_MATCH` (optional;
the board whitelist allows only `attn` or `ffn`) limits the `ND_HMX_NHVX` cap to HMX matmuls whose weight tensor (`src0`;
the first weight of a fused MUL_MAT_NX) has a name containing it. Unset = M9-S83's behaviour; `ND_HMX_NHVX` unset = 99b95488c's.
Kernel parameters are computed per op (no shape cache; checked in the source), so the name decides each op on its own. The
first 48 HMX decisions are printed ("nd hmxsel: <weight> rows=… threads=… capped|uncapped"). Commit 2e37d47f6 on 99b95488c
(branch `nd-hmxsel`), built in the pinned toolchain image by `bench/nd_build_m3.sh` (UI assets b11371); the commit and the
diff check against S83's patch go to `results/nd/m9_s135_build.txt`; the package must print that commit.
**M9-S135 (SM8650, S).** Llama 3.2 3B Q4_0 (pure, emb Q8), the 20 agent prompts of `reports/data/nd_m9_first20.json` × 5, first
2 calls of a session set aside, all arms on the `pin-hmxsel` package at the default 4 HVX threads, one server per arm, cooling
to ≤ 35.1 °C and ≥ 10 min between arms; the template date pinned (`ND_DATE_STRING="26 Jul 2024"`); no arm starts 20:20–21:00.
Palindromic arms: **D_a** (no cap), **A_a** (`ND_HMX_NHVX=1 ND_HMX_MATCH=attn`), **F_a** (`ND_HMX_NHVX=1 ND_HMX_MATCH=ffn`),
**C_a** (`ND_HMX_NHVX=1`, every HMX matmul), **C_b**, **F_b**, **A_b**, **D_b**.
- **Measures (as M9-S85):** per arm, the record-level bit-identical share and the number of prompts (of 20) whose record varies;
  odd calls; text-level varying prompts; median call time.
- **Validity:** (i) D varies (≥ 10 of 20 prompts varying in each D arm; M9-S85's D: 20 / 20); (ii) C fixes it (≤ 1 prompt varying in
  both C arms; M9-S85's C: 0 / 0); (iii) every lane log shows "hwinfo: threads 4"; (iv) in A and F arms the "nd hmxsel" lines
  show both capped and uncapped weights, and every capped weight's name contains the match. If (i) or (ii) fails the run gives
  **no reading**; if (iv) fails for an arm, that arm is void.
- **Reading, per class X ∈ {attn, ffn}:** "**X alone fixes it**" if X's arms have ≤ 1 prompt varying in both passes; "**X alone
  does not fix it**" if X's share < 0.95 in both passes; else "**partly**". Then: exactly one class fixes it → "the race sits in
  that class's HMX matmuls"; both fix it → "capping either class removes it (contention between concurrent HMX work, not one
  operation)"; neither fixes it → "it needs both capped (or lies in the remaining HMX matmuls: output head, KV products)". The
  "nd hmxsel" lines list what the remaining HMX matmuls are.
- **Cost:** A and F median call vs C and D (M9-S85: C 1.06× D).
- **Expected (a guess, not a hypothesis test):** FFN alone fixes it (the largest multiplies, most tiles per thread).
- **Limits:** one model, short prompts (≤ ~1 k tokens), one cap value; name matching depends on GGUF tensor names (Llama's
  standard names; checked in the log). A "fixes it" here is not tested under stress (a follow-up would be ST-1).
- Driver `results/nd/run_m9_s135.sh`, after M9-S131 on the SM8650.
**M9-S136 = M9-S135 on the SM8750 (G runs).** Unchanged except: serial 1d9c8f40, SOC SM8750, cool start ≤ 36.0 °C, default **6**
HVX threads (lane check expects 6), the package's `libggml-htp-v79.so`, output `results/nd/m9_s136_sm8750/`. Validity (ii) uses
M9-S90's v79 cap result (0 / 0). Readings as M9-S135. Driver `results/nd/run_m9_s135.sh sm8750`, after G's M9-S134. Not S's
run: S may void it or ask for a rerun.

**M9-S123 note 1 (S, 2026-11-22 13:42 laptop clock, BEFORE any phone call, while writing its driver `results/nd/run_m9_s123.sh`).**
Made concrete, nothing registered changed: (1) one phone per driver call, chip gate MT6993 or Tensor G5 / G6 (anything else stops
before a push); (2) LITE, MEDIUM, VERY HARD run one runner per process for the whole tier, as M9-S117; A1 restarts the runner per
block of 20, as M9-S119, its 30 blocks cut from VERY HARD's process-1 list; (3) the watchdog (≥ 95 °C, hottest CPU-like zone,
`nd_phone_check temps`) covers every tier and A1; (4) a file whose laptop sha256 is not in `reports/data/nd_phone_files.json`
stops the run, so **the Pixel's 8-bit model must be downloaded and its hash recorded there before its run** (not done: which
Pixel is still open); (5) scoring `bench.nd_s123 phone` (tiers by `bench.nd_litert_s117`'s rules, A1 by M9-S119's, files
< 95 % of their calls → "no reading"), then `bench.nd_s123 cross` over the phones. Dry runs against a stub `adb` (no phone):
the MT6993 path reached the smoke and stopped with "NPU not reachable on this phone" as designed; an MT6879 stopped at the chip gate.

**M9-S135 note 1 (S, 2026-11-22 14:16 laptop clock, BEFORE any M9-S135 call; the driver is waiting behind M9-S131).** Adds one **secondary
measure, reported and not part of the reading:** per arm, the share of calls whose full record equals C's answer for the same
prompt, and the number of off-C calls that recur (`bench.nd_clean check C_a,C_b <arm>`; `reports/nd/clean_answer_2026-11-22.md`).
Under the race reading of that report, A and F arms that do not fix it should still show C's answer as their stable record. The
design, readings and driver are unchanged (the measure is computed after the run from its files).

## Amendments M9-S137 to M9-S141 (from `reports/nd/clean_answer_2026-11-22.md`) (fixed 2026-11-22 14:32 laptop clock, BEFORE any call; S, Shubham: "queue it")
All use the "clean" measure of that report: a call is clean if its full record equals the HMX-cap answer for the same prompt
(`bench.nd_clean`). Date pinned (`ND_DATE_STRING="26 Jul 2024"`, or saved token ids), cooling ≤ 35.1 °C (SM8650) / 36.0 °C (SM8750)
and ≥ 10 min before every server start, no arm starts 20:20–21:00 laptop time.

**M9-S137 (SM8650) and M9-S138 (SM8750, G): which stage of an HMX matmul carries the race.** Build `pin-hmxinl` = 99b95488c + the
patches in `paper_nd/patches/` s83_hmxcap, s135_hmxsel, s137_hmxinl, applied in that order (`git am`; checked to reproduce S's source
exactly); `ND_HMX_INLINE` (`act`, `deq`, `out`, joined by `+`) makes those stages of every HMX matmul run with one thread (inline on the
calling thread); the mask travels to the DSP in `kparams->vtcm_src3_size` (never set or read for HMX matmuls at the pin) and the lane log
prints "nd hmxinline: … mask=N". **Built by Gagan** (Shubham, 22 Nov: "give the docker build to gagan"; S's laptop hung with the Docker VM
at 6.2 GB of 8 GB); his commit id and the package's sha256 go to `results/nd/m9_s137_build.txt`; the package must print that commit and
carry the v75 and v79 libraries. Llama 3.2 3B, the 20 agent prompts × 5, first 2 calls aside, default threads (4 / 6), palindromic arms
**D_a Ia_a Id_a Io_a I7_a C_a C_b I7_b Io_b Id_b Ia_b D_b** (D nothing inline; Ia / Id / Io one stage inline; I7 all three inline;
C `ND_HMX_NHVX=1`, the paper's fix).
- **Validity:** D varies (≥ 10 / 20 prompts in each D pass); C fixes it and **I7 fixes it** (≤ 1 prompt varying in both passes; I7 is the
  check that the mask reaches the DSP); every lane log shows the arm's mask and the default thread count. Otherwise **no reading**.
- **Reading per stage X:** "fixes it" if ≤ 1 prompt varies in both X passes; "does not fix it" if the bit-identical share < 0.95 in both;
  else "partly". Then: one stage fixes it → **"the race is in the <stage>"**; several → "any one of these stages inline removes it";
  none, while I7 does → **"no single stage: it needs two or more stages inline"**; else "partly …" (`bench.nd_s137`).
- **Secondary (reported):** clean share against C per arm; whether I7's records equal C's (the report's finding 4 predicts yes: chunk
  sizes do not change the arithmetic).
- **Expected (a guess):** the output copy (the 100 µs wait before it fixed v75 to ~1,400 tokens, M9-22). **Limits:** one model, short
  prompts. Driver `results/nd/run_m9_s137.sh sm8650|sm8750`; SM8650 after M9-S135, SM8750 after M9-S136.

**M9-S139 (SM8650) and M9-S140 (SM8750, G): a forward test of the per-token race hazard.** Prompts: M9-S38's six sources' saved token
ids cut at **250, 500, 1,000, 2,000** tokens (24 prompts; `reports/data/nd_s139_prompts.json`, sha256 14774cec…). Laws frozen in
`reports/data/nd_s139_laws.json` (sha256 d35ccced…): **A** P(clean) = exp(−λ L / 1000) (λ 1.347 v75, 1.276 v79, from the agent runs);
**B** P(clean) = exp(−a L 2^((T − 60)/d)) (v75 a = 2.13e-3, d = 11.7 °C; v79 a = 0.70e-3, d = 21.4 °C, from ST-1), T = the call's start
temperature. Package `pin-hmxsel` for every arm. Arms: **R** (reference, `ND_HMX_NHVX=1`, 2 reps; must not vary), **K_a, K_b** (default
threads, each call starts only when cpu_max_c ≤ 45.0 °C, 5 reps), **W_a, W_b** (default threads, 60 ST-1 warm-up calls not counted, then
5 reps back to back; temperature read before every call). Order R, K_a, W_a, W_b, K_b. `bench.nd_s139`.
- **Readings per law:** "holds" if ≥ 7 of the 8 cells (4 lengths × K / W) have their clean count inside the central 95 % binomial
  interval of the law's prediction; else "ranks the cells" if Spearman(prediction, observed) ≥ 0.8; else "fails". **P1** clean share
  falls with length in each of K and W; **P2** W ≤ K at every length.
- **Validity:** R never varies; ≥ 95 % of calls per arm ok; K calls that waited past the 15-min cap are counted and reported.
- **Expected:** A fails on W (heat); B ranks the cells. **Limits:** the M9-S38 TEP sources only; temperature is CPU-zone where no NPU zone.
  Driver `results/nd/run_m9_s139.sh sm8650|sm8750`; SM8650 after M9-S137 (or after M9-S135 if pin-hmxinl is not on the laptop yet);
  SM8750 after M9-S138.

**M9-S141 (SM8750, G): the 8B at the answer level, with its clean share predicted now.** M9-S112's agent design for Llama 3.1 8B
(`Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf`, sha256 cc8f3ba7…; the space step by Gagan by hand; the load test choosing one or two
NPU sessions), arms **D_a F_a F_b D_b** (D default 6 threads, F `ND_HMX_NHVX=1`), 20 agent prompts × 5, date pinned. It renews M9-S112,
whose no-start time (2026-11-22 12:00) has passed; **no step starts after 2026-12-03 12:00**. M9-S112's perplexity cell is not part of it.
- **Prediction (frozen now):** the 3B's hazard on v79 (λ = 1.276 per 1k tokens, M9-S90) × (8.03 / 3.21)^β, β = 1.17–1.73 (1B → 3B under
  ST-1 stress: v79 hazard ratio 3.05, v75 5.2, size ratio 2.59) → λ = 3.73–6.24 per 1k; at the agent prompts' median 722 tokens the 8B's
  **D clean share = 0.011–0.068** (the 3B's: 0.404, 69 / 171).
- **Readings:** M9-S112's readings 1–4 unchanged (does the race and the fix carry to the 8B); **R1** "the 8B hits it more often than the
  3B" if its pooled D clean share is below 69 / 171 (one-sided Fisher p < 0.05); **R2** "the size law holds" if the 95 % interval of the
  8B's D clean share overlaps 0.011–0.068, "too low" / "too high" otherwise.
- **Limits:** a two-session split (if the load test needs it) is a different path; one 8B. Driver `results/nd/run_m9_s141.sh`.

**M9-S123 note 2 (S, 2026-11-22 14:47 laptop clock, BEFORE any counted phone call).** A read-only probe of a Moto edge 60 pro (MediaTek MT6897,
Android 17) showed `/sys/class/thermal` is hidden from adb on a retail phone ("Permission denied", 0 zones), so the driver's cool-start
and watchdog readings would be empty and the cool wait would never end. **Made concrete, nothing registered changed:** when no thermal
zone is readable, `bench.nd_phone_check` uses the thermal service's live block ("Current temperatures from HAL" in
`dumpsys thermalservice`; the "Cached temperatures" block is skipped); CPU-like names give `cpu_max_c` as before, and an NPU / TPU /
APU-named reading is now also reported (`npu_max_c`, logged only). Test `test_hal_temps_reads_only_the_live_block` (mutation: reading
the cached block, caught).

## Amendment M9-S143 (SM8650, S): M9-S137 on ST-1's long prompts (fixed 2026-11-22 20:12 laptop clock, BEFORE any call; Shubham: "don't let the board be idle, queue something")
**Why.** M9-S137 locates the race by running one HMX-matmul stage inline, on ~720-token agent prompts. Longer prompts give more row chunks
per matmul and more hand-offs; this asks whether the same stage pattern holds there. **Design exactly M9-S137** (package `pin-hmxinl`,
commit in `results/nd/m9_s137_build.txt`; arms D_a Ia_a Id_a Io_a I7_a C_a C_b I7_b Io_b Id_b Ia_b D_b; default 4 threads; cooling
≤ 35.1 °C and ≥ 10 min before every arm) **except the prompts:** ST-1's 12 prompts as saved token ids (`reports/data/nd_stress_ids.json (sha256 a3fc2c5309dcc5a5cf07a72b243f16b9720fe85db7cb6bbbeb7ae9be718016a5`),
1,400 and 2,500 tokens; the date is fixed by construction) × 5 per arm, back to back (`bench.nd_stress run`), first 2 calls aside.
- **Readings as M9-S137** (`bench.nd_s137`) with the D validity scaled to 12 prompts: **D must vary on ≥ 6 of 12 in each pass**; fix rules
  unchanged (≤ 1 prompt varying in both passes; share < 0.95 in both = "does not fix it"). Secondary: clean share against C per arm.
- **Expected (a guess):** the same pattern as M9-S137 (whatever it reads); longer prompts may make single stages fix it less often.
- **Limits:** one model; the TEP source texts only. Driver `results/nd/run_m9_s143.sh`, after M9-S135 / S137 / S139 (~03:15).

## Amendments M9-S144 to M9-S151 (energy and weakness fixes 11.23, 11.25, 11.31, 11.35, 11.36) (fixed 2026-11-22 20:37 laptop clock, BEFORE any call; S, Shubham: "queue them wisely by importance and take energy readings also")
**Energy method (all eight):** `reports/nd/energy_fuelgauge_prereg.md` unchanged, through `results/nd/run_energy2_sm8650.sh` /
`run_energy2_sm8750.sh` (M9-34 / M9-36's drivers; new optional settings `ENERGY_REQ`, `ENERGY_REPS`, `ENERGY_CLIENT`, `WAIT_FOR`, unset =
unchanged): 2 warm-up calls, 30 s idle, the calls, 30 s idle, the board logger `fg_log.sh` as root, clock sync at both ends;
`analysis.py --arms` gives gross J per call. **Every energy figure is labelled "fuel-gauge reading (failed validity probe)" and used as
read** (human decision 14–15 Nov). Llama 3.2 3B; date pinned (`ND_DATE_STRING="26 Jul 2024"`) or saved token ids; cooling ≤ 35.1 °C
(SM8650) / 36.0 °C (SM8750) and ≥ 10 min before every arm. Packages checked by sha256 on the board before each step.
- **M9-S144 (SM8650) / M9-S145 (SM8750): E1, the paper's fix.** `pin-hmxsel`; arms D_a C_a C_b D_b (D default threads, C `ND_HMX_NHVX=1`);
  20 agent prompts × 3 = 60 calls per arm. **Reading:** C / D gross J per call (magnitudes) per pass; "the fix costs more energy per call"
  if > 1 in both passes, "less" if < 1 in both, else "no consistent difference"; reported with the median-call ratio. Secondary: clean
  share of D against C (`bench.nd_clean`).
- **M9-S146 (SM8650) / M9-S147 (SM8750): E2, under stress.** As M9-S144 / S145 with ST-1's 12 prompts as saved token ids (1,400 / 2,500
  tokens, `ENERGY_CLIENT=stress`) × 5 = 60 calls per arm. Reading as M9-S144.
- **M9-S148 (SM8650) / M9-S151 (SM8750): pairs of stages inline (11.23), with energy.** `pin-hmxinl`; arms D_a Pad_a Pdo_a Pao_a C_a C_b
  Pao_b Pdo_b Pad_b D_b (Pad `ND_HMX_INLINE=act+deq`, Pdo `deq+out`, Pao `act+out`); 20 agent prompts × 3 per arm. **Readings:**
  `bench.nd_s148` (M9-S137's rules: a pair "fixes it" if ≤ 1 prompt varies in both passes; "does not fix it" if share < 0.95 in both;
  validity: D ≥ 10 / 20 prompts varying in each pass, C fixes it, every lane log shows the pair's mask and the default threads).
  Secondary: gross J per call per arm.
- **M9-S149 (SM8750): energy and time per correct answer (11.25).** `pin-hmxsel`; GSM8K's 100 questions (`nd_gsm8k100_requests.json`,
  as M9-41) × 1 pass per arm, arms D_a F_a F_b D_b (F `ND_HMX_NHVX=1`). **Reading** (`bench.nd_energy_correct`): per side, accuracy and
  gross J (and seconds) per correct answer; "the default costs more energy per correct answer" if D / F > 1, else "the fix costs more".
- **M9-S150 (SM8650): a second randomised heat run (11.31).** M9-S130's driver copied with a new output folder (`run_m9_s150.sh`),
  design, block order and reading unchanged ("heat causes it" if H > C odd calls, one-sided Fisher p < 0.05); the fuel gauge logged over
  the whole session. Secondary: fuel-gauge J per call in H vs C blocks (block windows from `blocks.tsv`, board time from the two syncs).
- **Order (S, by importance):** SM8650 after M9-S143: S144 → S146 → S148 → S150 (`results/nd/chain_s_energy_sm8650.sh`). SM8750 (G's
  call): S145 → S149 → S147 → S151 (`results/nd/chain_g_energy_sm8750.sh`), proposed after M9-S138.
- **Expected (guesses):** the cap costs ~1.05–1.1× energy per call (as its time); per correct GSM8K answer the default costs more on
  v79 (garbage runs); pairs: dequantization + output copy fixes it.
- **Limits:** fuel-gauge readings as read; one model; 60 calls per energy arm.

**M9-S123 note 3 (same time, BEFORE any counted phone call):** on the 30 Nov phones the battery's `current_now` / `voltage_now` are logged
every ~100 ms during each tier **if readable without root** (a real battery; reported as fuel-gauge readings, used as read, secondary);
if not readable, the run proceeds without them and says so.

**M9 energy note 1 (S, 2026-11-22 20:40 laptop clock; Shubham: "measure energy on each task"). Continuous fuel-gauge logging, secondary data only.**
On the SM8650 a background board logger (`results/nd/fg_log_1s.sh`: `fg_log.sh` with one sample per ~1 s instead of ~100 ms; the gauge
itself updates about every 2 s) runs **from the end of M9-S137 until the end of M9-S143** (`results/nd/fg_continuous.sh`), with a clock
sync every 10 min, and stops before any registered energy step (M9-S144 onward, which use their own logger as registered). It starts
only after M9-S137 so that no run has some arms with the logger and some without. **Measure (secondary, reported, not part of any
reading):** per arm of M9-S135, M9-S139 and M9-S143, gross fuel-gauge J per call over the arm's call window (start / end from the
driver's log, board time from the nearest syncs). Labelled "fuel-gauge reading (failed validity probe)", used as read. The logger reads
two sysfs files once a second as root; no change to any design, prompt, setting or reading. G may run the same script on the SM8750.

## Amendments M9-S152 and M9-S153 (task 11.41, run now: is the race a work-queue worker re-running a task?) (fixed 2026-11-23 01:17 laptop clock, BEFORE any call; S, Shubham: "yes" to running 11.41 without waiting for M9-S148)
**Why.** 11.41 was registered in outline as a consumer-side barrier build, conditional on M9-S148. Shubham asked for it now. Reading
the pinned thread pool (`htp/work-queue.c`, 99b95488c, unchanged on master ccd360f06 of 11 Nov apart from a refactor) while writing it
gave a sharper candidate, which this amendment tests alongside the barrier:
- A worker reads `q->seqn`, then `q->idx_read` / `q->idx_write`. If the task published with that seqn finishes **without** this worker
  (the worker is not one of its n threads) and the main thread pushes the next task before the worker reads the indices, the worker
  runs the next task, returns with a stale `prev_seqn`, re-reads `idx_read` (not advanced yet: main still waits on the barrier) and
  **runs the same task again**, decrementing its barrier twice. Main can then continue while another thread is still inside the task;
  if main never sees the barrier at 0, it waits forever.
- In an HMX matmul, main's next steps overwrite exactly what the workers read: the DMA refills the raw weight buffer right after
  dequantization, and HMX writes the output buffer right after the output copy (`matmul-ops.c` pipelined loop). A re-run there reads
  overwritten data. Activation conversion re-fetches its own input, so a re-run there is harmless, matching M9-S137's pattern.
- **Laptop simulation (post hoc, before this registration; `paper_nd/patches/s152_wqonce/sim/`, `tests/test_wqsim.py`):** the pinned
  `work-queue.c` compiled unchanged with stub OS calls, 4 or 6 threads, tasks alternating 2 threads / all threads, **no injected delay**:
  in 10 runs of 200,000 tasks every finished run showed tasks run twice (2–19) and main continuing early, and **6 of 10 runs hung**; with
  every task on all threads: 0 in 2,000,000 tasks; with the once-only change: 0 repeats, 0 early, 0 hangs in 10 runs.
- **Not explained yet:** the host-side solver gives every 3B matmul all 4 activation threads, and the dequantization and output-copy
  tasks use all threads at these shapes, so the partial-thread tasks the mechanism needs must come from other ops; why the ffn matmuls
  carry it (M9-S135) and attention does not is open. The counter below says whether repeats happen on the NPU at all.

**Build `pin-wqonce`:** `pin-hmxinl`'s patches (s83, s135, s137) plus `paper_nd/patches/s152_wqonce/` (commit 55dba780e on 99b95488c,
branch `nd-wqonce`; tree efae0ed9ab52 = the chain applied to 99b95488c, checked). Unset env = `pin-hmxinl`'s behaviour plus a counter:
- each task carries the seqn it was published with; a worker remembers the last one it visited;
- `ND_WQ_ONCE=1` (bit 8 of the HMX matmul kernel field already used by S137): a worker skips a task it has already visited;
- `ND_WQ_CBAR=1` (bit 16): `syncht` at the start of every worker's share of weight dequantization and of the output copy (the 11.41
  consumer-side barrier as first outlined);
- cumulative counters (re-runs as one of the task's threads; any repeated visit) return in the batch response field used only by
  tracing (off in our lanes); the host prints `nd wqdup: run N any M` when they change, and `nd wq: ... bits=B` once per server.
Built by G (Docker rule) with `bench/nd_build_m3.sh`; build record `results/nd/m9_s152_build.txt` (first line: commit), package and
`MANIFEST.sha256` in `~/nd-m3-build/pin-wqonce/` on S's laptop; the package must print that commit.

**M9-S152 (SM8650, S).** Llama 3.2 3B Q4_0 (pure, emb Q8), the 20 agent prompts of `reports/data/nd_m9_first20.json` × 5, first 2
calls of a session set aside, all arms on `pin-wqonce` at the default 4 HVX threads, one server per arm, cooling to ≤ 35.1 °C and
≥ 10 min between arms, date pinned, no arm starts 20:20–21:00. Palindromic arms: **D_a** (nothing set), **W_a** (`ND_WQ_ONCE=1`),
**B_a** (`ND_WQ_CBAR=1`), **C_a** (`ND_HMX_NHVX=1`), **C_b**, **B_b**, **W_b**, **D_b**.
- **Measures (as M9-S135):** varying prompts (of 20) per arm, bit-identical share, reply-text varying prompts, median call; the last
  `nd wqdup` line per arm (cumulative over the server's life).
- **Validity:** (i) D varies (≥ 10 / 20 in each D arm); (ii) C fixes it (≤ 1 in each C arm); (iii) every lane log shows
  "hwinfo: threads 4"; (iv) every arm's `nd wq:` line shows its bits (D, C 0; W 8; B 16). (i)–(iii), or (iv) failing in a D or C arm
  → **no reading**; (iv) failing in a W or B arm → that class is void.
- **Readings.** Per class X ∈ {W, B}: "fixes it" if ≤ 1 prompt varies in both passes; "does not fix it" if share < 0.95 in both
  passes; else "partly". Counter: R = the D arms' final `run` counts summed; **R > 0** "workers re-run tasks at the default", **R = 0**
  "no re-run counted". Combined (W):
  - W fixes it and R > 0 → "**the race is a work-queue worker re-running a finished task (work-queue.c): line-level cause**";
  - W fixes it and R = 0 → "W removes it but no re-run was counted: a timing effect; the cause is not shown";
  - W does not fix it and R > 0 → "re-runs happen but are not the cause (or not the only one)";
  - W does not fix it and R = 0 → "the work-queue re-run hypothesis is refuted";
  - otherwise "partly".
  B: "a consumer-side barrier removes it / does not / partly".
- **Secondary (reported):** calls equal to C's answer per arm (`bench.nd_clean`); W and B median call vs D (cost; a fix at about 1.0×
  would be an upstream-ready fix); W's `any` counter (skips taken).
- **Expected (a guess, not a test):** W fixes it with R > 0; B does not fix it (as M9-16's producer-side barriers did not).
- **Limits:** one model, short prompts, one chip per run; the counter counts repeated visits, not which op they hit; a re-run can only
  be counted, not shown to corrupt a given call.
- Scorer `bench.nd_s152` (tests + mutations caught, 23 Nov). Driver `results/nd/run_m9_s152.sh sm8650`, called by
  `results/nd/chain_s_sm8650_v2.sh` at the first step boundary after the package arrives (the chain then continues M9-S144 → S146 →
  S148 → S150 as before).
**M9-S153 = M9-S152 on the SM8750 (G runs).** Unchanged except: serial 1d9c8f40, cool start ≤ 36.0 °C, default **6** HVX threads (lane
check expects 6), `libggml-htp-v79.so`, output `results/nd/m9_s153_sm8750/`; validity (ii) uses M9-S90's v79 cap result as reference.
Driver `results/nd/run_m9_s152.sh sm8750`, placed by G in his queue as soon as the build exists (before his energy chain). Not S's run.

**M9-S152 note 1 (S, 2026-11-23 01:47 laptop clock, BEFORE any M9-S152 / S153 call; no build exists yet). Prior art, found in the 11.40
related-work pass:** llama.cpp **PR #29606** (flyingdoog, opened 28 Sep 2026, closed unmerged 1 Oct) describes the same mechanism this
amendment tests: a worker reads seqn before a task is published, sees the task through the indices, and runs it again on its next
pass; the extra barrier decrement lets the producer return early or miss zero and wait forever; on a OnePlus 13T (v79) with a
wakeup-delay hook the host aborted with `dspqueue_read` 0x2e (the error of G's M9-S141 D_b abort). Its fix tracks a publication
counter per worker (our `ND_WQ_ONCE` is the same idea). **PR #29785** (Qualcomm, merged 1 Oct 2026, commit 3aa0ce9bc, an ancestor of our
pin 99b95488c) superseded it as "a better fix": seqn no longer doubles as the futex word (wake-ups no longer increment it); the
publish-time path and the barrier code are unchanged. Our laptop simulation runs the post-#29785 pinned file unchanged and still
shows double runs, early returns and hangs, so the merged fix does not close the path #29606 described (master ccd360f06 has the
same logic). Neither PR mentions changed outputs or logits. **Nothing registered changes** (design, readings, driver); the paper
credits #29606 for the mechanism; what M9-S152 can add is (a) that it persists after #29785 on the device and (b) whether it is
what changes answers.

## Amendments M9-S154 and M9-S155 (why are agent prompts more exposed? content vs micro-batch) (written 2026-11-23 03:01, committed 10:54 laptop clock, BEFORE any call; S, Shubham: "do it and yes", including the -ub 1024 exception for this run)
**Why.** M9-S139: TEP prompts started cool are clean 98–100 % at 250–2,000 tokens while the 630–815-token agent prompts are clean
~20 % (v75). Laptop analyses (`reports/nd/agent_vulnerability_2026-11-23.md`): reply length rejected (L3); a small final micro-batch
not supported within agent prompts (L1, L2); HMX flash-attention softmax issues partial-thread tasks for agent lengths and not for
the TEP lengths at the default threads (L4, code-based). Left open: content, pacing / heat, micro-batch shape. This run holds length,
pacing, client and session fixed and changes only (R1) the prompt content and (R2) the micro-batch size.
**Prompts** `reports/data/nd_s154_prompts.json` (sha256 f47394370e61f3c178ffa7df424cb2bc7b1ec1a36133180bbc04c9176c729408): the 20 agent prompts of `nd_m9_first20.json` as token ids (chat
template, date 26 Jul 2024; rendered and tokenized by llama-server 99b95488c on the laptop with Llama-3.2-1B-Instruct, the same
tokenizer and template as the 3B; all 20 lengths equal the board's logged task.n_tokens), each paired with an M9-S38 TEP source
(pair index mod 6, also chat-templated) cut to the same length; 40 prompts alternating agent / TEP.
**M9-S154 (SM8650, S).** `pin-hmxsel`, Llama 3.2 3B Q4_0, default 4 threads, raw client `bench.nd_s139 run` (16-token replies), back
to back, rep-major; one server per arm, cooling to ≤ 35.1 °C and ≥ 10 min between arms; no arm starts 20:20–21:00. Arms, palindromic:
**D512_a** (default), **D1024_a** (`-ub 1024`), **C512_a** (`ND_HMX_NHVX=1`), **C1024_a** (cap and `-ub 1024`), **C1024_b**, **C512_b**,
**D1024_b**, **D512_b**. D arms 5 reps (200 calls), C arms 2 reps (80). First 2 calls of a session set aside.
- **Clean:** the call's full record equals its reference arm's record (C512 for D512, C1024 for D1024) for that prompt.
- **Validity:** each C arm ≤ 1 of 40 prompts varying; each D512 pass ≥ 10 of 20 agent prompts varying; "hwinfo: threads 4" in every
  lane log; every 512 arm's lane log shows n_ubatch = 512 and every 1024 arm's 1024 (a C or D512 arm failing this → no reading; a
  D1024 arm failing it → R2 void).
- **R1 (content):** pooled D512, agent clean < TEP clean by one-sided Fisher p < 0.01 → "**agent content is more exposed at equal
  length and pacing**"; else "**no content effect at equal length and pacing**" (then the M9-S139 gap came from length, pacing or heat).
- **R2 (micro-batch):** agent prompts, pooled D1024 vs D512 clean, two-sided Fisher p < 0.01 → "the micro-batch size changes the
  exposure" (direction reported); else "no micro-batch effect".
- **Secondary (reported, not part of a reading):** the L4 prediction — at 512 the agent lengths 630 and 706–726 issue partial
  softmax tasks, at 1024 none do — compared with per-length clean shares; TEP clean per pair; temperatures.
- **Expected (a guess):** R1 "agent content is more exposed"; R2 "no micro-batch effect".
- **Limits:** one model, one chip per run, 20 lengths in 630–815; TEP sources reused across pairs (6 sources); the 1-B-rendered token
  ids are taken as the 3B's (equal lengths checked, token identity not).
- Scorer `bench.nd_s154` (4 tests; mutations of ALPHA (both directions), the test side and the C rule caught; one ALPHA mutation first
  missed, boundary test added). Driver `results/nd/run_m9_s154.sh sm8650`, started on its own after the current SM8650 chain (chain v2: M9-S148, then M9-S150)
  finishes; chain v3 was never started.
**M9-S155 = M9-S154 on the SM8750 (G runs).** Unchanged except serial 1d9c8f40, cool start ≤ 36.0 °C, default **6** threads (lane check
6). Driver `results/nd/run_m9_s154.sh sm8750`; placed by G after M9-S153. Not S's run.

## Amendment M9-S156 (11.17, SM8650, S): two slots in one server with the paper's fix (fixed 2026-11-23 11:08 laptop clock, BEFORE any call; Shubham: "queue everything")
**Why.** M9-S106 (two slots on v75) was void: with the fewest-threads fix (1 thread for every op) every two-slot call exceeded the client's
120 s timeout. The paper's fix is now the HMX-only cap (about 1.06× time), so this retries the question with it. **Design exactly
M9-S106** (= G's M9-S101g: Llama 3.2 3B, 20 agent prompts × 5 per client, date pinned; arms S1_a S2_a S2_b S1_b; S2 = `-np 2` with two
clients at once, client B's list rotated by 10; the 7.3 exception for `-np 2`), **except:** package `pin-hmxsel` with
`ND_HMX_NHVX=1` in every arm (in place of `GGML_HEXAGON_NHVX=1`), no deadline, output `results/nd/m9_s156_sm8650/`, after M9-S154.
- **Reading:** valid if both S1 arms have ≤ 1 of 20 prompts varying and every S2 client returned at least 90 % of its calls; then
  "**the fix holds with two slots**" if every S2 client in both passes has ≤ 1 prompt varying, else "**two slots break the fix**".
- **Expected (a guess):** "two slots break the fix" (as v79's three-thread fix with two slots, M9-S101g). Driver `results/nd/run_m9_s156.sh`.

## Amendments M9-S157 and M9-S158 (fixed 2026-11-23 11:08 laptop clock, BEFORE any call; Shubham: "queue everything")
**Build `pin-wqsel2`:** `pin-wqonce` + `paper_nd/patches/s157_wqsel2/` (commit 2080f56cc; the chain s83 + s135 + s137 + s152 + s157 on
99b95488c gives tree c1ef951b3a71, checked). Two host-side switches, unset = `pin-wqonce`: `ND_HMX_MATCH` accepts name parts joined by
'+' (a weight is capped if its name contains any part); `ND_WQ_SELFTEST=1` (bit 32) adds 1 to each repeat counter once per DSP
session. Built by G; record `results/nd/m9_s157_build.txt`; package in `~/nd-m3-build/pin-wqsel2/` on S's laptop for M9-S158 (SM8650).
**M9-S157 (SM8750, G): is M9-S136's remainder the output head?** M9-S136: ffn-only cap left 4 / 2 prompts varying (clean 94–96 / 98),
and `token_embd.weight` (tied output head) was in neither class. Llama 3.2 3B, 20 agent prompts × 5, default 6 threads, date pinned,
one server per arm, cooling ≤ 36.0 °C. Arms, palindromic: **D_a** (nothing), **O_a** (`ND_HMX_NHVX=1 ND_HMX_MATCH=token_embd`), **FO_a**
(`ND_HMX_NHVX=1 ND_HMX_MATCH=ffn+token_embd`), **C_a** (`ND_HMX_NHVX=1`), C_b, FO_b, O_b, D_b; then arm T (M9-S158).
- **Validity:** D ≥ 10 / 20 varying in each pass; C ≤ 1; threads 6; in O / FO arms the "nd hmxsel" lines show capped and uncapped
  weights, every capped name contains a part, no uncapped one does (else that class is void).
- **Readings** (per class: ≤ 1 varying both passes "fixes it", share < 0.95 both "does not fix it", else "partly"): O fixes it →
  "the output head alone carries it"; else FO fixes it → "the remainder is the output head, together with the ffn matmuls"; FO does
  not fix it → "the remainder lies outside the ffn and output-head matmuls"; otherwise "partly".
- **Expected (a guess):** "the remainder is the output head, together with the ffn matmuls".
**M9-S158 (both chips): does the counter path work on the device?** One arm T (`ND_WQ_SELFTEST=1`, default threads, 20 agent calls):
"**the counter path works**" if its lane log has an `nd wqdup` line with run ≥ 1, else "**the counter path does not report**". If it
does not report, M9-S152 / S153's "R = 0" says nothing; their W readings stand either way. SM8650 part after M9-S156 (runs only if
the package is on the laptop). Scorer `bench.nd_s157` (3 tests; 3 mutations caught). Driver `results/nd/run_m9_s157.sh sm8750 | sm8650`.

## Amendment M9-S159 (SM8650, S): does the chat template carry the agent prompts' exposure? (fixed 2026-11-23 11:08 laptop clock, BEFORE any call; Shubham: "queue everything")
**Runs only if M9-S154 reads "agent content is more exposed at equal length and pacing"**; otherwise the driver logs "not run" and
nothing is counted. Prompts `reports/data/nd_s159_prompts.json` (sha256 f6786af7f740e2bc128e4963f154e404cd9932bb53f8e05ace6dc715dbbad02c): the 20 agent prompts with the chat template (the token
ids of `nd_s154_prompts.json`) and as plain text (BOS + the prompt text; 597–782 tokens, 33 shorter each), alternating. `pin-hmxsel`,
default 4 threads, raw client, back to back; arms D_a (5 reps), C_a, C_b (`ND_HMX_NHVX=1`, 2 reps), D_b; first 2 calls aside.
- **Validity:** each C arm ≤ 1 of 40 prompts varying; each D pass ≥ 10 of 20 templated prompts varying.
- **Reading:** pooled D, templated vs plain clean, two-sided Fisher p < 0.01 → "**the chat template changes the exposure**" (direction
  reported); else "**no template effect: the agent text itself carries it**".
- **Expected (a guess):** "no template effect". **Limit:** plain prompts are 33 tokens shorter. Scorer `bench.nd_s159` (2 tests; 2 mutations
  caught). Driver `results/nd/run_m9_s159.sh`, after M9-S156.

## Amendments M9-S160 to M9-S163 (items 1.4 redo, 2.7 redo, 1.5, 1.6) (fixed 2026-11-23 11:31 laptop clock, BEFORE any call; S, Shubham: "yes and build all queue all 3 na chase missing results")
**Why the redo.** M9-S105 (1.4) and M9-S111 (2.7) both read **no reading (validity)** because their garbage measure was "a null log-prob",
and with the grammar on the "@" garbage is a rejected piece, an **HTTP 500** ("Unexpected empty grammar stack after accepting piece: @",
the lane log; S111's report). M9-S105: 0 null-log-prob garbage in 400 first tries, but **10 failed calls (G_a 9, G_b 1), all HTTP 500**, so its
restart guard never fired. M9-S111: 0 null-log-prob garbage, post hoc failed calls N 7 vs E 67 (`reports/nd/m9_erase_sm8750.md`). M9-S131
(SM8650, CPU load at the default): read **"no load effect"** (text odd L 103 / 596, Q 99 / 596, one-sided Fisher p 0.408; `results/nd/m9_s131_sm8650/reading.json`).
**Garbage, from here on (S160, S161):** a call is garbage if any token has a null log-prob **or** its status is not "ok". Both rules are
read from the rows (`status`, `tokens[].logprob`); nothing else changes.
**M9-S160 (1.4 redo, SM8750, G runs): does a restart clear the "@" garbage?** M9-S105's design unchanged except (a) the garbage rule above
(a failed call is retried once after a server stop + start, like a null-log-prob call) and (b) **four arms G_a G_b G_c G_d** (S105 pooled
10 garbage in 2 arms, exactly the validity floor; 4 arms is a guess at what clears it). Measures, validity and reading as M9-S105
(g1 first tries, g2 retries; "a restart clears it" g2 <= g1/4; "does not help" g2 >= g1/2; else "partial"; validity >= 10 garbage first tries pooled).
Expected (a guess): partial. Limit: restarts cool the chip a little (M9-S86 R). Driver `results/nd/run_m9_s160.sh`, after M9-S155.
**M9-S161 (2.7 redo, SM8750, G runs): is the garbage carried in the slot's KV?** M9-S111's design unchanged except the garbage rule above,
**30 reps (600 calls) per arm** (a choice, not derived: sized so the validity floor of 10 is likely met) instead of 15 (post hoc n was 7 over two N arms of 300; the validity floor is 10) and per-arm counts reported
(S111's E_b alone had 62: sessions differ a lot, so a pooled ratio can hide it). Arms N_a E_a E_b N_b; reading as M9-S111 on pooled
garbage calls n (N) and e (E): "the KV carries it" e <= n/4; "not the KV" e >= n/2; else partial. Expected: "not the KV" (S111 post hoc).
Driver `results/nd/run_m9_s161.sh`, after M9-S160.
**M9-S162 (1.5, SM8650, S): adaptive determinism.** Question: can a runtime check find the race and switch the fix on by itself? No build:
`pin-hmxsel` is on the board (M9-S154); the switch is a server restart with `ND_HMX_NHVX=1` (the paper's fix). Policy: before every block of
20 calls (one pass of `nd_m9_first20.json`) send a canary, the first prompt of that file, **twice**; if the two token records differ, restart the
server with `ND_HMX_NHVX=1` and re-run the canary pair there (a pair that differs there too is logged, no further action); else go on.
Llama 3.2 3B Q4_0 (pure, emb Q8), default 4 threads, 5 blocks (100 calls + 10 canary calls) per arm, **2 warm-up calls of the canary prompt after every server start, sent and not used** (so no canary is a server's first call; added before any call), date
pinned, cooling to <= 35.1 C and >= 10 min between arms. Arms (palindromic): **AD_a** (starts at the default), **AC_a** (starts already capped),
**AC_b**, **AD_b**. **Measures:** switches per arm; calls until the first switch; prompts varying (of 20) in the blocks after a switch vs AC;
median call time per arm. **Validity:** every lane log shows threads 4; AC arms' lane logs show the cap line. **Reading:** "**adaptive works**" if
in both AD arms the switch happens at the first or second canary pair and, after it, <= 1 prompt varies; "**adaptive does not work**" if an AD
arm never switches or >= 3 prompts still vary after it; else "**partial**". **False alarms:** AC arms switch 0 times (any switch is reported).
Expected (a guess): works (the default varies on 20 / 20 prompts, M9-S135 D arms). Limits: one canary prompt (a choice, not derived), one model, one chip, 4 blocks
after the first; the check costs 2 calls per block. Driver `results/nd/run_m9_s162.sh`, after M9-S158 (which runs inside `run_m9_s157.sh`).
**M9-S163 (1.6, SM8650, S): server pinned to fixed cores.** (The two masks are the board's two lowest core classes by cpuinfo_max_freq, measured; testing only these two, not cpu5-7, is a choice.) The cores' max frequencies (read from the board 23 Nov): cpu0-1 2.27 GHz, cpu2-4
3.15 GHz, cpu5-6 2.96 GHz, cpu7 3.30 GHz. Question: does fixing where the server's host threads run remove or change the variation?
`pin-hmxsel`, default 4 threads, 20 agent prompts x 5, first 2 calls set aside, date pinned, one server per arm, cooling as M9-S162. Arms
(palindromic): **D_a** (nothing), **P2_a** (`ND_TASKSET=1c`: the whole server process under `taskset 1c`, cores 2-4), **P1_a** (`ND_TASKSET=03`, cores 0-1), **C_a** (`ND_HMX_NHVX=1`),
**C_b**, **P1_b**, **P2_b**, **D_b** (`ND_TASKSET` whitelisted for these two masks only; test + mutation; changed before any call from llama-server's `-C`, which pins only its compute threadpool, to `taskset`, which pins every thread). **Validity:** D >= 10 / 20 prompts
varying in each pass; C <= 1; threads 4; in P arms every server thread's `Cpus_allowed_list` (read from /proc on the board while the arm runs)
lies inside the mask. **Reading, per mask:** "**pinning fixes it**" <= 1 prompt varying in both passes; "**does not fix it**" share < 0.95 in both;
else "**partly**"; the masks differing from each other (one fixes, one not) is reported as "**the core class matters**". Expected (a guess): does
not fix it (the race is on the DSP side). Limit: only two masks; the prime core 7 is not tested. Driver `results/nd/run_m9_s163.sh`, after M9-S162.
**1.6 second half (delays set in time, not work): not queued.** It needs a llama.cpp change (a time-based wait in the HMX / work-queue path)
that does not exist yet; a build request goes to G (TASKS log). It is registered as a run only when its patch and package exist.

## Amendment M9-S164 (11.18 redo, SM8650, S): does perplexity move when the chip is really hot? (fixed 2026-11-23 12:34 laptop clock, BEFORE any call; Shubham: "yes")
**Why.** M9-S112 (21 Nov) never got hot: its default runs peaked at 51.9 °C, because NPU-only perplexity heats less than generation, so
limitation 5 still says perplexity was never measured hot. **Design:** M9-S112's tool, text (sha 173c87a5…), flags (`-c 512 --chunks 100
-fit off -lv 4`), stock package 99b95488c and Llama 3.2 3B (5aa3ece5…) on the SM8650. Runs, in order: **C_a** (cooled to <= 35.1 °C and
>= 10 min), **H_a**, **HF_a** (`GGML_HEXAGON_NHVX=1`), **H_b**, **C_b** (cooled again). **Heat phase before every H / HF run:** the NPU lane
(`bench.board start npu`, stock package) serves ST-1's 12 prompts (`reports/data/nd_stress_ids.json`, `bench.nd_stress run`, one rep at a
time) back to back until cpu_max_c >= 65.5 °C or 15 min have passed; the server is stopped and the perplexity run starts at once.
**65.5 °C** is the lower of the median H-block start temperatures of this chip's two randomised heat runs (M9-S130 65.5, M9-S150 66.3,
from their `blocks.tsv`), so "hot" means as hot as the hot blocks that test heat. Safety: no run or heat step starts at cpu >= 95 °C.
- **Measure:** final PPL, the 100 chunk values, non-finite chunks, cpu / npu °C at the start of each run and after it.
- **Validity:** an H / HF run counts only if it started at cpu_max_c >= 65.5 °C and its log shows its thread count (H 4, HF 1); C runs show 4.
  No reading if no H run is valid or a C run is missing.
- **Reading:** "**heat moves perplexity**" if a valid H run's PPL differs from the mean of C_a and C_b by >= 1 % (ASSUMED edge, range
  0.5–2 %, as M9-S108) or has a non-finite chunk; else "**no perplexity change when hot**". Reported, not part of the reading: chunks that
  differ from C_a's per run, and HF against C.
- **Expected (a guess):** no perplexity change when hot (M9-S108 / S112 agree within 0.01 %). **Limits:** the chip cools during the ~3.3 min
  run (start temperature only is controlled); one model, one text; the heat phase heats with generation, not perplexity.
- Scorer `bench.nd_s164` (8 tests; 4 mutations caught). Driver `results/nd/run_m9_s164.sh`, after M9-S156 (last in the SM8650 queue).

**Energy note for the SM8650 queue M9-S154 to M9-S164 (S, 2026-11-23 12:45 laptop clock, logger started 12:44, before any arm of M9-S156 to M9-S164; M9-S154's first arm D512_a and the start of D1024_a were not covered; Shubham: "we are measuring energy for each run right, if not measure it").** One continuous fuel-gauge log over the whole queue (`results/nd/fg_session_sm8650.sh`: board logger every ~100 ms, laptop / board clock syncs every 15 min, csv pulled every 15 min; stops 10 min after the last queue driver ends), cut per arm afterwards with `bench.nd_energy_cut` from each driver's own log (windows: M9-S154 / S156 / S159 / S157-S158 "arm X start" to "X done:"; M9-S162 arm start to its block 4 line; M9-S163 nd_queue run / done; M9-S164 the perplexity run only, not its heat phase). **Secondary, reported, never part of a reading.** Every figure is a fuel-gauge reading used as read (`energy_fuelgauge_prereg.md` method, unchanged); gross J per call is not a per-call energy of the model alone (windows include each driver's overheads). The logger is a shell loop on the board's CPU; M9-S131 / S134 read no CPU-load effect on the race. Not logged: the SM8750 (G's board).

## Amendments M9-S165 and M9-S166 (task 11.46: at which hand-off of the HMX matmul is the race?) (fixed 2026-11-23 18:50 laptop clock, BEFORE any build or call; S, Shubham: "right now focus only on finding the cause line, queue those at the top")
**Why.** The pair dequantization + output copy run inline removes the variation on both chips (M9-S148 v75, M9-S151 v79). No single
stage inline does it (M9-S137). A consumer-side `syncht` did not help (M9-S152 / S153 B arms), and the work-queue re-run is refuted
(W arms). On v79 the remainder lies outside the ffn and head matmuls (M9-S157). The cause is localised to the HMX matmul's
hand-offs but not to a line. Reading the pipelined loop at the pin (`matmul-ops.c` ~2900–2960) shows no host-ordering hazard: every
buffer is reused only after a synchronous worker join or a FIFO `hmx_queue_pop`. What remains is a write that lands late at one of
the hand-offs between the DMA, the HVX workers and the HMX unit (spec `reports/nd/spec_11_46_2026-11-23.md`). The HMX programmer's
reference that would settle the `:after` store question is not available here (searched this laptop, 23 Nov), so this test uses
placement instead: one wait at one hand-off per arm.

**Build `pin-line`:** `pin-wqsel2`'s chain (99b95488c + s83, s135, s137, s152, s157; tree c1ef951b3a71) plus
`paper_nd/patches/s165_line/` (commit 8c6372eb8 on 2080f56cc, branch `nd-line`, tree 36bda1ba71d5). Unset env = `pin-wqsel2`.
`ND_LINE` (host, `+`-joined, whitelisted in `bench/board.py`, test) sets bits 64..2048 of the HMX-matmul kernel field already used by
S137 / S152, and the server prints `nd line: ND_LINE=… bits=N` once:
- `dma` (64): 100 µs busy-wait at the entry of `dequantize_tiled_weight_chunk_to_fp16_tiles` (weight DMA → HVX dequantization);
- `deq` (128): 100 µs at its end, after the workers joined (HVX weight stores → HMX weight loads, before `hmx_queue_push`);
- `out` (256): 100 µs at the entry of `transfer_output_chunk_threaded` (HMX output stores → HVX output copy; M9-21's W location);
- `act` (512): 100 µs at the end of `transfer_activation_chunk_threaded` (HVX activation stores → HMX activation loads);
- `unl` (1024): in `hmx_queue_process` (`hmx-queue.c`), after each job and before `done`: `hmx_unlock(q); hmx_lock(q);`
  (release and re-take the HMX resource; assumption, not verified in documentation: release waits for the unit to drain);
- `hmw` (2048): the same place, a 100 µs busy-wait on the HMX queue thread before `done`.
- **Why 100 µs (cited, not tuned):** M9-21's value (about 10⁵ cycles); the waits are placement probes, and their time cost is
  reported, not read as a fix's cost.
Built by G (Docker rule) with `bench/nd_build_m3.sh`; build record `results/nd/m9_s165_build.txt` (first line: commit), package and
`MANIFEST.sha256` in `~/nd-m3-build/pin-line/` on S's laptop; the package must print that commit. Not compiled before registration
(no Hexagon toolchain on S's laptop); a compile failure fixed only by a transcription correction is recorded and does not change the design.

**M9-S165 (SM8650, S).** Llama 3.2 3B Q4_0 (pure, emb Q8), the 20 agent prompts of `reports/data/nd_m9_first20.json` × 5, first 2
calls of a session set aside, all arms on `pin-line` at the default 4 HVX threads, one server per arm, cooling to ≤ 35.1 °C and
≥ 10 min between arms, date pinned. 18 palindromic arms: **D_a OUT_a DEQ_a DMA_a ACT_a HMW_a UNL_a DO_a C_a | C_b DO_b UNL_b
HMW_b ACT_b DMA_b DEQ_b OUT_b D_b**. D: nothing set; C: `ND_HMX_NHVX=1`; DO: `ND_LINE=deq+out`; the rest `ND_LINE=<name>`.
- **Measures (as M9-S152):** varying prompts (of 20) per arm, bit-identical share, reply-text varying prompts, median call.
- **Validity (as M9-S152):** (i) D varies (≥ 10 / 20 in each D arm); (ii) C fixes it (≤ 1 in each C arm); (iii) every lane log shows
  "hwinfo: threads 4"; (iv) every arm's `nd line:` shows its bits (D, C 0; OUT 256; DEQ 128; DMA 64; ACT 512; HMW 2048; UNL 1024; DO
  384). (i)–(iii), or (iv) failing in a D or C arm → **no reading**; (iv) failing in another arm → "void: <class>".
- **Per class** X: "fixes it" if ≤ 1 prompt varies in both passes; "does not fix it" if share < 0.95 in both; else "partly".
- **Hand-off groups:** output = {OUT, HMW}; weights = {DEQ}; dma = {DMA}; activation = {ACT}. **Readings, in this order:**
  1. UNL fixes it → "**releasing the HMX unit before `done` removes it: HMX work is still in flight when hmx-queue.c sets `done`
     (`atomic_fetch_add(&d->done, 1)` after `d->func`): line-level cause**";
  2. exactly one group fixes it → "**one hand-off: <group>**" (the hand-off and its lines named as above);
  3. more than one group → "a wait at several hand-offs removes it: a timing effect; the line is not shown";
  4. no group, DO fixes it → "only the weight and output hand-offs together (as the inline pair); no single line";
  5. every class "does not fix it" → "no wait at these hand-offs removes it: not a late-landing write at any of these lines";
  6. otherwise "partly: …".
- **Secondary (reported, not read):** median call per arm (cost of each wait); calls equal to C's answer per arm.
- **Expected (a guess, not a test):** OUT fixes it on v75 (M9-S55: 100 µs at this place, 0 / 596 odd), so the open questions are
  whether HMW and UNL (the producer side, before `done`) also do, and whether DEQ / DMA / ACT do. If OUT and HMW fix it and the
  rest do not, the reading is "one hand-off: output", which names the line pair `done` / output copy but is still a placement
  result: the fix at that line (an HMX completion wait) is a follow-up build.
- **Limits:** a wait shows where extra time removes the race, not which instruction is missing; one model, short prompts; 100 µs at
  one place also shifts the timing of everything after it, so reading 3 is a real possibility; UNL depends on an undocumented
  property of `HAP_compute_res_hmx_unlock`.
- Scorer `bench.nd_s165` (9 tests incl. the driver's arm order and env; 8 mutations caught, 23 Nov). Driver
  `results/nd/run_m9_s165.sh sm8650`, run by `results/nd/chain_s_sm8650_cause.sh` at the first arm-driver boundary after the
  package arrives (it jumps ahead of every other SM8650 item).
**M9-S166 = M9-S165 on the SM8750 (G runs).** Unchanged except: serial 1d9c8f40, cool start ≤ 36.0 °C, default **6** HVX threads (lane
check expects 6), `libggml-htp-v79.so`, output `results/nd/m9_s166_sm8750/`. Driver `results/nd/run_m9_s165.sh sm8750`; S asks G to
run it first after M9-S155, ahead of M9-S160 / S161. Not S's run.

## Amendment M9-S167 (weakness #6: a powered randomised heat run on the SM8650) (fixed 2026-11-23 19:57 laptop clock, BEFORE any call; S, Shubham: "queue the heat one")
**Why.** The two randomised heat runs on the 8 Gen 3 gave p = 0.042 (M9-S130) and p = 0.116 (M9-S150, registered reading "no heat
effect"). With 178 calls per condition at an ~85 % cool baseline, a run has about 0.44 power for the effect both runs point to, so
a miss is expected half the time. This run is sized to answer the question on its own.
- **Design:** M9-S150 unchanged (default 4 threads, Llama 3.2 3B, ST-1's 12 prompts, one server, blocks of 12 calls; C = wait until
  cpu_max_c ≤ 45 °C before the block, H = start at once; hang guard; watchdog 95 °C), except **80 blocks (40 C + 40 H)** in the order
  of `bench.nd_s167 plan` (seed 167; first 12: H C H H C C H H H C C H).
- **Why 80 (chosen before any call, by simulation, not tuned to an outcome):** effect assumed = the pooled M9-S130 + M9-S150 rates
  (C 0.854, H 0.910, OR 1.73); one-sided Fisher at 0.05, 2,000 draws: 30 blocks 0.44, 60 → 0.73, 70 → 0.78, **80 → 0.84**.
- **Primary (the only reading):** M9-S125's test on THIS run's rows alone (`bench.nd_s167 score` = `nd_s125_129.score125`): one-sided
  Fisher, H odd share > C odd share; p < 0.05 → "heat causes it", else "no heat effect". A run that stops early is scored on the
  blocks it ran and marked incomplete.
- **Secondary (reported, labelled post hoc):** the stratified pool of M9-S125, S130, S150 and S167.
- **Limits:** one chip, one model, short prompts; heat is set by blocks, not by a heater; the ceiling (~85–90 % odd) limits the size
  of any difference.
- Scorer `bench.nd_s167` (3 tests; 4 mutations, 3 caught at first, the seed mutation caught after pinning the registered order).
  Driver `results/nd/run_m9_s167.sh sm8650` (copy of run_m9_s150.sh), queued right after M9-S165 on the SM8650 (~2 h).

## Amendments M9-S168 and M9-S169 (prediction option 2, weakness #7: forward test of the size law on two new models) (fixed 2026-11-23 19:57 laptop clock, BEFORE any build was finished or any call; S, Shubham: "lets do both for prediction 1 and 2")
**Why.** The size law (11.29, `reports/nd/handoff_sizelaw_2026-11-23.md`) was fitted post hoc on 7 models per chip (Spearman 0.96 /
0.89). The per-token law failed both forward tests (M9-S139 / S140). A model-level prediction made before the run is the honest test.
- **Models (never run on either board; revision pinned):** `allenai/OLMo-2-0425-1B-Instruct` @ 48d788eca847 and
  `ibm-granite/granite-3.3-2b-instruct` @ 707f574c6205, built by `bench/build_s168_models.sh` (copy of the sweep script, Phase 0b
  recipe, host llama.cpp 99b95488c; record per model in `results/nd/m9_s168_models/`). Each name goes into `bench.board.CANDIDATES`
  with its build sha256 (mechanical). Granite's build needs ~13 GiB free on this laptop (10 GiB now): if it cannot be built, it is
  reported as not built and not replaced.
- **Prediction rule (`bench.nd_s168`, fixed now):** P = the GGUF's tensor-element count (as `nd_handoff.params`); the band is the
  interval between the clean shares of the two fitted models of that chip whose sizes bracket P, widened by **MARGIN 0.10** each
  side (a choice, not derived) and clipped to [0, 1]; outside the fitted range → not tested. Expected from the model cards (to be
  replaced by the GGUF count, mechanically): OLMo 1.48 B → 8 Gen 3 [0.90, 1.00], 8 Elite [0.754, 1.00]; Granite 2.53 B → 8 Gen 3
  [0.737, 1.00], 8 Elite [0.349, 0.733]. `predictions.json` (bands from the GGUF count) is **committed before any call**; the driver
  refuses to start otherwise.
- **Measure (M9-S46's):** one arm D per model and chip (default threads: 4 on the SM8650, 6 on the SM8750), pinned 99b95488c, NPU lane,
  `reports/data/nd_m9_first20.json` × 5, date pinned (the only difference from M9-S46, which ran before the date rule); clean share by
  `nd_clean.signature` with no reference (mode method, first 2 calls aside).
- **Readings:** per cell "holds" (inside the band) or "fails (above / below)"; per run "holds forward" (every tested cell holds), "fails
  forward" (at least half fail), else "mixed". **Validity:** lane log shows the default thread count and all layers offloaded; the board
  file's sha256 equals the build's.
- **Limits:** two models, one arm each; the mode method undercounts when clean calls are rare (report, reference check); the bands
  are wide where the fitted neighbours disagree (8 Elite, SmolLM2 vs gemma).
- Scorer `bench.nd_s168` (5 tests incl. the fitted points against the report table; 5 mutations caught). Driver
  `results/nd/run_m9_s168.sh sm8650|sm8750` (copy of run_m9_s46.sh, D arm only; deletes only the model file it pushed). M9-S168 on
  the SM8650 after M9-S167; **M9-S169 = the same on the SM8750, G runs**, after M9-S166.

## Amendment M9-S170 (prediction option 1: M9-S162's adaptive determinism on the SM8750) (fixed 2026-11-23 19:57 laptop clock, BEFORE any call; S)
M9-S162 unchanged except: serial 1d9c8f40, cool start ≤ 36.0 °C, default **6** HVX threads (scorer `bench.nd_s162 read <dir> 6`,
test added), `libggml-htp-v79.so`, output `results/nd/m9_s170_sm8750/`. Driver `results/nd/run_m9_s162.sh sm8750` (the no-argument
form is M9-S162 exactly as registered). Readings, validity and limits as M9-S162. G runs it, after M9-S166 and M9-S169.

**M9-S167 note 1 (secondary analysis added, 2026-11-23 22:03 laptop clock, BEFORE any call of M9-S167; S).** Post hoc on M9-S125, S130 and S150
(`reports/nd/rawdata_review_2026-11-23.md` §2): a C block is cool only for its first ~4 calls of ST-1's long prompts; after that the C and
H blocks no longer differ (calls 5–12: C 1.00 vs H 0.93 on v75, 0.84 vs 0.85 on v79), while the first 4 calls differ strongly in all three
runs (post hoc p 0.0001, 0.00006, 0.0007). **Added, as a pre-registered SECONDARY (reported, not the reading):** the same one-sided Fisher on
only the first 4 calls of each block (`bench.nd_s167 score_first`, k = 4, test added, mutation caught). **The primary test and reading are
unchanged** (the more conservative choice); the design (80 blocks of 12, C hold 45 °C) is unchanged.

## Amendment M9-S171 (cause: does the race need the pipelined HMX/HVX overlap, or the HMX thread's HVX release?) (fixed 2026-11-23 22:12 laptop clock, BEFORE any build or call; S, Shubham: "yes do it")
**Why.** Post hoc (`reports/nd/rawdata_review_2026-11-23.md` §3–4): in M9-S165's first pass every 100 µs wait inside the per-chunk loop
removed most of the variation (OUT 0, DMA 1, DEQ 3, HMW 4 of 20 prompts varying) while the one wait outside the loop (ACT, 20) and the HMX
release (UNL, 20) did nothing; the M9-S42 wait sweep shows shorter waits failing earlier as the chip warms. Together: a timing margin
inside the **pipelined** chunk loop, where HMX job C_i runs while the HVX workers dequantize A_{i+1} and copy out C_{i-1}. llama.cpp
already has a **synchronous** loop (used for small batches) with no such overlap. Separately, reading the HMX queue thread
(`hmx-queue.c`): it calls `qurt_hvx_unlock()` when idle and nothing in the backend locks HVX again, while `n_threads` is forced equal to
the number of HVX units (`main.c`). **Against that second idea (recorded before the run):** M9-S83 (v79 HMX cap 3 of 6) left contexts
free and still varied.
**Build `pin-nopipe`:** `pin-line`'s chain (tree 36bda1ba71d5, re-made on 99b95488c from the committed patches s83 … s165, tree checked
equal) plus `paper_nd/patches/s171_nopipe/` (commit 387bfd52b, tree f569e1d60e84). Unset env = `pin-line`. `ND_NOPIPE=1`: the host
solves and runs every HMX matmul with `pipeline = false` (the synchronous loop); `ND_HMX_KEEPHVX=1` (bit 4096): the HMX queue thread
skips its idle `qurt_hvx_unlock()`; `ND_LINE_US=1..255` (bits 16–23): length of the ND_LINE waits (unset = 100 µs; for M9-S172). Lines
`nd pipe: …` and `nd s171: …` printed once per server. Whitelisted (test, mutation caught). Built by G; record
`results/nd/m9_s171_build.txt` (first line the commit; `# Tarball` line then its sha256); tarball `pin-nopipe-<commit9>-pkg.tar.gz`
in S's Downloads. Not compiled before registration (no Hexagon toolchain here).
**Design (each chip; S the SM8650, G the SM8750):** Llama 3.2 3B Q4_0 (pure, emb Q8), the 20 agent prompts × 5, first 2 calls aside, all
arms on `pin-nopipe` at the default threads (4 / 6), one server per arm, cooling (≤ 35.1 / 36.0 °C, ≥ 10 min), date pinned. Arms
(palindromic): **D_a NP_a KH_a C_a | C_b KH_b NP_b D_b** (D nothing; NP `ND_NOPIPE=1`; KH `ND_HMX_KEEPHVX=1`; C `ND_HMX_NHVX=1`).
- **Validity (as M9-S152):** D ≥ 10 / 20 varying in each D pass; C ≤ 1 in each C pass; lane logs show the default threads; each arm's
  `nd pipe:` / `nd s171:` lines show its switches (D, C: as solved, bits 0; NP: forced off; KH: bits 4096). D or C failing → no reading;
  NP or KH flags failing → that class void.
- **Classes (M9-S152's rule).** **Readings, in order:** KH fixes it → "**the HVX release while idle (hmx-queue.c) is the line-level
  cause**" (+ "the synchronous loop also removes it" if NP also does); else NP fixes it → "**the race needs an HMX job overlapping
  multi-threaded HVX work on the neighbouring chunks (matmul-ops.c pipelined loop)**"; both "does not fix it" → "both hypotheses
  refuted"; else "partly".
- **Secondary (reported):** median call per arm (NP's and KH's cost vs D and vs C: a fix near D's speed would beat the thread cap).
- **Expected (a guess, not a test):** NP fixes it; KH does not.
- **Limits:** one model, short prompts; NP also changes the VTCM layout the solver picks; the KH arm assumes the idle release matters
  only through HVX availability.
- Scorer `bench.nd_s171` (4 tests incl. the driver's arms and env; 4 mutations caught). Driver `results/nd/run_m9_s171.sh sm8650|sm8750`.
  Queue: on each board **first after the running cause-line run** once the package is there.

## Amendment M9-S172 (prediction with a mechanism: does a wait buy a timing margin that heat erodes?) (fixed 2026-11-23 22:12 laptop clock, BEFORE any build or call; S)
**Why.** Post hoc (`rawdata_review_2026-11-23.md` §1–3): the race switches on as a session warms; shorter waits fail earlier; a model in
call count fails at 300 calls (M9-S55: 100 µs, 0 / 596), so temperature, which plateaus, is the candidate variable; per-call odds rise
~2–2.8× per 10 °C in M9-S125 / S130 / S150.
**Design (each chip; S the SM8650, G the SM8750):** `pin-nopipe`, default threads, Llama 3.2 3B, the 20 agent prompts, date pinned, one
server per arm from a cool start (≤ 35.1 / 36.0 °C, ≥ 10 min). Arms (palindromic): **C_a** (`ND_HMX_NHVX=1`, 5 reps = 100 calls), **W0_a
W30_a W60_a W100_a** (15 reps = 300 calls each; Wn = `ND_LINE=out ND_LINE_US=n`, W0 nothing set) | **W100_b W60_b W30_b W0_b**, **C_b**.
A background sampler logs CPU max temperature every 2 s (epoch seconds) to `temps.tsv`.
- **Changed** = a call's full token record differs from the fix's record for that prompt (C_a ∪ C_b; they must agree, else no reading).
  Each call's time = its arm's first-call time (the queue's `run` line) + the cumulative latencies; its temperature = the nearest sample
  within 10 s (else set aside).
- **Model (frozen now):** logit P(changed) = a + b·(T − 60)/10 − c·wait/100, fitted by maximum likelihood on the four **_a** W arms only.
- **Forward test:** predict each **_b** W arm's number of changed calls from its own calls' temperatures and wait; an arm is predicted if
  |observed − predicted| ≤ max(2·sd, **15 calls**) (15 = 5 % of an arm, a choice, not derived). **Reading:** "**the margin law holds
  forward**" if b > 0, c > 0 and ≥ 3 of 4 _b arms are predicted; "**fails forward**" if a sign is wrong or ≤ 1 arm is predicted; else
  "partly".
- **Validity:** C ≤ 1 prompt varying in each C arm and C_a = C_b per prompt; W0 ≥ 10 / 20 varying in each W0 arm; default threads; each
  arm's `nd line:` / `nd s171:` lines show its wait (W0 and C: bits 0; Wn: ND_LINE bits 256 and wait_us = n); ≥ 90 % of W calls with a
  temperature.
- **Secondary (reported):** changed share per arm.
- **Limits:** CPU-zone temperature at 2-s resolution, not the NPU's own; the wait sits at one hand-off (the output copy); one model.
- Scorer `bench.nd_s172` (8 tests on synthetic calls from a known law incl. the driver's arms; 5 mutations caught after one test was
  added). Driver `results/nd/run_m9_s172.sh sm8650|sm8750` (~4 h per chip), after M9-S168 on the SM8650; G after M9-S171 and M9-S169.

## Amendment M9-S173 (cause / fix: is the synchronous HMX loop, alone or with the output wait, race-free over 300 warm calls?) (fixed 2026-11-24 02:30 laptop clock, BEFORE any call of M9-S173; S, Shubham: "ok do it")
**Why (from the first pass of M9-S171, SM8650, read at 01:50 before this registration; pass b was not yet in):** with the pipeline off
(`ND_NOPIPE=1`) 2 of 20 prompts varied and 96 of 98 calls equalled the fix's answer; the 2 odd calls were call 75 and call 82, both late
(warm), none in the first 60 calls; median call 2.95 s vs 2.93 s for the default and about 3.08 s for the fix. The HVX-context arm
(`ND_HMX_KEEPHVX=1`) behaved like the default (20 / 20). So the residual may be heat-sensitive; 100-call arms barely reach the warm
plateau. This run tests that with 300-call arms, and with the output wait added (`ND_LINE=out`, which runs inside the synchronous loop too).
**Build:** `pin-nopipe` (G's d0449474e, sha256 5485c826…); nothing new to build. The two switches combine in `ND_LANE_ENV`.
**Design (each chip; S the SM8650, G the SM8750):** Llama 3.2 3B Q4_0 (pure, emb Q8), the 20 agent prompts, first 2 calls aside, default
threads (4 / 6), one server per arm, cooling (≤ 35.1 / 36.0 °C, ≥ 10 min), date pinned. Arms (palindromic): **D_a** (nothing, 5 reps = 100
calls) **NP_a** (`ND_NOPIPE=1`, 15 reps = 300) **NPO_a** (`ND_NOPIPE=1 ND_LINE=out`, 300) **C_a** (`ND_HMX_NHVX=1`, 100) | **C_b NPO_b NP_b D_b**.
- **Measure:** an **odd** call = its full token record differs from the fix's record for that prompt (C_a ∪ C_b must agree, else no reading).
  Per NP / NPO arm: **clean** if ≤ **2** odd calls of its 298 counted calls (a choice, not derived: 0.7 %; the fix had 0 / 596 in M9-S55
  under another design and the NP arm of M9-S171 had 2 in 98), else **leaks**; a class is clean / leaks if both passes are, else partly.
- **Readings:** NP clean → "**the synchronous loop alone is race-free over 300 warm calls**" (fix candidate; cost reported); else NPO clean →
  "**the synchronous loop plus the output wait removes the residual**"; NP and NPO both leaking → "**a residual remains with the overlap off and
  the wait on: not the overlap hand-off alone**"; else "partly" with both classes.
- **Validity:** D ≥ 10 / 20 varying in each D pass; C ≤ 1 in each C pass; lane logs show the default threads; each arm's `nd pipe:` /
  `nd line:` lines show its switches (D, C: as solved, bits 0; NP: forced off, bits 0; NPO: forced off, bits 256). D or C failing → no reading;
  NP or NPO flags failing → that class void.
- **Secondary (reported):** median call per arm (the cost of NP and NPO vs D and C); where in the arm the odd calls fall.
- **Expected (a guess, not a test):** NP leaks a few warm calls; NPO is clean.
- **Limits:** one model; short prompts; 300 calls reach the warm plateau only on the SM8650 (the SM8750 runs hotter); the clean threshold is a choice.
- Scorer `bench.nd_s173` (5 tests incl. the driver's arms; 6 mutations caught). Driver `results/nd/run_m9_s173.sh sm8650|sm8750` (~3 h per chip).
  Queue: right after M9-S171 on each board.

## Amendment M9-S174 (cause, line level: does the DMA completion barrier the backend never issues remove the race?) (fixed 2026-11-24 07:07 laptop clock, BEFORE any build or call; S, Shubham: "if we can do mechanism lets do it")
**Why.** G's 11.49 (`reports/nd/hexagon_ordering_notes_2026-11-24.md`, G's part, from the Hexagon SDK headers in the build image):
`qurt_user_dma.h` documents `dmsyncht` as the call that will "ensure all posted DMA memory operations are complete"; the backend's
`dma_ring_pop` (`dma-queue.h`) only polls `desc->done` (with `dmpoll` when it is not yet set; not at all when it already is), defines
`dmwait()` without calling it, and never issues `dmsyncht`. Qualcomm's public V79 HVX reference calls DMA "noncoherent with the coprocessor
threads" and requiring "explicit memory synchronizations". If `done` can be set while posted DMA writes are still landing, the HVX consumers
can read a weight / activation tile early; a wait anywhere in the chunk loop gives the writes time (M9-S165 / S166), the synchronous loop does
not (M9-S171, M9-S173 NP), and heat slows the DMA. **Against it (recorded before the run):** on v75 the wait right after the DMA pop left 1 / 3
prompts varying (M9-S165), while the wait before the output copy fixed it fully on both chips; HMX output stores are not DMA.
**Build `pin-dmsync`:** `pin-nopipe` (G's d0449474e, tree f569e1d6) + `paper_nd/patches/s174_dmsync/` (S's commit 41e048939, tree
c4ce95234fff). `ND_DMSYNC=1` (bit 8192) makes every DMA pop issue `dmsyncht` after its descriptor reports done; unset = `pin-nopipe`. The
server prints `nd dmsync: ND_DMSYNC=… bits=N`. Whitelisted (test, mutation caught). Built by G; record `results/nd/m9_s174_build.txt`; tarball
`pin-dmsync-<commit9>-pkg.tar.gz`. Not compiled before registration (no Hexagon toolchain here); a transcription fix is recorded, not a design change.
**Design (each chip; S the SM8650, G the SM8750):** Llama 3.2 3B Q4_0 (pure, emb Q8), the 20 agent prompts × 5, first 2 calls aside, default threads
(4 / 6), one server per arm, cooling (≤ 35.1 / 36.0 °C, ≥ 10 min), date pinned. Arms (palindromic): **D_a S_a C_a | C_b S_b D_b** (D nothing; S
`ND_DMSYNC=1`; C `ND_HMX_NHVX=1`).
- **Validity (as M9-S152):** D ≥ 10 / 20 varying in each D pass; C ≤ 1 in each C pass; default threads in every lane log; each arm's `nd dmsync:`
  line shows its bits (S 8192, D and C 0). D or C failing → no reading; S failing → void.
- **Class of S (M9-S152's rule)** → readings: "fixes it" → "**the DMA completion barrier the backend omits removes it: line-level cause
  (dma-queue.h dma_ring_pop polls desc->done with no dmsyncht)**"; "does not fix it" → "the missing DMA completion barrier is not the cause";
  "partly" → "the DMA completion barrier removes part of it".
- **Secondary (reported):** median call (S's cost vs D and C: a fix near D's speed would be an upstream-ready fix).
- **Expected (a guess, not a test):** fixes it on v79, partly on v75.
- **Limits:** one model, short prompts; `dmsyncht` waits for all posted DMA operations of the issuing thread, so it may add time and act as a
  wait; the semantics come from an SDK header comment.
- Scorer `bench.nd_s174` (5 tests incl. the driver's arms; 4 mutations caught after one test was added). Driver `results/nd/run_m9_s174.sh
  sm8650|sm8750` (~1.7 h per chip). Queue: first on each board once the package lands.

**M9-S174 note 1 (scorer gap found by a crashed arm, 2026-11-24 12:59 laptop clock, after S_a ran on the SM8650 and BEFORE any M9-S174 reading is produced; S).**
On the SM8650 the `dmsyncht` server (arm S_a) aborted on the first prompt (`ggml-hex: dspqueue_read failed: 0x0000002e`; all 100 calls failed,
0 answered). The registered scorer counted varying prompts only over answered calls, so a dead server read "0 varying" = "fixes it". **Added
(more conservative, nothing else changed):** an arm with fewer than 90 of its 98 counted calls answering is **void** (D or C void → no reading;
S void → "void: S"); test added, mutation caught (`bench.nd_s174`, 6 tests). Not changed: arms, switches, validity, readings. The same gap exists
in M9-S165, S171, S173's scorers (never triggered: every arm in those runs answered 98 / 98 or 298 / 298).

## Amendment M9-S175 / M9-S176 (prediction #7: does the margin law, frozen from M9-S172 pass a, predict calls it was not fitted on — a fresh session (S175) and the other chip (S176)?) (fixed 2026-11-24 15:32 laptop clock (commit e6f0197f; first written as 15:33, corrected from the commit time), BEFORE any call of M9-S175 and BEFORE any M9-S172 SM8750 row is on this laptop or origin; S, Shubham: "queue the new tasks on both boards according to importance")
**Why:** M9-S172's registered forward test fitted pass a and predicted pass b of the same session with a chosen count tolerance (15 calls). The
24 Nov post hoc review (`reports/nd/rawdata_review_2026-11-24.md`) scored it with Brier / AUC (law 0.918 vs wait-only 0.846) and found three
other patterns. This amendment turns those into registered tests on data not yet seen.
**Frozen parameters:** `reports/nd/m9_s175_frozen.json` (sha256 e1194e9f0062a267beb0117af5b22725e7f7c92110ff6060ae494c69848d5efe):
law_v75 a = 0.8004, b = 1.9973 per 10 °C, c = 5.9112 per 100 µs (M9-S172 SM8650 pass a fit = its reading.json); wait_only_v75 a = 3.1787,
c = 5.0990 per 100 µs (same calls); known_alternatives = token-id records of changed answers in 22 runs to date (73 records). Nothing is re-fitted.
**M9-S175 (SM8650, S):** `results/nd/run_m9_s175.sh sm8650` = the M9-S172 protocol unchanged (pin-nopipe d0449474e, default 4 threads, arms
C_a W0_a W30_a W60_a W100_a | W100_b W60_b W30_b W0_b C_b, 100 / 300 calls, 2-s CPU temperature log), new folder `results/nd/m9_s175_sm8650/`.
**G's twin (SM8750, optional, after his M9-S172):** same driver with `sm8750`; it starts only after law_v79 / wait_only_v79 (G's M9-S172 pass-a
fits, computed exactly as above) are added to the frozen file and committed; its S1 uses v79's known alternatives.
**M9-S176 (no board time):** `python -m bench.nd_s175 cross results/nd/m9_s172_sm8750 6` on G's M9-S172 rows once pushed: law_v75 and
wait_only_v75 applied unchanged to all 8 SM8750 W arms. G's own registered M9-S172 reading is unaffected.
**Primary (both):** over every usable W call (definitions, set-asides, temperature matching and validity exactly as `bench/nd_s172.py`):
"the margin law holds" if Brier_law < Brier_wait and AUC_law > AUC_wait and AUC_law ≥ 0.80; "fails" if Brier_law ≥ Brier_wait and
AUC_law ≤ AUC_wait; else "partly". 0.80 is a choice (stated). Calibration per arm reported, not gating.
**Secondaries (M9-S175 only):** S1 share of changed W0 answers (token ids vs the fix) already in known_alternatives ≥ 0.5 → "repeatable";
S2 per prompt (≥ 3 changed calls in W0 and W60) median first-token top-20 max |Δ logprob| W60 / W0 < 1 on ≥ 15 prompts → "the wait shrinks the
disturbance"; S3 log latency on T, call index and changed within (prompt, token ids, arm) groups: changed coefficient > 0 with t ≥ 2 → "changed
calls are slower".
**Expected (S):** S175 holds (AUC near 0.9; calibration may shift with ambient); S176 partly or fails (post hoc v79 slope ~6× flatter, AUC 0.63
on 116 calls); S1 repeatable; S2 shown; S3 shown but small.
**Scorer:** `bench/nd_s175.py`, 11 tests (`tests/test_nd_s175.py`); mutations caught: AUC comparison dropped, AUC floor 0, ALT_MIN 0.9,
size prompts 14, latency t ≥ 2 dropped, law replaced by the wait model, ties ignored, chip key ignored.
**Queue:** SM8650 M9-S156 (filler, started 15:23) is stopped at once (no trap; partial rows kept) and M9-S175 runs next; M9-S156 re-queued after.

**M9-S175 / M9-S176: law_v79 freeze recorded (2026-11-24 18:03 laptop clock, commit f192a28f, before any SM8750 M9-S175 call and before M9-S176 was scored).**
law_v79 a = -1.6133, b = 1.0135 per 10 °C, c = 3.6679 per 100 µs; wait_only_v79 a = 1.4146, c = 3.4733 per 100 µs. Fitted on G's M9-S172 pass a
(W0_a, W30_a, W60_a, W100_a; 1,175 usable calls; the 17:47 snapshot of m9.log / temps.tsv; fix reference from C_a, the only fix arm then run),
by `reports/nd/m9_s175_freeze.py` (same calls and code path as `bench/nd_s172.py`). The script reproduces the frozen v75 law to 14 digits; a
Nelder-Mead fit of the log-likelihood agrees to 4e-8. Frozen-file sha256: e1194e9f… before, 00b472ef… after; the v75 entries are byte-identical.
Nothing else in the amendment changes.

## Amendment M9-S172 / M9-S175 (SM8750): cooling start threshold raised from 36.0 to 42.0 °C (fixed 2026-11-24 18:09 laptop clock, BEFORE any call of the arms it covers; S, Shubham: "raise threshold")
**Why.** M9-S172's W30_b has waited 3 h 11 min (G's TASKS row 16:50 and 17:50): since 14:45 the idle SM8750 reads 36.5–41.9 °C
(cooling-loop readings, no server running), above the registered COOL_C = 36.0, which has not been met since 13:43. G left COOL_C unchanged and asked.
**Value, by the rule that set 36.0.** The original value was "the idle maximum, 35.7, rounded up" (this file, M9-S101 cooling note).
Same rule on the current idle level: the highest cooling-loop reading in the hour before the stall check (16:47–17:47, no server running) is
41.9 °C, rounded up to **42.0 °C**. No other value was tried. The 10-minute minimum gap between arms is unchanged.
**Applies to:** (1) M9-S172 SM8750 arms **W30_b, W0_b, C_b**, or any of them whose first call had not started when this amendment was
committed (an arm already started keeps 36.0); (2) **every arm of the M9-S175 twin on the SM8750** (`results/nd/run_m9_s175.sh sm8750`
now sets COOL_C = 42.0; one value for the whole twin, so it has no internal pass a / pass b difference). **Does not apply to:** M9-S172 pass a,
W100_b, W60_b, or anything on the SM8650 (M9-S175 there keeps 35.1).
**Consequences, stated before the data.** (a) M9-S172 pass b now has two start levels (W100_b, W60_b at 36.0; the rest at 42.0 or the idle
level); each arm is still scored on its own calls' measured temperature, as registered, so the reading rule is unchanged, but an arm that
starts hotter is a harder test of the heat term. (b) The twin starts about 4–6 °C hotter than the SM8650's S175 and than the pass a the
law_v79 was fitted on; temperature is a covariate of the law, so this is a test of the law over a different range, not a different law.
Both go in the report as protocol differences. (c) Heat is causal (M9-S167), so none of this is a neutral change; it is the price of
finishing. **Reading rules, laws, frozen file, scorers: unchanged.**

**Record of what ran (added 2026-11-24 18:15, from G's TASKS rows 18:11 and 18:12; not a change to the amendment).** G's own instruction ("move the threshold to 40")
crossed with this amendment: M9-S172 W30_b started at 18:10:38 at 39.9 °C under a driver-side 40.0 (`COOL_C_SM8750`, queue v12); the amendment commit
(18:10:06) precedes that call, and 39.9 °C also meets 42.0, so W30_b is covered and nothing about it differs from the registered rule. W0_b, C_b, the
M9-S175 twin, M9-S160 and M9-S161 run at 42.0 (queue v13, swapped in at the W0_b boundary on Gagan's "do 42"; G confirms the swap in TASKS).
Each pass-b arm's start temperature is reported next to its numbers.

**M9-S176 result (scored 2026-11-24 19:07 laptop clock; S).** Registered command `python -m bench.nd_s175 cross results/nd/m9_s172_sm8750 6` (law_v75 and wait_only_v75, frozen 15:32, applied unchanged to all 8 SM8750 W arms; G's M9-S172 finished 19:01:46, all 10 arms pushed 19:04): **reading "partly"** (`reports/nd/m9_s176_reading.json`). Calls 2,355, changed 1,105. Law: Brier 0.376, log loss 1.568, AUC 0.835. Wait-only: Brier 0.203, log loss 0.626, AUC 0.796. By the registered rule: AUC_law ≥ 0.80 and > AUC_wait, but Brier_law ≥ Brier_wait, so neither "holds" nor "fails". Calibration: the v75 law predicts 196–290 changed calls per arm where 28–234 were observed (e.g. W100_b 196 vs 30, W0_b 290 vs 234): it over-predicts changes in every arm, most at long waits. **Plain words:** the 8 Gen 3 law ranks the 8 Elite's calls well (better than the wait alone) but its constants do not carry over; the form transfers, the numbers are per chip. **Error recorded:** the first run of the scorer today used the chip argument "v79" by mistake, which applies law_v79 (the 8 Elite's own law, fitted on pass a, so pass a is in-sample) to all 8 arms; that is NOT M9-S176. It is kept as `reports/nd/m9_s176_posthoc_ownlaw_v79.json` and labelled post hoc (Brier 0.163, AUC 0.836 vs wait-only 0.179 / 0.796); it was run before the registered one and did not influence which reading is reported. G's own registered M9-S172 reading (forward, pass b only) is "holds forward", 4 of 4.

## Amendment M9-S177 (R4 / #1, SM8650, S): is the race visible as a stale read at the HMX output copy, and is it partial or whole-tile? (fixed 2026-11-24 19:52 laptop clock, BEFORE any call of M9-S177; S, Shubham: "do b ... do registration also")
**Why.** Post hoc (`rawdata_review_2026-11-24.md` §2): a longer wait makes the disturbance smaller as well as rarer. Spec `paper_nd/patches/s177_stale/SPEC.md`;
G built **pin-stale 7c6832073** on pin-nopipe d0449474e (`results/nd/m9_s177_build.txt`; package sha256 41f42585…66bd, manifest 59baeceb…c003, both
checked on this laptop). `ND_STALE=1` (bit 16384): after every HMX output copy, re-read the VTCM output into a DDR scratch twice and count elements
that differ bit for bit from what the copy wrote; per DSP session cumulative counters printed as `nd stale: chunks … stale_chunks … stale_elems …
stale_tiles … pass2_elems … skipped … first …` whenever a stale counter changes. `ND_STALE_SELFTEST=1` (bit 32768) flips one known element of the first
re-read once per session (model output untouched).
**Design (SM8650, default 4 threads, Llama 3.2 3B, the 20 agent prompts, date pinned, M9-S172's cooling rule 35.1 °C / ≥ 10 min, 2-s temperature log, the
20:20–21:00 board window skipped).** **Every arm adds `ND_NOPIPE=1`** (synchronous HMX loop, so nothing overwrites the VTCM output between the copy and the
re-read; M9-S173 showed the race persists on v75 with it: NP 33 and 74 odd of 298). Arms, palindromic:
C_a (`ND_HMX_NHVX=1 ND_STALE=1`, 5 reps = 100 calls, negative control) · T_a (`ND_STALE=1 ND_STALE_SELFTEST=1`, 1 rep = 20 calls, positive control) ·
D_a (detector off, 8 reps = 160) · S0_a (`ND_STALE=1`, 8 reps) · S60_a (`ND_STALE=1 ND_LINE=out ND_LINE_US=60`, 8 reps) | S60_b · S0_b · D_b · C_b.
Driver `results/nd/run_m9_s177.sh`; output `results/nd/m9_s177_sm8650/`. "Changed" = the call's full record differs from the fix record of its prompt
(C_a and C_b, as M9-S172); first 2 calls of each arm and failed calls set aside.
**Per-call attribution.** In each arm's lane log, call i spans from its `processing task` line to the next call's (the last call to the end of the log);
a call's stale counts = the last `nd stale: chunks` line inside its span minus the last such line before it (0 if none inside). A call has a
**stale event** if its stale_elems difference > 0.
**Validity (all needed for any reading):** V1 T_a's lane log has a `nd stale: chunks` line with `first 80000000` and stale_elems ≥ 1 (the self-test
reached the host); V2 C_a + C_b: 0 stale elements in total (the detector sees nothing without the race); V3 D_a, D_b, S0_a, S0_b each have
≥ 3 of 20 prompts varying (the race is present at the default with the synchronous loop); V4 each arm's lane log shows `nd stale: ND_STALE=…`
with bits 16384 (STALE arms), 49152 (T_a) or 0 (D arms), `pipeline forced off` in every arm, ND_LINE bits 256 only in S60 arms, threads 4.
**Perturbation (decides whether any element reading is made).** Changed share in S0 (a+b) vs D (a+b), one-sided Fisher "S0 lower". If S0's share is
< half of D's **and** p < 0.05: **"the detector moves the race"**; readings 1–3 are then reported only as post hoc.
**Reading 1 (link, primary):** over S0 calls: if changed calls ≥ 10 and none has a stale event → **"not visible at the output copy"**; if P(stale event |
changed) > P(stale event | unchanged), one-sided Fisher p < 0.05, **and** P(stale event | changed) ≥ 0.5 → **"the race is a stale read at the output
copy"**; otherwise **"partly"**. (Fewer than 10 changed S0 calls → "no reading: too few changed calls".)
**Reading 2 (shape, only if reading 1 is "stale read"):** over S0 stale events, median of stale_elems / stale_tiles (elements per stale 32 × 32 tile,
1,024 max): < 512 → **"partial landing"**; ≥ 922 (90 %) → **"whole tiles"**; else **"mixed"**. Secondary: share of events with pass2_elems > 0
("still changing after the first re-read").
**Reading 3 (wait, only if reading 1 is "stale read"):** S60 vs S0, stale events per call, one-sided Fisher "S60 lower", p < 0.05 → **"the wait reduces
stale reads"**, else "not shown"; plus the same shape median for S60 (reported).
**Fixed now:** every threshold above (10 changed calls, 0.5, 512, 922, p 0.05, 3 of 20 prompts, half of D's share). **Scorer:** `bench/nd_s177.py`, written
and tested (with mutation checks) **before** any M9-S177 row or lane log is opened; it implements exactly these rules.
**Limits, stated now:** one chip, one model; the detector cannot tell a change in `vtcm_src` from one in `vtcm_src2` (G); its re-read runs on one thread
from DDR, so it delays the next chunk (that is what the perturbation check is for); the first-event record holds only one event per session, with no
layer or op. **Expected (S):** perturbation is likely (every sync-type probe so far moved the race); if not, "stale read" with "partial landing".

**M9-S175 SM8650 result (read 2026-11-24 19:56 laptop clock from the driver's own `results/nd/m9_s175_sm8650/reading.json`; S).** Validity all true. **Primary: "the margin
law holds"** (2,384 calls, 1,528 changed; law Brier 0.113, log loss 0.352, AUC 0.915; wait-only 0.138 / 0.435 / 0.857; per-arm counts within 10 calls).
**S1 "repeatable"** (118 of 131 changed answers already known, 0.901 ≥ 0.5). **S2 "the wait shrinks the disturbance"** (19 of 20 prompts below 1, median
W60/W0 0.872). **S3 "changed calls are slower"** (+1.29 %, t 7.1, n 1,896). Abstract sentence by the registered rule: **P1** (M9-S175 holds; G's M9-S172
SM8750 holds forward), worded with "constants fitted per chip" after M9-S176 "partly"; the SM8750 twin is still running and is reported when it reads.

**M9-S177 on the SM8750 (G runs; note fixed 2026-11-24 21:06 laptop clock, BEFORE any SM8750 M9-S177 call).** Same design, arms, per-call attribution,
validity, perturbation rule and readings 1–3 as above, with the 8 Elite's own settings: default **6 threads** (V4 checks 6), `libggml-htp-v79.so`,
COOL_C **42.0 °C** (as for the twin), its own fix reference (C_a, C_b), output `results/nd/m9_s177_sm8750/`. Driver `results/nd/run_m9_s177.sh sm8750`;
scorer `python -m bench.nd_s177 read results/nd/m9_s177_sm8750 6` (threads parameter added and tested; the SM8650 reading uses 4, unchanged).
Each chip is read on its own; no pooled reading.

**M9-S175 SM8750 rerun ("r2"; note fixed 2026-11-24 23:29 laptop clock, BEFORE any call of the rerun; S, Shubham: "yes").** The first SM8750 twin
(`results/nd/m9_s175_sm8750/`) is **"no reading"** and is kept as it is: W30_a and W60_a were answered by W0_a's leftover server (G, TASKS 22:46
and 22:50; ready after 0.0 s, a bind failure in W60_a's lane log), and W0_a is partial. **The rerun counts as the SM8750 twin:** same driver
(`run_m9_s175.sh sm8750`, now with `M9_S175_OUT=results/nd/m9_s175_sm8750_r2`), same pin-nopipe package, same 10 arms and calls, **every arm at
COOL_C 42.0** (no internal start-temperature difference), the same frozen law_v79 / wait_only_v79 (18:03, unchanged), the same primary and
secondary readings and scorer (`bench.nd_s175 read <dir> 6 v79`). Run only after G's leftover-server guard in `bench.board` is in place and
tested (S's yes, same time). Seeing the first twin's clean pass-b rows changes nothing here: nothing is re-fitted or re-thresholded.

## Amendment M9-S178 (quantization × chip, both chips; S runs SM8650, G runs SM8750): does the weight format change run-to-run variation, and does that differ between chips? (fixed 2026-11-24 23:36 laptop clock, BEFORE any call; S, Shubham: "my TA suggests to add how quantization affects determinism across chipsets")
**Why.** So far 8-bit weights were tested on the 8 Elite only (M9-S72: Q8_0 varies at the default, 18 / 20 prompts; 3 threads repeatable).
**Formats.** Only the two formats that run on the Hexagon NPU in this backend: **Q4_0** (`Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, every matrix Q4_0,
embedding and output Q8_0) and **Q8_0** (`Llama-3.2-3B-Instruct-Q8_0-pure.gguf`, sha256 d91f61ab…, every matrix Q8_0), both in `bench.board.CANDIDATES`.
K-quants are not tested: in this backend they run on the CPU, not the NPU (`reports/phase0b_board_setup.md`); the paper says so. F16 is not tested
(no board has room for a 3B F16 file and the 1B would change the model, not only the format).
**Design (per chip).** Package pin-nopipe d0449474e (as M9-S172 / S175), default threads (SM8650 4, SM8750 6), the 20 agent prompts × 5, date pinned,
cooling (SM8650 35.1 °C, SM8750 42.0 °C, ≥ 10 min), 2-s temperature log, board window 20:20–21:00 skipped. Arms, palindromic:
**C4_a D4_a D8_a C8_a | C8_b D8_b D4_b C4_b** (D = default, no env; C = the fix, `ND_HMX_NHVX=1`; 4 = Q4_0, 8 = Q8_0). Driver `results/nd/run_m9_s178.sh
sm8650|sm8750`; scorer `bench/nd_s178.py` (written and tested before any row). "Changed" = a call's full record differs from its own format's fix
record (C arms of that format, which must agree); first 2 calls of each arm and failed calls set aside.
**Readings, per chip.** R1 for each format: **"varies"** if both D arms have ≥ 3 of 20 prompts varying; **"repeatable"** if both have ≤ 1; else "partly".
R2 for each format: **"the fix holds"** if both C arms have ≤ 1 prompt varying, else "the fix leaks". R3, the format effect: changed calls pooled over
D4_a + D4_b vs D8_a + D8_b, two-sided Fisher exact; p < 0.05 → **"Q8_0 changes more often"** or **"Q8_0 changes less often"** (by direction); else
**"no format effect shown"**. **Across chips (reported, no test):** the four R1 / R2 cells and the two R3 readings side by side. Secondary (reported):
median first-token disturbance size (max |Δ logprob| over the top 20, as M9-S175 S2) for D4 vs D8, and median call time per arm.
**Validity:** each format's two C arms give one fix record per prompt (as M9-S172); threads as registered in every lane log;
every arm's model sha256 checked on the board by `bench.board` before its first call.
**Limits, stated now:** one model (Llama 3.2 3B), two formats, short sessions (100 calls per arm); heat differs between arms (palindrome balances it
in order; start temperatures reported). **Expected (S):** both formats vary on both chips and the fix holds for both; no format effect, or Q8_0 slightly
less often (larger weights, same race; a guess).
**Board space.** The Q8_0 file is 3.4 GB; the SM8650 has about 4.0 GB free, so the driver checks free space before pushing and stops if short
(Shubham's standing rule: back up and delete only when needed, never on its own).

**M9-S177 SM8650 result (read 2026-11-25 01:11 laptop clock from the driver's own `results/nd/m9_s177_sm8650/reading.json`; S).** **Registered reading: "no reading: invalid
(V3_race_present)".** V1 (self-test reached the host) true, V2 (fix arms read 0 stale elements) true, V4 (flags) true, V5 (calls attributed) true; **V3 false**:
V3 required each detector-on arm S0_a and S0_b to have ≥ 3 of 20 prompts varying, and they had 0 and 1 (D_a, D_b: 18 and 18). **Design flaw, recorded, not
re-scored:** V3 demanded the race be present in the arms where the detector runs, which is exactly what the perturbation check was meant to test; a
detector that removes the race can only read "invalid" this way, not "the detector moves the race". No threshold was changed after seeing the data.
**Post hoc (not registered; the same perturbation computation the registration defines, run by hand):** changed calls D 73 of 316 (23 %), S0 (detector on, no
wait) 1 of 316, S60 (detector on, 60 µs wait) 0 of 316; one-sided Fisher "S0 lower than D" p = 4 × 10⁻²³. **So the detector removes the race**, as every
sync-type probe before it (M9-S61, S64, S75); calls ran about 3.7× slower with it (median 11.3 s against 3.1 s). **No element-level reading is claimed.**
The detector recorded stale reads in only 1 of 4 detector-on arms (S0_b: a single event, 32 elements in 1 tile, all 32 still differing at the second
re-read; none in S0_a, S60_a, S60_b, C_a, C_b), too few to say anything about partial or whole-tile landing. Self-test: first event `80000000` seen in T_a, as designed.
**What this does for the paper:** M9-S177 is a "probe that moves the race" result and goes in the same row as the other such probes; limitation 4 stays
"located and characterised, not observed". The SM8750 half (G, queued) is still worth running: the detector may not remove the race there, and the registration
applies unchanged; if it also reads "invalid", it is not repeated.

## Amendment M9-S179 (quantization extensions, both chips; S runs SM8650, G runs SM8750): does the weight format change run-to-run variation across models, and does a model with no weight dequantization (F16) still vary? (fixed 2026-11-25 01:31 laptop clock, BEFORE any call; S, Shubham: "yes do a, b, c, d skip e")
**Why.** M9-S178 compares Q4_0 and Q8_0 on Llama 3.2 3B. (B) asks whether that holds across models; (C) is a mechanism test: F16 weights need no block
dequantization (`bench`-pinned source: `ggml_hexagon_supported_mul_mat` accepts F16 weights and the HMX path converts them with `convert_f16_worker_loop`, no
`is_quant` stage), so if F16 still varies the race does not need the dequantization of quantized blocks; if it repeats, that stage is part of it.
**Feasibility (checked 25 Nov, code and files, not a board run).** F16 MUL_MAT is supported in the pinned backend (99b95488c). Weights must be on the NPU: every arm's lane
log must show every layer offloaded and a nonzero HTP0 model buffer (validity; if F16 falls back to the CPU the model is not scored).
**Models and formats** (all sources and recipes as the existing files, RUNLOG_q8_builds.txt): **gem** = gemma-3-1b-it-qat: **Q4_0** (board), **Q8_0** (pendrive, sha256
ec573a51…), **F16** (built 25 Nov from the SAME source revision unsloth/gemma-3-1b-it-qat @ 82120d4d, via the logged 16-bit conversion (sha f1594fa9…, must reproduce) and
`llama-quantize --override-kv tokenizer.ggml.eos_token_id=int:1 … F16`; its sha256 is added to `bench.board.CANDIDATES` before any call); **qw3** = Qwen3-1.7B: Q4_0, Q8_0 (65bb9528…);
**qw05** = Qwen2.5-0.5B-Instruct: Q4_0, Q8_0 (4e54d3d6…). Models run in the order gem, qw3, qw05; each is read on its own. Not run: the 7B / 8B Q8_0 files (no board room),
K-quants (they run on the CPU in this backend), Llama 3.2 3B (M9-S178).
**Design (per model, per chip).** Package pin-nopipe d0449474e, default threads (SM8650 4, SM8750 6), 20 agent prompts × 5 (100 calls per arm), date pinned, cooling
(SM8650 35.1 °C, SM8750 42.0 °C, ≥ 10 min), 2-s temperature log, 20:20–21:00 window skipped. Arms = `bench.nd_s179.arm_names`: for formats 4 (Q4_0), 8 (Q8_0), h (F16) the palindrome
C4_a D4_a D8_a C8_a Ch_a Dh_a | Dh_b Ch_b C8_b D8_b D4_b C4_b (two formats: C4_a D4_a D8_a C8_a | C8_b D8_b D4_b C4_b, exactly M9-S178's order; C = `ND_HMX_NHVX=1`, D = default).
Driver `results/nd/run_m9_s179.sh sm8650|sm8750`, scorer `bench/nd_s179.py` (tests and mutation checks before any row).
**Readings (the scorer implements exactly these; thresholds as M9-S178).** Per format: **R1** "varies" if both D arms have ≥ 3 of 20 prompts varying, "repeatable" if both ≤ 1,
else "partly"; **R2** "the fix holds" if both C arms have ≤ 1 prompt varying, else "the fix leaks"; **R3**, for each format other than Q4_0: changed calls (D_a + D_b, against
that format's own fix record) vs Q4_0's, two-sided Fisher, **α = 0.05 divided by the number of other formats** (0.05 for two formats, 0.025 for three): "<format> changes more / less
often" or "no format effect shown". **Validity (any failure → "no reading: invalid (…)" for that model):** each format's two fix arms give one record per prompt; threads as registered; **every
arm's lane log shows every layer offloaded and a nonzero HTP0 model buffer**. If both D arms of Q4_0 are "repeatable" the model is "not informative at this chip" (R3 is still reported).
**Headline for C (stated now):** on gem, "F16 varies" (R1 for F16 = "varies") means the race does not need block dequantization; "F16 repeatable" while Q4_0 varies means that stage is part of
the race (post hoc reading of a single model and chip; the paper words it as one more piece of evidence, not a proof). Ties to the registered rule for 3 formats are handled by R1 as above.
**D (free, post hoc, labelled so):** heat × format from the temperature logs of M9-S178 and M9-S179: per format, the share of changed calls by 5 °C bin; no registered threshold.
**Board space and files.** The driver pushes a missing file only after checking its sha256 on the laptop and on the board. If space is short it removes ONLY files from its own
list (Llama 3B Q8_0, gem Q8_0 and F16, qw3 Q8_0, qw05 Q8_0) whose laptop copy has the registered sha256 (standing OK, Shubham 21 Nov: back up, then delete when space is short); it never
removes a Q4_0 file or anything else. **Limits, stated now:** small models vary less at the default on the 8 Gen 3 (M9-S46: Qwen3-0.6B and Llama-3.2-1B repeatable there), so "not informative"
is a likely reading for qw05 and possibly others on that chip; one model carries the F16 test. **Expected (S, guesses):** gem varies at Q4_0 and Q8_0 on the 8 Elite; no format effect;
F16: unknown (this is why it is run).

## Amendments M9-S180 to M9-S182 (cost and energy on more models; scale: the 8B) (fixed 2026-11-25 02:32 laptop clock, BEFORE any call; S, Shubham: "queue other runtimes, cost and energy, scale")
**Energy method (S180, S181):** exactly M9-S144 / S145 (`results/nd/run_energy2_sm8650.sh` / `run_energy2_sm8750.sh`, `pin-hmxsel`, arms D_a C_a C_b D_b, D default threads, C `ND_HMX_NHVX=1`, 20 agent prompts × 3 = 60 calls
per arm, date pinned `ND_DATE_STRING="26 Jul 2024"`, cooling ≤ 35.1 °C (SM8650) / 36.0 °C (SM8750) and ≥ 10 min, 2 warm-up calls, 30 s idle at both ends, logger `fg_log.sh` as root, clock sync, `analysis.py --arms`). The only change is a model
override (`ENERGY_MODEL`, unset = the 3B, unchanged). **Every energy figure is labelled "fuel-gauge reading (failed validity probe)" and used as read** (human decision 14–15 Nov). **Reading, as M9-S144:** C / D gross J per call (magnitudes) per
pass: "the fix costs more energy per call" if > 1 in both passes, "less" if < 1 in both, else "no consistent difference"; reported with the median-call ratio; each model read on its own.
- **M9-S180 (SM8650, S):** Llama 3.2 1B (e98128a5…) then Qwen3-1.7B (4a4ebf10…), Q4_0 recipe files already on the board (sha256 checked by `bench.board` at every start). Driver `results/nd/run_m9_s180.sh`, chained after M9-S179 (`chain_s_sm8650_v12.sh`).
- **M9-S181 (SM8750, G):** the same two models plus Llama 3.1 8B (cc8f3ba7…; G re-pushes it, sha256 checked, only if board space allows). Driver and slot are G's.
**M9-S182 (scale: the 8B, SM8750, G): does Llama 3.1 8B vary at the default and does the fix hold?** The 8B has been run once, on one chip, at agent prompts only. Package pin-nopipe d0449474e, default 6 threads, 20 agent prompts × 5 = 100 calls per arm, date pinned,
cooling ≤ 42.0 °C and ≥ 10 min, 2-s temperature log, 20:20–21:00 skipped. Arms C4_a D4_a | D4_b C4_b (`bench.nd_s179.arm_names('4')`; C = `ND_HMX_NHVX=1`, D = default). Scorer `python -m bench.nd_s179 read <dir> 6 4` (one format: R1 and R2 as M9-S179; no R3).
Validity as M9-S179 (fix records agree, threads, every layer offloaded with a nonzero HTP0 buffer). **Readings:** R1 "varies" / "repeatable" / "partly" at the default; R2 "the fix holds" / "the fix leaks". If R1 is "repeatable" the reading is "not informative for the 8B at this chip". Not run on the SM8650
(the 8B has not been mapped on that board); the second unit of either chip is a hardware request, not a run.
**Other runtimes (no new run):** TASKS 8.1–8.3 were run as Amendments ST-1 and ST-2 (stress on every runtime, 300 calls; Genie to harsher levels); the rows were stale. Not possible: Genie at 2,500 tokens on the SM8650 (its 3B bundle's context size is 2,048); the Genie 3B on v79 needs a new AI Hub export (asked of G on 21 Nov).

**Note to M9-S156 (2026-11-25 02:37 laptop clock, no analysis done):** stopped by Shubham ("dont let filler complete") at 02:36:54 inside arm S2_a (74 of 100 calls, both clients); the server on the board was stopped with `bench.board stop`; the partial S2_a files are kept as `S2_a.*.void_stopped_0237.*` (not scored). S1_a (100 calls, done 01:04) stands. The rest (S2_a, S2_b, S1_b) is queued last (chain v13, after chain v12). Chain order on the SM8650 is now M9-S178 -> M9-S179 -> M9-S180 -> M9-S156 (rest).

## Amendments M9-S183 (SM8650, S) and M9-S184 (SM8750, G): ndguard end to end (phase P6 of paper_nd/TOOL_PLAN.md): does the released program detect the race and switch the fix on by itself, with the released fix kit? (fixed 2026-11-25 04:22 laptop clock, BEFORE any call; S, Shubham: "yes do it")
**Why.** M9-S162 / S170 tested the canary-and-restart policy with research scripts, at a registered reading of "partial" (switch at the 2nd / 3rd check). The paper wants to say "we release a program that detects the race and restarts llama.cpp's Hexagon server with the fix". This run tests THAT program (`tools/ndguard`, code frozen at the commit recorded in the driver log; the driver refuses to start if `tools/ndguard` has uncommitted changes) on the released fix kit (`tools/ndguard/fixkit`, package `pin-fixkit`, commit 6da564e17, 26-file driver manifest sha256 edeacebc…c658, checked on the board by sha256 before every arm). It also asks whether three canary prompts detect earlier than one.
**Package and model.** `pin-fixkit` on the board at `/data/local/tmp/llm/nd_m3/pin-fixkit` (pushed by the driver only after the laptop copy matches `MANIFEST.sha256`, then compared on the board); Llama 3.2 3B Q4_0 (pure, emb Q8, `bench.board.CANDIDATES`); default threads (SM8650 4, SM8750 6); date pinned (`ND_DATE_STRING="26 Jul 2024"`); cooling (SM8650 ≤ 35.1 °C, SM8750 ≤ 42.0 °C as M9-S179) and ≥ 10 min before every arm; 2-s temperature log; 20:20–21:00 skipped; one server start per arm segment; **2 warm-up calls of the canary prompt after every server start, sent and not used** (the guard sends them).
**Arms (palindromic, 10; 5 blocks of the 20 agent prompts, `reports/data/nd_m9_first20.json`, = 100 calls per arm; in G arms the guard runs before each block).**
C_a D_a G1_a G3_a G1c_a | G1c_b G3_b G1_b D_b C_b. **C** = `ND_HMX_NHVX=1` all session, no guard (the fix record and the fix check). **D** = default, no guard (the unguarded baseline and positive control). **G1** = default start, guard with one canary (prompt 1 of the file). **G3** = default start, guard with three canaries (prompts 1–3; the block differs if any pair differs). **G1c** = fix on from the start, guard with one canary (false alarms). The guard is `ndguard.Guard` through `ndguard.GuardedClient`-style calls: before every block, each canary prompt twice; on a differing block, restart with `ND_HMX_NHVX=1` (through `bench.board`), 2 warm-ups, startup-log check (fix on, every layer offloaded), canaries again. Runner `bench/nd_s183_run.py`, driver `results/nd/run_m9_s183.sh sm8650|sm8750` (SM8750 = M9-S184, G's), scorer `bench/nd_s183.py` (tests and mutation checks before any row).
**Measures per arm.** The guard events (block, canaries differing, switched, canaries differing after). **Changed call** = the call's full record (token ids and log-probabilities) differs from the fix record of its prompt (C_a and C_b, which must agree). For G arms: **sw_check** = the 1-based block check at which the guard switched (none = 6); **exposure** = changed calls in the blocks before the switch block; **after_varying** = prompts (of 20) with any changed call in the blocks from the switch block on (the switch happens before that block's calls). D and C arms: prompts varying (of 20). Cost: median call time of the 20-prompt calls per arm; canary calls per arm (reported only).
**Readings (the scorer implements exactly these).** **R1, per variant (G1, G3), both arms:** "**the guard works**" if sw_check ≤ 2 and after_varying ≤ 1 in both arms; "**the guard does not work**" if an arm never switches or has after_varying ≥ 3; else "**partial**" (the same thresholds as M9-S162). **R2, 3 canaries against 1, pass by pass (a with a, b with b):** "**3 canaries detect earlier**" if sw_check(G3) ≤ sw_check(G1) in both passes and < in at least one; "**3 canaries do not help**" if sw_check(G3) > sw_check(G1) in at least one pass; else "**no difference shown**". **R3, false alarms:** on the two G1c arms, canary pairs that differ out of the pairs checked: "**no false alarms in N checks**" or "**false alarms: k of N**". **R4, baseline:** "the default varies" if both D arms have ≥ 3 of 20 prompts varying, "the default repeats" if both ≤ 1, else "partly"; if the default repeats, R1 and R2 read "**no reading: the default did not vary**". **R5, the kit is the fix:** "the kit's fix holds" if both C arms have ≤ 1 of 20 prompts varying, else "the kit's fix leaks".
**Validity (any failure → "no reading: invalid (…)").** V1 the two C arms give one record per prompt and agree; V2 the package on the board equals the manifest (26 files) at every start; V3 every segment's lane log: threads as registered, every layer offloaded, nonzero HTP0 buffer; the `nd hmxcap` line shows the fix OFF in D arms and in G1 / G3 before the switch, ON in C arms, in G1c arms and in G arms after the switch; V4 each G arm has exactly 5 guard events and a restart exactly where an event says "switched"; V5 the driver log holds the ndguard commit and a clean `tools/ndguard`.
**Claim this supports, stated now.** If R1 reads "works" or "partial" for G1: the paper may say "ndguard switches within N canary checks on the released kit" with N the largest sw_check, on this chip, this model, this prompt set; "does not work" means the paper says so. No claim for Genie, LiteRT, other models or chips; the exposure (calls before the switch) is stated as measured. **Expected (a guess):** G1 switches at the 2nd–3rd check as M9-S162; G3 earlier or equal; no false alarms.
**Limits, stated now.** One model, one chip per run; 2 passes per variant (R2 has little power); the canary prompts are the first three of the file (a choice, not derived); a switch restarts the server, so the blocks before it are unprotected by design; 5 blocks per arm; heat is not controlled beyond the cooling rule.

**M9-S184 (SM8750, G): the SM8750 half of Amendment M9-S183, registered with its chip constants (fixed 2026-11-25 04:31 laptop clock, BEFORE any SM8750 call; S, Shubham: "register the run for 8750").** The design, arms, readings, validity rules, claim and limits are those of M9-S183 above, unchanged; only these constants differ. Serial 1d9c8f40; default threads 6 (the validity rule reads `hwinfo: threads 6`); Hexagon v79 (`libggml-htp-v79.so` of the kit); cooling ≤ 42.0 °C (`COOL_C_SM8750`, as M9-S179) and ≥ 10 min before every arm; output `results/nd/m9_s184_sm8750`; scorer `python -m bench.nd_s183 read results/nd/m9_s184_sm8750 6`. Driver `results/nd/run_m9_s183.sh sm8750` (same file as M9-S183; the chip argument picks the constants; it needs `~/nd-m3-build/pin-fixkit/pkg/llama.cpp` on G's Mac equal to `tools/ndguard/fixkit/MANIFEST.sha256`, and a clean `tools/ndguard`, scorer and runner at G's commit, which the driver records). **Slot (G's queue):** after M9-S179, before the fillers M9-S160 / S161; M9-S181 / S182 are G's call. The two chips are read separately; the paper words the program's claim from both readings together only when both are valid. Whether M9-S183 and M9-S184 run with the same ndguard commit is recorded, not required.

**Slot change for M9-S184 (2026-11-25 04:40 laptop clock, no call made; S, Shubham: "put it at end"):** the SM8750 run goes at the END of G's queue, after M9-S179, M9-S181 / S182 and the fillers M9-S160 / S161; it replaces the slot line above. Nothing else in the registration changes.

## Amendment M9-S185 (SM8750, G runs): does F16 vary when the chip is hot, a test of "needs block dequantization" against "F16 is only slower"? (fixed 2026-11-25 13:35 laptop clock, BEFORE any call; S, Shubham: "yes" to the speed-matched F16 test)
**Why.** M9-S179 (SM8750, gemma-3-1b, G's early look from the arm logs): at the default F16 varies on 0 / 0 prompts, Q8_0 on 5 / 4, Q4_0 on 15 / 10, and a F16 call takes 1.57 s against 0.92 s for Q4_0. Two readings fit: (a) the race needs the block dequantization that F16 skips; (b) F16 is only slower per call, and extra time gives margin (the wait law, M9-S172: wait helps, heat erodes). The two predict differently under heat: (b) says heat can erode the margin and bring variation back in F16; (a) says F16 stays repeatable however hot. Heat is a knob we already control and have shown to be causal on this chip (M9-S125); it needs no change of format or code.
**Design.** Llama-free: gemma-3-1b-it-qat in two formats only, **Q4_0** (the positive control) and **F16** (files and sha256 as M9-S179: `bench.board.CANDIDATES`), package pin-nopipe d0449474e as M9-S179, default 6 threads, 20 agent prompts × 5 = 100 calls per arm, date pinned, 2 warm-up calls per start sent and not used, 2-s temperature log, 20:20–21:00 skipped. Arms (palindromic, 12): C4_a Ch_a | D4c_a Dhc_a D4h_a Dhh_a | Dhh_b D4h_b Dhc_b D4c_b | Ch_b C4_b. **C** = `ND_HMX_NHVX=1` (the fix record per format, cool); **D…c** = default, started cool (cooling ≤ 42.0 °C and ≥ 10 min, as M9-S179); **D…h** = default, **hot start**: before the arm the NPU lane (same format) serves the 20 agent prompts back to back (`bench.nd_probs`) until cpu_max_c ≥ **74.5 °C** or 15 min have passed; the server is stopped and the arm starts at once (the arm's start temperature is logged). **74.5 °C** is the median H-block start temperature of this chip's randomised heat run (M9-S125, `results/nd/m9_s125_sm8750/blocks.tsv`, 15 H blocks), so "hot" means as hot as the hot blocks that made heat causal. Safety: no run or heat step starts at cpu ≥ 95 °C. Format code: 4 = Q4_0, h = F16; arm = <D|C><4|h>[c|h]_<a|b>. Driver `results/nd/run_m9_s185.sh` and scorer `bench/nd_s185.py`, written by S and tested (with mutation checks) before any call.
**Measures.** Per arm: prompts varying (of 20), calls changed against the format's fix record, start and end cpu °C, median call time. **Changed call** = full record differs from its format's fix record (the two C arms of that format, which must agree).
**Readings (the scorer implements exactly these).** Per format and condition, over its two passes: "**varies**" if both ≥ 3 prompts varying, "**repeats**" if both ≤ 1, else "**partly**". **R1, the control:** Q4_0 hot must read "varies"; else the whole run reads "**no reading: the control did not vary**". **R2, F16 hot (if R1 holds):** "**F16 varies when hot**" (the race does not need block dequantization; F16's silence at the default was margin), "**F16 repeats when hot**" (F16 did not vary at the heat tested; (a) is not excluded and neither is a margin larger than this heat erodes), or "**partly**". **R3, reported only:** F16 cool (should repeat, as M9-S179), Q4_0 cool (should vary), the cost in call time of each format. **Validity (any failure → "no reading: invalid (…)"):** V1 each format's two C arms agree and give one record per prompt; V2 threads 6 and every layer offloaded with a nonzero HTP0 buffer in every arm's lane log; V3 every hot arm starts at cpu_max_c ≥ 74.5 °C and every cool arm at ≤ 42.0 °C ("not hot" / "not cool" is a failure, never silently scored); V4 the package on the board equals the laptop's by sha256.
**Claim this supports, stated now.** R2 "F16 varies when hot": the paper may say the race exists without block dequantization and that F16's quiet default is margin, one chip, one model. R2 "F16 repeats when hot": the paper says F16 did not vary even when hot, on one chip and one model, and does NOT call it proof that dequantization is required. No claim for the 8 Gen 3 (M9-S179 shows its small models repeat at the default there, so the control cannot vary).
**Slot (G's queue).** After M9-S179, before the fillers M9-S160 / S161 and M9-S184 (last). About 4 h* (12 arms, hot arms add a heat phase of up to 15 min).
**Limits, stated now.** One model, one chip, one heat level; hot means a start temperature, the arm cools as it runs; the heat phase heats with generation; F16's speed is not matched in time, the test asks whether heat brings the race back, not whether time was matched; two passes per condition.

**Note to M9-S183 / S184 (SM8650 run finished 13:40; 2026-11-25 14:37 laptop clock; no analysis rule changed).** The driver's `driver_checks.json` writer failed on every arm (a shell `true` inside `python -c`: NameError, `results/nd/m9_s183_sm8650.out`), so the scorer first read "no reading: invalid (V2, V5)" (kept as `reading_original_invalid_no_driver_checks.json`). The facts V2 and V5 test were checked and logged by the driver itself: it starts an arm only after the board's pin-fixkit equals the manifest (all 10 arms started; the log line "26 files equal by sha256 … version has 6da564e17") and it refuses to start with uncommitted ndguard code (commit 674786cd logged at 10:56:46). `driver_checks.json` was therefore reconstructed from `m9.log` (file says so) and the scorer rerun; that is the reading reported. The driver is fixed (the writer uses `('$pk'=='true')`; tested in isolation) before M9-S184 uses it. Recorded, not re-registered.

## Amendment M9-G1 (SM8750, G): does a second Genie process on the NPU raise Genie's variation when heat is held down? (fixed 2026-11-25 16:03 laptop clock, BEFORE any call; design and run G, Gagan: "I approve. let's do those tests")
**Why.** Google's LiteRT on the Qualcomm NPU varies when two processes use the NPU at once (M9-S119, S132: one process 0 / 598 hot, two 65
and 49 / 598). Qualcomm's own Genie varies with heat (ST-2, M9-S121) but was never run as two processes. This asks whether Genie shares LiteRT's
trigger, with heat held down so the two levers are not confounded.
**Engine, files, prompts (exactly M9-S121's arm C, SM8750):** Genie, the board's Llama 3.2 1B Instruct W4A16 bundle
(`/data/local/tmp/genie_bundle`; context binaries sha256 30af6945… / 9d81ad67… / 04c4e755…), config `genie_config_nd_cap200_sm8750.json`
(sha256 319fca35…), QAIRT libraries `/data/local/tmp/qairt/lib/aarch64-android` and `…/hexagon-v79/unsigned`; the six 1,400-token prompts
`reports/data/nd_stress_genie_1400.json` (sha256 53128df5…) × 50 = 300 calls per process per arm; every call starts only at cpu_max_c ≤ **80 °C**
(`bench.nd_genie run --hold-c 80 --temp-each-call`, as M9-S121 C). New runner options, default unchanged: `--prompt-file` (each process its own
prompt file, so two processes cannot overwrite each other's prompt) and `--wall` (laptop wall-clock start / end of every call).
**Arms (palindromic):** **H1_a** one process | **H2_a** two processes at once | **H2_b** two processes | **H1_b** one process. In H2 the second process
gets the same six prompts rotated by 3 (so the two processes run different prompts at the same moment), its own prompt file, and starts
2 s after the first. Cool start before each arm: ≥ 10 min after the previous board call and cpu_max_c ≤ 42.0 °C (the current SM8750 rule;
M9-S121 used 36.0, a recorded difference). **No other NPU user:** `bev-decide` (FieldMind's decider lane, `--device HTP0`) was stopped at
16:02 today (Gagan's OK) and is not restarted during M9-G1; the driver waits while any llama-server, genie-t2t-run or bev-decide runs.
**Measure:** per process file, ST-2's (`bench.nd_stress.analyse_session`: first 2 calls aside; odd = reply text differs from that prompt's modal
reply in the file). **Reading (`bench.nd_g1`):** pooled odd / counted calls, the two one-process arms against the four two-process files,
two-sided Fisher exact test: "**two processes raise Genie's variation**" if p < 0.01 and the two-process rate is higher; "**two processes lower
Genie's variation**" if p < 0.01 and lower; else "**no two-process effect shown**". **Validity (any failure → "no reading: invalid (…)"):** every
arm file present and each process answers ≥ 95 % of its calls; ≥ 95 % of all calls start at ≤ 80 °C; in each H2 arm ≥ 80 % of each process's
calls overlap in wall time a call of the other process. **Reported, not read:** varying prompts per file; whether the two processes give the same
modal reply per prompt; median call; hold waits; start temperatures.
**Expected (a guess, not a test):** no two-process effect shown (M9-S121 C had 2 / 300 odd; a second process may only cost time, as on the ANE).
**Power, stated now:** if the one-process rate is M9-S121 C's (2 / 300), two processes at 2.5 % (LiteRT's M9-S119 level is ~10 %) would read
"raise"; a rate below ~1.5 % may not. **Limits:** one model (1B), one chip, one prompt set; CPU-zone temperature only; Genie has no
log-probabilities, so the record is the reply text; the hold makes the two processes' calls wait for each other's heat.
**Slot:** SM8750 queue v21, after M9-S179 (its last model, qw05), before M9-S185. About 4 h*.

**Note to every SM8750 run since 2026-11-22 ~16:20 (G, 2026-11-25 16:03, found today, no analysis changed).** `bev-decide` (bench.board's bev lane,
Llama-backbone 0.4B Q8_0, `--device HTP0 -ngl 99`, port 8082) was resident and idle on the SM8750's NPU from about 22 Nov 16:20 until
G stopped it at 2026-11-25 16:02 (Gagan's OK). So every SM8750 run in that window (incl. M9-S168/169, S170, S172, S173, S174 smoke, S175
and r2, S177, S178, S179's gemma and Qwen3 models) ran with a second, idle NPU session present; it received no requests. M9-S179's qw05
model runs without it. Its effect on those runs is not known; the fix arms read 0 throughout, so it did not break the fix.

## Amendment M9-G2 (G's Mac, Apple M5): does the Apple Neural Engine stay repeatable at four processes at once and over a 3,000-call hot session? (fixed 2026-11-25 16:08 laptop clock, BEFORE any call; design and run G, Gagan: "I approve. let's do those tests. just make sure my mac will be safe")
**Why.** ST-1a / ST-1a2 found the ANE repeatable (0 odd in ~8,000 calls incl. two and three processes, 1,500 hot calls, GPU / memory /
bursty load), which bounds its per-call change rate at about 3 / 8,000 ≈ 0.04 % (rule of three). LiteRT on the Qualcomm NPU varies with two
processes; this pushes the ANE past every lever tried so far, to tighten that bound and test concurrency beyond three processes.
**Engine, files, prompts:** exactly ST-1a2's (`bench/nd_ane_llm.py`, Core ML `CPU_AND_NE`, ANEMLL Llama 3.2 3B ctx1024 0.2.0 and 1B 0.3.4,
`results/nd/st1a2_mac/prompt_ids.json` sha256 ed199444…, 20 prompts, cap 60, token record = ids + log-probabilities).
**Arms (order fixed; ≥ 10 min idle without load between arms):** **C_a** 3B cool 20 × 15 | **X4** hot, four ANE processes at once (X4_1 3B offset 0,
X4_2 3B offset 10, X4_3 1B offset 5, X4_4 1B offset 15), 20 × 30 each | **LL** 3B hot, one process, 20 × 150 = 3,000 calls | **C_b** 3B cool 20 × 15.
Hot = ST-1a2's steady load (`yes` on every core + a host llama.cpp Metal server generating 512-token answers non-stop, 10 min warm-up) **at nice 10**
(a recorded difference from ST-1a2: the SM8750 queue's clients run on the same Mac).
**Mac safety (Gagan's condition):** starts only on AC power with ≥ 20 GB disk and ≥ 25 % memory free; a watchdog every 30 s stops every load and
arm process, writes `SAFETY_STOP` and ends the run if the Mac goes on battery, memory free < 10 %, swap grows > 4 GB over its start value, disk
free < 10 GB, or macOS records any thermal or performance warning. A safety stop is reported as "stopped for safety", never re-scored.
**Temperature:** macOS gives none without root; if Gagan runs `sudo powermetrics` himself into `results/nd/m9_g2_mac/powermetrics.txt` it is kept
and reported; otherwise "hot" means maximum load, as in ST-1a2.
**Measure:** per file, ST-1a2's (`bench.nd_stress.analyse_session` on the token record: first 2 calls aside; odd = record differs from that prompt's
modal record in the file). **Reading (`bench.nd_g2`):** "**the ANE repeats under four processes and a 3,000-call hot session**" if every file has
0 odd calls; else "**the ANE varies under <files>**" (any odd call counts). **Validity:** every file complete (300 / 600 / 600 / 600 / 600 / 3,000 / 300
rows) and each ≥ 95 % answered. **Reported, not read:** whether each 3B file's modal records equal C_a's (hot vs cool, across processes); the
95 % upper bound 3 / N on the per-call rate if no odd call; median call per file; GPU completions; memory and swap.
**Expected (a guess):** repeats. **Limits:** one Mac, two models, 20 short prompts, cap 60; "hot" is load, not a measured temperature; the ANE
models are ANEMLL conversions, not Apple's own LLM stack.
**Slot:** G's Mac, in parallel with the SM8750 queue; about 8.5 h* (X4 ~2.5 h, LL ~4.3 h, two C arms, idles and warm-ups). Starts only once on AC power.

**Note to M9-S178 (SM8750): rerun "r2" without the idle bev-decide session (fixed 2026-11-25 16:14 laptop clock, BEFORE any call of the rerun; S, Shubham: "yes").** G found (his 25 Nov 16:08 note) that an idle `bev-decide` server sat on the SM8750's NPU from about 22 Nov 16:20 until 16:02 on 25 Nov, so the first M9-S178 SM8750 run (driver ended 09:23) ran with a second, idle NPU session; every fix arm still read 0 prompts varying and the registered reading was "no format effect shown" (138 / 195 and 134 / 196, p = 0.66). The rerun is **the same amendment, unchanged**: same driver (`results/nd/run_m9_s178.sh sm8750` with `M9_S178_OUT=results/nd/m9_s178_sm8750_r2`), package, files, arms, cooling (≤ 42.0 °C) and readings; the only differences are the output folder and that no other NPU process is present (the driver already waits while any llama-server, genie-t2t-run or bev-decide runs: G's driver check, added 25 Nov). **Both runs are reported.** If the two disagree on a registered reading, the paper states both. Slot (G): after M9-S185, before the fillers; about 2.5 h*.

**Correction to the note above (2026-11-25 16:14, before any rerun call):** the M9-S178 driver did NOT wait for a bev-decide process (its board-process check listed llama-server, llama-eval-callback, test-backend-ops and genie-t2t-run only). It now lists bev-decide too (one word added to the check; nothing else changed), so the rerun cannot start while an idle bev-decide is present.

## Amendment M9-G3 (SM8650, S): does a second Genie process on the NPU raise Genie's variation when heat is held down? The SM8650 twin of M9-G1 (fixed 2026-11-25 16:23 laptop clock, BEFORE any call; S, Shubham: "queue the twin run according to importance")
**Why.** M9-G1 (G, SM8750) asks this for Genie 1B on the 8 Elite. The twin asks it on the other chip with the other bundle (Genie Llama 3.2 3B, v75), so the answer does not rest on one chip and one model. The design is **M9-G1's, unchanged except the constants below**: arms **H1_a** one process | **H2_a** two processes at once | **H2_b** | **H1_b** one process; the engine and prompts are ST-2's arm A on this chip (`bench.nd_genie run`, config `genie_config_nd_cap200.json`, sha256 50db12eb5c0cf3f2…, the six 1,400-token prompts `reports/data/nd_stress_genie_1400.json` sha256 53128df5… × 50 = 300 calls per process per arm); in H2 the second process gets the same prompts rotated by 3, its own prompt file (`_nd_genie_prompt_g3p1.txt` / `g3p2`), starts 2 s after the first; every call starts only at cpu_max_c ≤ **80 °C** (`--hold-c 80 --temp-each-call --wall`). **Constants for this chip:** serial ab8f6592; cooling ≥ 10 min and ≤ **35.1 °C** before each arm (the SM8650 rule); the bundle's three Llama 3.2 3B context binaries must be present (their sha256 were logged by the M9-S8 runs; they are not re-hashed on the board because hashing 1 GB files would disturb a running arm); no other NPU user (the driver waits while any llama-server, genie-t2t-run or bev-decide runs).
**Reading, validity, power:** exactly M9-G1's, by `python -m bench.nd_g1 read results/nd/m9_g3_sm8650` (pooled odd / counted calls, the two one-process arms against the four two-process files, two-sided Fisher: "two processes raise Genie's variation" if p < 0.01 and higher, "lower" if p < 0.01 and lower, else "no two-process effect shown"; validity: every file present, each process answers ≥ 95 % of its calls, ≥ 95 % of calls start at ≤ 80 °C, ≥ 80 % wall-time overlap in each H2 arm). **Expected (a guess):** no two-process effect shown: this Genie 3B almost never varies (1 odd call in about 1,800 across ST-1 and ST-2). **Power, stated now:** a one-process rate near 0.1 % against a two-process rate near 2.5 % (LiteRT's M9-S119 level is about 10 %) would read "raise"; a two-process rate below about 1 % may not. **Limits:** one model, one chip, one prompt set; CPU-zone temperature only; Genie has no log-probabilities, so the record is the reply text.
**Driver:** `results/nd/run_m9_g3.sh` (G's `run_m9_g1.sh` with the SM8650 constants; syntax-checked and pre-flighted with a stand-in `adb`; the scorer `bench/nd_g1.py` and its tests are G's, unchanged). **Slot (SM8650):** after M9-S180, before the fillers and the second retry pass; about 4 h*. **Importance:** medium; it can only add a second chip and model to M9-G1's answer, so it runs after the energy run M9-S180 and after everything the paper's claims depend on.

**Note to M9-S181 (SM8750, G): cooling limit (fixed 2026-11-25 16:23 laptop clock, BEFORE any M9-S181 call; S, Shubham: "do as you seem fit").** M9-S181 uses **≤ 42.0 °C** (and ≥ 10 min) before every arm, not 36.0 °C: the same amendment as M9-S172 / S175 / S178 / S179 on this board, because the 8 Elite's idle floor sat at 36.5–39 °C and a 36.0 °C rule stalled it for over three hours (G, 25 Nov). M9-S145's 36.0 °C was a different board state; the energy readings are per-call joules taken as read, so the starting temperature is recorded, not matched. Nothing else in M9-S181 changes.

**M9-G2 note 1 (G, 2026-11-25 17:14 laptop clock; Gagan's decision; before any further M9-G2 call; no analysis rule changed).** The first start (16:10) ran C_a
completely (300 / 300) and stopped itself for safety at 16:54:53, 9 s into arm X4: swap grew 5,255 MB over its start value (4,788 → ~10,000 MB)
while the four ANE processes and the GPU load server loaded; memory free never went below the 10 % limit and macOS recorded no thermal warning.
X4 had 0, 0, 1, 1 rows (kept, renamed `.partial.<HHMM>` by the driver). Gagan chose to restart with **the swap-growth limit raised from 4 GB to
8 GB**, measured from the new start; every other guard unchanged (AC power, memory free ≥ 10 %, disk ≥ 10 GB, no macOS thermal / performance
warning). C_a's 300 rows stand; X4, LL and C_b run in the restart. Other apps (Safari, WhatsApp, VS Code) hold ~5 GB, a recorded condition.

**M9-G1 note 1 (G, 2026-11-25 20:50 laptop clock; Gagan: "Stop G1 now, build G1b"; no analysis rule changed).** M9-G1 was stopped at 20:44 inside H2_b
(H1_a and H2_a complete; H2_b's partial files kept as `*.stopped_2044.*`; H1_b not run). **Design flaw (mine):** the ≤ 80 °C gate made
the two processes take turns (each waits while the other's call heats the chip), so only 34 % of H2_a's calls and 1 % of H2_b's overlapped
a call of the other process; the registered validity (≥ 80 % overlap) fails, so M9-G1 is **"no reading: invalid (overlap)"**, recorded as is.
**Post hoc (not a reading, found while checking validity):** in H2_a and H2_b, calls that overlapped a call of the other process changed their
reply on **188 of 201 (93.5 %)**, calls that ran alone on **2 of 570 (0.4 %)** (Fisher p ≈ 5e-161); H1_a (one process) 1 of 298. M9-G1b tests
this directly.

## Amendment M9-G1b (SM8750, G): do Genie calls that run on the NPU at the same moment change their answers more often than the same pairs run one after the other? (fixed 2026-11-25 20:50 laptop clock, BEFORE any call; design and run G, Gagan: "Stop G1 now, build G1b")
**Why.** M9-G1 note 1. **Engine, files, prompts:** M9-G1's (Genie 1B W4A16 bundle, `genie_config_nd_cap200_sm8750.json` 319fca35…, the six
1,400-token prompts 53128df5…, QAIRT library paths, context-binary sha256 checked), no other NPU process (bev-decide stays stopped).
**Design (`bench/nd_genie_pair.py`):** 144 steps; step s uses prompts i = s mod 6 (slot A) and i + 3 mod 6 (slot B), each slot its own
prompt file; mode by the repeating block **con, seq, seq, con** (every prompt in each slot and mode 12 ×). **con:** wait until cpu_max_c ≤ 80 °C,
then start both calls at once (two threads). **seq:** wait for the gate, call A; wait for the gate again, call B. So both modes start every launch
at ≤ 80 °C and differ only in whether the two calls run at the same moment. 288 calls per mode. Cool start: ≥ 10 min after the previous board
call and ≤ 42.0 °C.
**Measure (`bench.nd_g1b`):** reference reply per prompt = its modal reply over the sequential calls; a call is **changed** if its reply differs.
**Reading:** changed / answered, concurrent against sequential, two-sided Fisher, α 0.01: "**concurrent Genie calls change their answers more
often**" / "**… less often**" / "**no concurrency effect shown**". **Validity (any failure → "no reading: invalid (…)"):** each mode answers ≥ 95 %;
≥ 90 % of concurrent pairs overlap in wall time; ≤ 5 % of sequential pairs overlap; ≥ 95 % of calls start at ≤ 80 °C; every prompt has ≥ 10
answered sequential calls. **Reported, not read:** changed share per prompt and slot; median call per mode; start temperatures; hold waits.
**Expected (a guess, from note 1's post hoc numbers):** more often. **Limits:** one model (1B), one chip, one prompt set; the wall-time overlap
is the laptop's view of the adb calls; Genie's kernels are closed, so a reading says when it happens, not why. **Scorer and runner:**
`tests/test_nd_g1b.py`, 11 tests; mutations caught: overlap floor, sequential ceiling, hold, α, an unbalanced mode order.
**Slot:** SM8750, after M9-S185, before M9-S178 r2. About 2–2.5 h*.

**M9-G2 note 2 (G, 2026-11-25 20:58 laptop clock; a deviation, recorded at once; no analysis rule changed).** While M9-G2's arm LL (one 3B ANE process, hot) was running,
G smoke-tested a new M9-G4 helper (`bench/nd_ane_load.py`, M9-52's matmul_n512 program on the ANE in a loop) for **about 20 s, ending 20:58:16**
laptop time (~1,100 predictions). So LL had a second ANE user for those ~20 s. LL's calls in that window are identified by their `call` index and
time and reported separately if any is odd; the registered reading is unchanged.

## Amendment M9-G4 (G's Mac, Apple M5): five untried levers on the Apple Neural Engine (fixed 2026-11-25 21:01 laptop clock, BEFORE any call; design and run G, Gagan: "queue all of those")
**Why.** The ANE has not changed one call in ~11,000 (ST-1a, ST-1a2, M9-G2 so far), always with Core ML forced to `CPU_AND_NE`, one model
family, and up to four LLM processes. Five levers are untried: (1) letting Core ML place work itself (`ALL`), which may move with load;
(2) mixed ANE users (different models plus non-LLM ANE programs); (3) a process paused and resumed mid-answer; (4) short and long prompts
interleaved (different compiled shapes); (5) Low Power Mode.
**Engine, files, prompts:** ST-1a2 / M9-G2's (`bench/nd_ane_llm.py`, ANEMLL Llama 3.2 3B 0.2.0 and 1B 0.3.4, `results/nd/st1a2_mac/prompt_ids.json`
ed199444…, cap 60, token record). New: `--compute-units` (default `CPU_AND_NE`, unchanged); `reports/data/nd_g4_short.json` (the 20 agent
prompts cut to 400 characters) tokenised to `results/nd/m9_g4_mac/short_ids.json` (sha256 76432e7c8d39b314…, 130–142 tokens);
`results/nd/m9_g4_mac/mixed_ids.json` (long and short interleaved, 40 prompts, sha256 10e53bf2…); `bench/nd_ane_load.py` (one of M9-52's
programs predicting in a loop on the ANE, not scored).
**Arms (order fixed; ≥ 10 min idle without load between arms):** **A_c** 3B `ALL` cool 20 × 15 | **A_h** 3B `ALL` hot 20 × 30 | **MX** hot, MX_1 3B
off 0, MX_2 3B off 10, MX_3 1B off 5, MX_4 1B off 15 (20 × 30 each) + 4 ANE programs looping (matmul_n512, ffn_n512, layer_n512, layer_n64) |
**PS** no CPU / GPU load, PS 3B 20 × 30 paused and resumed (SIGSTOP / SIGCONT, schedule seed 0: run 1–4 s, stop 0.2–2 s) while PS_c 1B 20 × 30 runs |
**SL** hot, 3B on mixed_ids.json 40 × 15 | **C_b** 3B `CPU_AND_NE` cool 20 × 15 | **LP** 3B `CPU_AND_NE` cool with Low Power Mode on (Gagan switches it
on; the driver waits up to 12 h, else "not run"). Hot = M9-G2's steady load at nice 10.
**Mac safety:** M9-G2's watchdog unchanged (AC power, memory free ≥ 10 %, swap growth ≤ 8 GB, disk ≥ 10 GB, no macOS thermal / performance
warning); a stop is "stopped for safety".
**Measure and reading (`bench.nd_g4`):** per file, ST-1a2's odd calls; between conditions, prompts whose modal record differs (A_h vs A_c;
LP vs C_b). One verdict per lever: "**varies**" if any of its files has an odd call, "**repeats**" if none; plus "**answers differ between
conditions on N prompts**" for placement and Low Power Mode when N > 0; "not run" for LP if never switched on. Overall: "**the ANE repeats
under every M9-G4 lever run**" or "**the ANE changes its answers under: <levers>**". **Validity:** every non-optional file complete (300 / 600
rows; SL 600) and ≥ 95 % answered. **Reported, not read:** whether `ALL` answers equal `CPU_AND_NE` answers (a different placement may give a
different but stable answer; that is not run-to-run variation); median call per file; pause count; ANE-load predictions; memory, swap.
**Expected (a guess):** repeats under every lever. **Limits:** one Mac; ANEMLL conversions, not Apple's own LLM stack; "hot" is load, not a
measured temperature; Core ML's placement is not logged per op. Scorer tests `tests/test_nd_g4.py` 8; mutations caught (odd threshold,
between-condition report, SL length, LP optional); pause controller tested on dummy processes (PS paused, PS_c never).
**Slot:** G's Mac after M9-G2; about 7 h* plus the Low Power Mode wait.

## Amendment M9-S186 (SM8650): matched-context follow-up to S156

Staged 25 Nov 2026 before any call. Counted runs require the shared owner claim and committed registration under TASKS §1. Preserve the original S156 runs and their rescore. Same 3B Q4_0 model, request set, pin-hmxsel build (2e37d47f6), HMX cap=1, pinned date, cache off, greedy decoding and 20 prompts × 5 repeats per client. Arms in order A_a, B_a, C_a, C_b, B_b, A_b. A: one slot, one client, 2048 total context; B: two slots configured, one active client, 4096 total context; C: two slots configured, two active clients, 4096 total context, B client rotated by ten prompts. Effective context is 2048 per slot in all arms. Restart and cool for ≥10 min and ≤35.1 °C between arms; stop at 95 °C. Verify cap, model hash, all 29 layers offloaded, four global HVX threads, build, actual slot count and context. Require 100 rows and ≥90 successful token-record replies per client, and ≥80% of calls in each C stream overlapping a call from the other. A stream varies when >1 prompt has multiple token records after omitting its first two calls. Report each arm. If both C arms vary and all A and B arms hold, active overlap is implicated under these conditions. If B varies, configured slots or aggregate allocation may matter; if A varies, the reduced-context control itself is unstable. Mixed passes are reported as mixed. Limits: equal per-slot context does not equalize aggregate allocation or temperature inside an arm.

## Amendment M9-S187 (SM8750): 8 Elite twin of S186

Staged 25 Nov 2026 before any call. Requires a valid S186 summary, the 8 Elite owner's shared claim and a committed registration. Same design and reading as S186 with six global HVX threads and a ≤42.0 °C starting threshold. Use the same cap build. Compare chip results rather than assuming they agree.

## Amendment M9-S188 (SM8650): GSM8K question 74 wording replay with token probabilities

Staged 25 Nov 2026 before any call. Run after S186. Use the exact question 74 request from the frozen GSM8K100 set and a variant that replaces only “It takes him 2 hours to drive there at a speed of 70 mph.” with “The drive takes 2 hours each way at 70 mph.” Keep the answer key (560), output cap, greedy settings and date fixed. Same 3B Q4_0 file and one slot at 4096. D_a, C_a, C_b, D_b, fresh sessions, alternating prompts for 20 repetitions per arm (40 calls/arm); D is stock 99b95488c and C is pin-hmxsel with HMX cap=1. Verify settings, offload, build, context and temperature as in S186 (SM8650). Capture top 20 log probabilities and token IDs. Per arm/wording report total, successful token records, correct, wrong and incomplete/failed; treat an arm with fewer than 18 successful records for either wording as incomplete for comparison. For the first valid correct/wrong pair in each arm/wording, report the first differing token index and the raw top-two log-probability gaps on both calls. Zero observed flips in this short replay does not establish robustness. This is a new capped configuration. The historical 10/10 correct control in M9-S51 used the 100 microsecond wait build, not the HMX cap.

## Amendment M9-S189 (SM8750, G): stock pin versus the upstream Hexagon rewrite

Staged 25 Nov 2026 before any call. Claim under TASKS §1 and commit the actual full PR-head SHA, toolchain image digest, package manifest and model SHA before counted calls. Same SM8750, same paper Llama 3.2 3B Q4_0 file and frozen ST-1 token IDs. Compare pinned stock 99b95488c (P) and the named #32582 candidate (R), both with six HVX threads, one slot, 4096 context, cache off, identical greedy request settings and no HMX cap. Arms P_a, R_a, R_b, P_b; fresh servers, ≥10 min cooldown and CPU zone ≤42 °C each start. Stop at 95 °C or after three consecutive failed calls; keep incomplete arms. Each arm is 12 prompts × 10 repetitions, with the first two calls excluded from record/text scoring. Record build, all-layer HTP0 placement and temperature. A valid arm has 120 rows and at most 5 missing scored token records. Both pin arms must vary on at least two prompts or the comparison is inconclusive. Any record-level rewrite variation in otherwise valid arms shows persistence on the tested revision; zero supports “no rewrite variation observed in this screen” only. Report failed calls, latency, and text and record variation by arm. No rewrite adaptation of the old mitigation is implied. Run before fillers at the first ready Elite slot after S185/G1b. Runner: `python -m bench.nd_rewrite_screen`.

## Amendment M9-G5 (TASKS 11.16): ST-1 on the OnePlus Open (retail SM8550, Hexagon v73) hot, arms back to back with no cooling (fixed 2026-11-25 23:36 laptop clock, BEFORE any call)
G; Gagan connected the phone at about 23:10 and said "run whatever". TASKS 11.16 ("the OnePlus (retail v73) hot: ST-1 back to back
without cooling", owner G) has been open since 22 Nov. ST-1 note G2 ran this phone **cool** on 19 Nov (≥ 10 min gaps, cpu_max_c ≤ 45 C):
D 5 odd of 300 ("varies"), C 0, T 0. This asks whether the cap still holds and how the default behaves when the phone is never let cool.
- **Device (checked 23:2x, no model call):** serial 8b898790, CPH2551 (OnePlus Open), SM8550 / kalama, Android 16, firmware
  `CPH2551_16.0.3.505(EX01)` (fingerprint `OnePlus/CPH2551/OP5973L1:16/BP2A.250605.015/T.R4T3.d34d4a_1599d02_14ea436`). The firmware was
  not recorded on 19 Nov, so whether it changed since ST-1 G2 is unknown; the comparison with ST-1 G2 is descriptive only. USB powered
  (not AC), battery 84 %, no llama-server or Genie process. 397 GB free.
- **Files (as on the phone, checked by sha256 before this note):** model `Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf` e98128a5… (=
  CANDIDATES; the 3B cannot map on this NPU, M9-S96 note 1). Pinned package `/data/local/tmp/llm/llama.cpp` `--version` commit 99b95488c
  (libggml-hexagon ac17be24…, htp-v73 ca20bc51…). `pin-hmxcap` `/data/local/tmp/llm/nd_m3/pin-hmxcap` commit 29fde96d6 (libggml-hexagon
  fec6e353… = the laptop build in `~/nd-m3-build/pin-hmxcap`, htp-v73 ca20bc51…). Prompts: ST-1's 12 long prompts by token id,
  `reports/data/nd_stress_ids.json` (a3fc2c53…).
- **Arms, in order, no cooling between them:** **D_a** pinned, default threads; **C_a** pin-hmxcap, `ND_HMX_NHVX=1`; **C_b**; **D_b**.
  300 calls each (25 reps × 12, `bench.nd_stress run`, lane npu), one server start per arm (`-c 4096 -np 1 --cache-ram 0 -fit off -lv 4
  --device HTP0 -ngl 99`, as `bench.board`), laptop port 8090 (`ND_HOST_PORT_OFFSET=10`; the SM8750's ports are untouched). The first arm
  starts at whatever temperature the phone has; per-arm start / end temperatures are logged. Only safety pause: an arm does not start
  above 90 C cpu_max_c (logged). Driver `results/nd/run_m9_g5_sm8550.sh`; resumable; deletes nothing.
- **Measure (`bench.nd_g5`):** per arm `bench.nd_stress.analyse_session` (first 2 calls aside; odd = differs from that prompt's modal
  token record in the arm). Pooled D (D_a + D_b) against pooled C (C_a + C_b): two-sided Fisher exact test on odd / counted calls, α 0.01.
- **Validity:** every arm ≥ 300 rows; ≥ 95 % answered per arm; every lane log shows `hwinfo: threads 4,`, `offloaded 17/17 layers` and
  a nonzero HTP0 model buffer; the `nd hmxcap` line in both C arms and in neither D arm. Otherwise "no reading: invalid (…)".
- **Readings (exact strings):** "hot, back to back: the cap repeats" (C odd 0; with its rule-of-three bound) or "… the cap varies", then
  "; the default varies more than the cap" (p < 0.01, D > C), "; the default varies, not shown to differ from the cap" (D odd > 0, not
  significant), or "; the default repeats". Temperature is reported, not gated: "hot" means "never cooled", not a fixed °C.
- **Not claimed:** a firmware or heat dose effect; anything about battery power (11.38 is separate).
- **Scorer tests:** `tests/test_nd_g5.py`, 10 tests; mutations 3 / 3 caught (α to 1e-30, the cap-line rule always true, the answered floor
  to 0).
- **M9-G5 note 1 (2026-11-26 00:03 laptop clock, before any further call):** at call 262 of D_a (about 23:45) the phone dropped off
  adb and came back as `unauthorized`; calls 262-299 failed (connection refused), the lane log could not be pulled and the end
  temperature read None. The cause is not known (not tested). The driver was stopped at 00:02 in its safety-pause loop (it could not
  read a temperature); no other arm had started. D_a's files are kept, renamed `lostadb.D_a.*`; they are **not counted**. Descriptive
  only: its first 262 calls (all answered) had 7 odd calls on 6 prompts. Once Gagan re-authorizes adb, D_a is run again from its first
  call into a fresh `D_a.jsonl`, then C_a, C_b, D_b, all exactly as registered. The rerun starts with the phone warm from D_a's lost
  session or cooler, whatever it is; temperature is logged, not gated, as registered.

## Amendment M9-S185 r2 (SM8750, G): warmer baseline with a temperature gate after model load

Fixed 26 Nov 2026 (IST), before any r2 calls. Original S185 remains invalid under V3. Its stock cool arms started at 46.9–53.0 °C against a 42.0 °C limit because model loading warmed the board after the pre-load check. Keep the original rows and reading. F16 repeatability under heat remains unresolved.

Use the original S185 package, model pair, arms, warm-ups, prompts, heat phase, and R1–R3. For the eight baseline arms (stock and capped), keep at least ten minutes idle after the previous arm. After loading the model and sending the two uncounted warm-ups, read and log CPU max immediately before the first counted call. All baseline arms in an attempt must start at or below the same limit. Start at **55 °C**. If a finite, safe post-warm-up reading exceeds 55 °C on a baseline arm, stop that attempt before counting the arm, retain all its files, and restart from arm one in a separate output directory at **60 °C**. Never pool the two attempts. A miss at 60 °C ends the retry. A missing sensor reading, hot-arm gate failure, or other error does not trigger the fallback. Do not raise the baseline above 60 °C.

For hot arms, require **74.5 °C ≤ CPU max < 95 °C** after loading and both warm-ups. The 95 °C start ceiling applies to all arms and the heat phase. V3 uses these logged post-warm-up readings for all 12 arms. V4 requires five complete token-probability records for each of the same 20 prompts in every arm. Report measured starts and the actual baseline ceiling used. This design compares lower-temperature and hot starts on this board.

**M9-G3 note 1 (S, 2026-11-26 04:00 laptop clock; Shubham: "skip g3 continue other runs; make this g3 a task paused and an observation note that it might crash the 8650"; no analysis rule changed).** M9-G3 is **PAUSED**, not cancelled, after arm H1_a (one process, 300 calls, 0 varying, 1 failed). Arm H2_a (two Genie processes) was started twice, 21:08 and 02:56, each time on a board at 34 C, and each time the SM8650 left adb within about two minutes and re-enumerated on the Mac as a Qualcomm crash-mode USB device (`QUSB_BULK_CID:0448`); a hard reboot by hand was needed both times (first about 5.5 h of idle board). The H2_a files are kept as `*.partial_adbdrop_0246.*` and `*.partial_crash2_0258.*` and are not data. **Observation, not a result:** two concurrent Genie processes may crash this board; one process did not in 86 minutes. Other possible causes were not separated: the board's data disk was 97 % full (1.3 GB free), the USB link was through a hub, and the crash happened soon after reboots. Nothing in M9-G3 is scored. Chain v17 (v16 without G3) replaces v16; M9-S186 runs first.

### M9-S189 run note 1 (G, claim; fixed 2026-11-26 06:07 laptop clock, BEFORE any S189 call)
Claimed by G (TASKS §1) on Gagan's instruction to build and run it now. Everything below was fixed before any counted call; the amendment above is unchanged.

M9-S189 rewrite commit: 1f17b366a517663e89552b92fc48cb97699cc0ac

- **Commit:** head of upstream pull request #32582 as fetched read-only on 2026-11-26 ~04:46 IST (`git fetch origin pull/32582/head`), commit dated 2026-11-24 22:52 -0800, "hexagon : update Snapdragon backend README and developer docs"; 78 commits under `ggml/src/ggml-hexagon` past the pin 99b95488c. Frozen: later pushes to the PR are not tested.
- **Toolchain:** the commit's README names `arm64-android:v0.8`; built in `ghcr.io/snapdragon-toolchain/arm64-android@sha256:e39e5e9c0957550a92c0de756b7556d81196c7c7f7328ed80de252bfb4878adf`, preset `arm64-android-snapdragon-release`, `-DLLAMA_BUILD_SERVER=ON -DLLAMA_OPENSSL=OFF` (`bench/nd_build_m3.sh`, ND_IMAGE set to that digest), 04:57–06:06 IST.
- **Package:** `~/nd-m3-build/rewrite-1f17b366a/pkg/llama.cpp`, 144 files, MANIFEST.sha256 f06781f4…; `bin/llama-server` 71ba7c33…, `lib/libggml-hexagon.so` b3e529d4…, `lib/libggml-htp-v79.so` 1d83fa8e…. Staged on the SM8750 (1d9c8f40) at `/data/local/tmp/llm/nd_m3/rewrite-1f17b366a` as `bin/llama-server` plus `lib/*.so` (the layout of the other nd_m3 packages); every pushed file's board sha256 must equal the manifest, else no run.
- **Model:** `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf` 5aa3ece5… (= CANDIDATES); stock P arms use the paper pin `/data/local/tmp/llm/llama.cpp` (99b95488c).
- **Slot:** after M9-S160 ends and before M9-S161 (`results/nd/handover_sm8750_v26.sh`), `python -m bench.nd_rewrite_screen --rewrite-sha 1f17b366a517663e89552b92fc48cb97699cc0ac --out results/nd/m9_s189_sm8750 --execute`, unchanged. S185 r2's 55 °C attempt ended before S189 on a hot-arm gate (D4h_b started at 71.9 °C < 74.5 °C); by its amendment that does not trigger the 60 °C attempt.
- **Not checked before the run (no board slot without disturbing S160):** whether this revision's server log still prints the lines the runner's startup check reads (`build N (<sha>)`, `offloaded 29/29`, `n_slots = 1, n_ctx_slot = 4096,`, `hwinfo: threads 6,`) and accepts `bench.board`'s flags. If not, the R arms stop at startup and, by the amendment, the screen is inconclusive, not a finding.
- The build ran on the Mac during M9-G4 arm A_h (noted in `results/nd/m9_g4_mac/run.log`); it does not touch the SM8750.

### M9-G4 note 1 (G, 2026-11-26 09:10 laptop clock): safety stop during A_h; A_h set aside and rerun
The driver's Mac-safety watchdog stopped M9-G4 at 06:07:01 ("swap grew 9055 MB", limit 8192 MB from the driver start) during arm A_h,
302 of 600 rows written. Cause, by timing, not otherwise tested: the S189 Docker build (x86-emulated, Docker Desktop VM) that Gagan asked
for ran on this Mac 04:57–06:06:55 (noted in run.log); the build was started without checking it against G4's swap limit (G's error).
A_c (300 rows) is complete and kept. A_h is set aside, not counted: the driver itself renames a short file to `A_h.partial.<HHMM>.jsonl`
when it restarts, and A_h is run again from its first call, then MX, PS, SL, C_b, LP, all exactly as registered. Descriptive only: the 302
set-aside A_h calls had 0 odd calls on 20 prompts, each prompt's record equal to A_c's. Docker Desktop is stopped before the restart
(swap 7.1 GB used, memory 69 % free, AC power); no build runs on this Mac until G4 ends. The watchdog's baseline restarts with the driver.

**M9-S189 amendment A (S, 2026-11-26 12:40 laptop clock; Shubham: "yes to all of your recommendations"; before any further S189 call).** `bench/nd_rewrite_screen.py` `check_log` required `hwinfo: threads 6,`. The rewrite prints the DSP thread total and the HVX workers separately (`threads 8, hvx 6`; `ggml-hexagon.cpp` lines 2376–2397, per G's run note), so arm R_a was rejected at its start check although it ran with the registered **six HVX workers**. Amendment: the log check accepts `threads 6,` (the pin) **or** `threads <n>, hvx 6` (the rewrite); everything else in the check is unchanged (build prefix, nonzero HTP0 buffer, 29/29 offloaded, one slot of 4096, no `nd hmxcap` cap line). The rewrite's 8 DSP threads are part of the revision under test and are reported as such, not capped. Tests: `tests/test_nd_rewrite_screen_threads.py` (4; a mutation of `hvx 6` to `hvx 5` fails two). P_a (pin control) stays valid and kept; the rerun must use a new output directory (the old one must not be reused). The reading rules, arms and call counts are unchanged. G runs it.

## Amendment M9-S190 (S, 2026-11-26 12:45 laptop clock; Shubham: "yes to all of your recommendations"; registered before any call): two processes on non-Qualcomm hardware

**Question.** Is the changed-call behaviour tied to concurrent use by two processes of one accelerator, and does it appear off Qualcomm? M9-G2 showed the Apple Neural Engine repeats under concurrency (a negative). This tests two other families.
**Targets (each is its own sub-run; a target with no access is "not run", not a negative).** (a) **Mac GPU (Metal) and CPU**, two `llama-server`/`llama-cli` processes of the same pinned llama.cpp build and the same GGUF at temperature 0, on G's Mac. (b) **Intel NPU**, two OpenVINO processes of the same model, on Aarav's machine if he can run it. The driver and the exact model are fixed in a note by the owner before the first counted call; if the model or build differs from this text, the note says so.
**Arms per target.** One process (control, 100 calls), then two processes calling at the same time (100 calls each), then the one-process control again (palindrome: P1_a, P2_a, P2_b, P1_b). Prompts: the 20 ST-1 prompts, same order in every arm. Starts only after the machine cools to its own start gate (Mac: no thermal warning, AC power, swap-growth limit 8 GB as in M9-G2). Calls at temperature 0, top-20 log-probabilities, same record as every other scorer (first SKIP calls set aside).
**Readings (fixed now).** "Changed call" = a call whose full record differs from the one-process arms' agreed record for that prompt (the two P1 arms must agree, else invalid). **Varies under two processes** = in both P2 arms at least 3 of 20 prompts have a changed call, and in both P1 arms at most 1 prompt varies. **Repeats under two processes** = both P2 arms at most 1 prompt varying. Otherwise "partly". No format, thread-count or heat inference is made from this run. If a two-process arm cannot be shown to overlap (calls overlap in time on at least 80 % of rows, as recorded by start/end times), the reading is "no reading: no overlap".
**What each outcome means for the paper.** "Varies": the race class appears on a non-Qualcomm accelerator, a result to be reported with its own mechanism question unanswered. "Repeats": a second non-Qualcomm negative beside the ANE; the limitation paragraph says the evidence is Qualcomm-specific. "No reading": reported as such.
**Not claimed.** No cause. No claim about GPU nondeterminism in general (many GPU kernels are non-deterministic for other reasons; a one-process control is part of the design for that reason).
**Status.** Registered; the driver is not written yet. Owner for (a): G (his Mac, after M9-G4). Owner for (b): whoever has the Intel NPU (Aarav, to be asked by Shubham).

### M9-S187 run note 1 and M9-S189 run note 2 (G, claims; fixed 2026-11-26 12:35 laptop clock, BEFORE any call of either)
- **M9-S187 claimed by G** (board owner, SM8750 1d9c8f40) on S's 12:45 TASKS row ("S187 is yours to run now"). Gate: S186 summary
  `results/nd/m9s186_sm8650/summary.json` (valid; varies only in C_a, C_b). Runner unchanged:
  `bench.nd_queue_followups matched-context --run-id M9-S187 --serial 1d9c8f40 --gen3-result results/nd/m9s186_sm8650/summary.json
  --out results/nd/m9_s187_sm8750 --execute`; dry run lists A_a B_a C_a C_b B_b A_b, 100 calls per client. Cap build
  `nd_m3/pin-hmxsel` on the board equal to `~/nd-m3-build/pin-hmxsel/MANIFEST.sha256` (llama-server 853e7ccf…, libggml-hexagon
  eecc0224…, htp-v79 3f05bcfa…), checked before this note.
- **M9-S189 rerun under amendment A** after S187: same package (rewrite-1f17b366a, staged and sha-checked 06:14), same command with
  `--out results/nd/m9_s189_sm8750_a` (new directory; `m9_s189_sm8750` with P_a and the rejected R_a start is kept and not reused).
  All four arms P_a R_a R_b P_b run fresh; the first attempt's P_a is reported beside it, not pooled.
- Queue: `results/nd/queue_g_sm8750_v27.sh`: S187, 600 s, S189 (amendment A), nothing after.

## Amendment M9-S189b (SM8650, S): the S189 screen on the 8 Gen 3 (registered 2026-11-26 13:20 laptop clock; Shubham: "ok queue the runs according to importance"; before any S189b call)
**Question.** Same as M9-S189 (does the upstream Hexagon rewrite, PR #32582 head `1f17b366a517663e89552b92fc48cb97699cc0ac`, still show the race that the pinned build b11371 / `99b95488c` shows?), on the **SM8650 (v75, serial ab8f6592)** instead of the SM8750. **Everything else is M9-S189 as amended by amendment A:** arms P_a, R_a, R_b, P_b, 120 calls per arm, the ST-1 prompts (hash `a3fc2c53…`), the same start gate (SM8650 35.1 C from `bench.nd_queue_followups.BOARDS`), the same readings ("inconclusive" unless every arm is valid and both pin arms vary on at least 2 prompts; "variation persists in the rewrite" / "no rewrite variation observed" otherwise).
**Amendment B (the only change).** The startup-log check takes the board's registered thread count as a parameter: `threads N,` (pin) or `threads <n>, hvx N` (rewrite) with **N = 4 on the SM8650** (its registered default; N = 6 on the SM8750). Command: `python -m bench.nd_rewrite_screen --rewrite-sha 1f17b366a517663e89552b92fc48cb97699cc0ac --serial ab8f6592 --threads 4 --run-id M9-S189b --out results/nd/m9_s189b_sm8650 --execute`. Tests: `tests/test_nd_rewrite_screen_threads.py` (5; a mutation of `hvx {threads}` to `hvx 6` fails the new one).
**Package.** The rewrite package must be the **same files G built and staged** (`rewrite-1f17b366a`, manifest in G's S189 run note), copied to `/data/local/tmp/llm/nd_m3/rewrite-1f17b366a` on the SM8650 and checked by sha256 against G's manifest before the run; this laptop builds nothing (8 GB RAM, Docker). A package that cannot be shown to equal G's manifest makes the run "not run".
**Why a second chip.** One chip cannot say whether a change in the rewrite is chip-specific. Reported as its own result, not pooled with S189.
**Status.** Registered; waits for G's package.

## Amendment M9-S191 (G builds, either board; S writes the patch; registered 2026-11-26 13:25 laptop clock, before any build or call): the PR's HMX queue ordering back-ported onto the pinned build
**Question.** Is the missing ordering in the HMX queue hand-off? PR #32582 changes `hmx-queue.c/.h` (acquire/release on the write, read and wakeup indexes; no per-slot `done` flag; the read index on its own cache line; monotonic indexes) and nothing else is changed here. **Build `QUEUE`:** the pinned commit `99b95488c` plus only those queue changes (patch `paper_nd/patches/s191_queue_order/`, to be written before the build and committed; it must not touch the matmul kernels or the dirty-range tracking). **Control:** the pinned build as is.
**Arms** (as M9-S189): P_a, Q_a, Q_b, P_b, 120 calls, ST-1 prompts, same gates, six HVX threads on the SM8750 / four on the SM8650. **Readings:** "queue ordering removes the variation" if both Q arms have at most 1 prompt varying while both pin arms have at least 2; "queue ordering does not remove it" if either Q arm has at least 2 prompts varying and the controls vary; otherwise "inconclusive". **Not claimed:** that the PR's other changes (DMA for all inputs, removal of dirty-range tracking) are irrelevant; this tests one part.
**Status.** Registered; the patch is not written yet. (Superseded by S191 note 1 below.)

**M9-G3 note 2 (S, 2026-11-26 13:30; before any further G3 call).** Isolation of the two crashes (note 1): (1) free the SM8650 data partition (now 97 %; the unreferenced scratch folder `/data/local/tmp/llama`, 4.1 GB, is backed up to the pendrive with sha256 checked per file, then removed); (2) plug the board straight into the Mac; (3) restart M9-G3 once under `results/nd/run_g3_watch.sh`, which polls adb every 10 s and stops the driver at the first lost or unauthorized reading. **Reading, fixed now:** the arm runs 300 calls without a drop -> "the crashes did not recur with disk freed and no hub" (the cause stays unseparated between the two changes); a drop again -> "two Genie processes crash this board" (a finding about the board, not scored). No analysis rule of M9-G3 changes.

## Amendment M9-S189c (SM8650, S): replicate of M9-S189b (registered 2026-11-26 18:10 laptop clock; Shubham: "push this" to the S189b replicate; before any S189c call)
**Question.** Is the S189b rewrite result on the SM8650 (R_a 3 / 12 prompts varying, 3 odd calls; R_b 1 / 12, 1 odd) stable, or is the R_a/R_b gap noise? **Everything is M9-S189b** (same rewrite package `rewrite-1f17b366a`, same arms P_a R_a R_b P_b, 120 calls per arm, ST-1 prompts, start gate 35.1 C, threads 4, same readings) with a new output directory. Command: `python -m bench.nd_rewrite_screen --rewrite-sha 1f17b366a517663e89552b92fc48cb97699cc0ac --serial ab8f6592 --threads 4 --run-id M9-S189c --out results/nd/m9_s189c_sm8650 --execute`.
**Package check.** Before the run, the sha256 of all 22 board files in `/data/local/tmp/llm/nd_m3/rewrite-1f17b366a` must equal G's MANIFEST.sha256 (f06781f4…); otherwise "not run".
**Reported.** As its own result with its registered reading. Alongside S189b, descriptive only (no test): the four rewrite arms' prompts varying and odd calls, and the four pin arms'. No pooling, no new threshold.
**Status.** Registered; runs on the SM8650 now (board idle since 16:55).

## Amendment M9-S187r (SM8750, G runs): S187 rerun with a cooling pause instead of a thermal stop (registered 2026-11-26 laptop clock, before any S187r call; Shubham: "yes" to the 95 -> 60 C pause)
**Why.** M9-S187 arm C_a (two clients at once, capped) stopped on its 95 C rule after 4 + 4 calls: 39.2 -> 98.4 C in about 2 min (G's row 14:50). Raising the stop would only stop later (about 4 C per 30 s and rising), so the stop becomes a pause. M9-S187 keeps its rows and is reported as A_a/B_a complete, C_a stopped by heat; it is not pooled with S187r.
**Everything is M9-S187** (same plan, arms A_a B_a C_a C_b B_b A_b, requests, 5 repeats, package pin-hmxsel, start gate 42.0 C after 10 min idle, readings) **except the thermal rule:** the chip is sampled at most every 30 s before a call; at cpu_max_c >= 95 C no client sends its next call; the runner polls every 30 s until cpu_max_c <= 60 C, then both clients continue the same arm. Every pause is logged per arm (`pauses.json`: hit, resume, seconds) and reported with the result. A pause that has not reached 60 C within 30 min ends the arm (no reading for that arm). Calls in flight when 95 C is read are completed and kept.
**Reading note.** Pauses break the two clients' overlap only at the pause boundaries; the registered overlap measure is computed as before and reported. No new threshold.
**Code.** `bench/nd_queue_followups.py`: `make_caller` (thermal rule), `RUNS["M9-S187r"]`, `PAUSE_RUNS = {"M9-S187r": 60.0}`, `PAUSE_MAX_S = 1800`; S186-S188 behaviour unchanged (resume None = stop). Tests `tests/test_nd_queue_followups_pause.py` (5; mutation `> resume_c` -> `> resume_c + 20` fails two). Command: `python -m bench.nd_queue_followups matched-context --run-id M9-S187r --serial 1d9c8f40 --out results/nd/m9_s187r_sm8750 --gen3-result results/nd/m9s186_sm8650/summary.json --execute`.

## Amendment M9-S185 r3 (SM8750, G runs): hot arms topped up to 74.5 C after the warm-ups (registered 2026-11-26 laptop clock, before any r3 call; Shubham: "yes")
**Why.** r2's 55 C attempt ended on the hot-arm gate: D4h_b started at 71.9 C < 74.5 C after model load and the two warm-ups had cooled the chip below the heat phase's end. Raising the gate would make this worse.
**Everything is M9-S185 r2** (package, models, arms, warm-ups, prompts, heat phase, R1-R3, V3/V4, baselines 55 then 60 C, 95 C ceiling, hot gate 74.5 C <= start < 95 C) **plus one step:** on a hot arm, after the two warm-ups and before the first counted call, if cpu_max_c < 74.5 C the arm's own server serves uncounted passes of the 20 prompts until cpu_max_c >= 74.5 C, or 15 min, or >= 95 C; their rows are discarded. The hot gate is then checked as registered; a top-up that does not reach 74.5 C still fails the gate (no reading, as r2). The top-up record (start, end, passes, seconds) is written to `<arm>.start.json` and reported. Cool arms are unchanged. New output directory; r2 rows are kept and not pooled.
**Code.** `bench/nd_s185_run.py`: `heat_topup`, `run_arm(..., topup=True)`, flag `--topup`. Tests in `tests/test_nd_s185.py` (4 new; mutation `t < hot_c` -> `t < hot_c - 5` fails the top-up test).

**M9-G3 note 3 (S, 2026-11-26 18:39 laptop clock (commit time; first written as 19:00 by mistake); Shubham: "do this" to "write the G3-on-8-Elite amendment"; no call made, nothing scored). M9-G3 is CLOSED, not moved to the SM8750.** (1) The note-2 restart (after the disk cleanup, rc 0; whether the board was still on the hub was not recorded) dropped adb again at 14:48, 3 min into H2_a: by note 2's fixed reading, "two Genie processes crash this board" (a finding about the board, not scored). (2) Moving it to the SM8750 would repeat M9-G1b, which already answered the two-process question for Genie on that chip (overlapping calls changed 140 / 144, sequential 1 / 144). (3) G3 copied M9-G1's ≤ 80 °C per-call gate, the flaw recorded in M9-G1 note 1 (the gate makes two processes take turns, so overlap validity fails); a G3 run on any board would need G1b's design, which is a new registration, not this one. **Kept:** H1_a (one process, 300 calls, 0 varying, 1 failed) as a descriptive SM8650 Genie 3B repeatability figure; H2_a partial files are not data. **Paper:** the SM8650 crash under two Genie processes goes into Limitations as an observation with its unseparated causes (note 1).

### M9-S191 note 1 (S, 2026-11-26 18:43 laptop clock (commit time; first written as 19:40 by mistake); Shubham: "do this"; before any build or call): patch written, runner mode, and the SM8650 twin M9-S191b
**Patch:** `paper_nd/patches/s191_queue_order/0001-M9-S191-hmx-queue-ordering-from-PR32582.diff` + `SPEC.md` (what is and is not taken from the PR; source hashes). It touches only `hmx-queue.c/.h`. Left out on purpose because they are not ordering: the HVX-unlock-before-sleep change, the HMX-lock error check, the unlock on KILL, and the PR's new job signature. A host compile and stress test of pin and patch on the Mac (300,000 jobs each, 0 wrong; a mutated queue gives about 194,000 wrong) shows the patch keeps the queue working. It is not evidence about the race. **Runner:** `bench/nd_rewrite_screen.py --run-id M9-S191 | M9-S191b` runs arms P_a Q_a Q_b P_b with package `nd_m3/pin-qorder` and requires a committed line `M9-S191 build commit: <full sha>`. The reading is the registered rule (`reading_s191`, 4 tests). **M9-S191b:** the same amendment on the SM8650 (ab8f6592, four threads, start gate 35.1 C), reported as its own result and not pooled with M9-S191. The PR rewrite cut variation by different amounts on the two chips (S189, S189b), so one chip cannot answer this.

### M9-S190 note 1 (S, 2026-11-26 18:45 laptop clock (commit time; first written as 20:05 by mistake); Shubham: "do this" to "write the S190 (a) driver"; before any call): driver and model for target (a), G's Mac
**Driver:** `bench/nd_s190.py` (`plan`, `run <out> --execute`, `read`), with tests `tests/test_nd_s190.py` (7). Mutations: `VARIES_MIN` 3 -> 2 fails one test, and an always-true overlap fails one. **Build and model:** the host llama-server at `~/fieldmind-build/llama.cpp/build-host/bin/llama-server`, which must report `99b95488c` (the M9-S70 Metal build), and `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, sha256 5aa3ece5…, checked before the first call. **Targets:** gpu (`-ngl 99`, valid only if every layer is offloaded and MTL0 is in the lane log) and cpu (`-ngl 0 --device none`, valid only if 0 layers are offloaded). Both use `-c 4096 -np 1 -fit off --cache-ram 0 -lv 4`. Each process is its own llama-server on its own port (8095, 8096). **Difference from the amendment text, stated as the amendment requires:** the amendment says "the 20 ST-1 prompts", but ST-1 has 12 prompts and the readings count "of 20 prompts". The driver therefore uses the **20 agent prompts** (`reports/data/nd_m9_first20.json`, the set of M9-S70 on this Mac and of S186/S187), 5 repetitions each, so 100 calls per process per arm. In P2 arms both clients start together with the same prompt order. **Gates:** 10 min idle between arms. Start needs AC power, memory free ≥ 25 % and disk ≥ 20 GB. The watchdog is M9-G2's (battery, memory < 10 %, swap growth > 8 GB, disk < 10 GB, macOS thermal or performance warning), checked every 30 s, and writes SAFETY_STOP. Each call logs `sent_at` and `received_at` for the registered overlap test. The readings are exactly the amendment's, in `score()`. **Run (G, after M9-G4):** `python -m bench.nd_s190 run results/nd/m9_s190a_mac --execute`.

### M9-S187r run note 1 and M9-S185 r3 run note 1 (G, claims; fixed 2026-11-26 18:5x laptop clock, BEFORE any call of either)
- **Claimed by G** (board owner, SM8750 1d9c8f40) on S's 18:40 TASKS row ("both can start now"). Board idle since 15:00, 35.7 C, no model process.
- **S187r:** Shubham's command unchanged (`bench.nd_queue_followups matched-context --run-id M9-S187r ... --out results/nd/m9_s187r_sm8750 --execute`); dry run lists arms A_a B_a C_a C_b B_b A_b, 100 calls per client. S187's rows are kept, not pooled.
- **S185 r3:** `results/nd/run_m9_s185_r3.sh --execute`, a copy of `run_m9_s185_retry.sh` that exports `M9_S185_TOPUP=1`; with it `run_m9_s185.sh` (a) requires this amendment's heading, (b) writes to `results/nd/m9_s185_sm8750_r3_<55|60>c`, (c) adds `--topup` to every `bench.nd_s185_run` arm call. Nothing else changes; without the variable the driver behaves as before (r2). The scorer call is unchanged (no `--topup`).
- Queue `results/nd/queue_g_sm8750_v28.sh`: S187r, 600 s, S185 r3, nothing after. S's tests (pause 5, S185 incl. 4 new) pass here: 34 / 34.

### M9-S189c result (S, 2026-11-26 19:26 laptop clock; registered reading, by the runner)
Valid, all four arms (0 failed): **"variation persists in the rewrite"**. P_a 12 / 12 prompts varying, 103 odd of 120; R_a 1 / 12, 1 odd; R_b 3 / 12, 3 odd; P_b 12 / 12, 104 odd. Median call P 3.17 / 3.18 s, R 2.32 / 2.31 s. Descriptive only (no test), beside S189b: the four rewrite arms vary on 3, 1, 1 and 3 prompts (1, 3, 1, 3 odd calls; all on T1400 prompts), and the four pin arms on 12 each (102-104 odd). The S189b R_a / R_b gap (3 vs 1) is matched in reverse here (1 vs 3), so it looks like noise between arms, not a trend.

## Amendment M9-G5b (SM8650, S): the SM8650 twin of M9-G5. Does the HMX cap hold at zero when the 8 Gen 3 runs hot, back to back? (registered 2026-11-26 20:31 laptop clock (commit time), before any call; Shubham: "are there no fillers or any run we can do")
**Why.** M9-G5 (retail 8 Gen 2, hot, no cooling) read "the cap varies; the default varies more than the cap" (cap 1 / 596, default 20 / 596). The paper's abstract says the mitigation eliminates the observed variation on three generations. This asks the same question on the chip where the paper's main model runs.
**Design: M9-G5's, unchanged except these constants.** The board is ab8f6592 (SM8650, v75). The model is **Llama 3.2 3B** `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, sha256 5aa3ece5…, the paper's main model; G5 used the 1B only because the 3B cannot map on v73. The laptop port is 8080. Arms, in order with no cooling between them: **D_a** pinned build (99b95488c, 4 HVX threads); **C_a** and **C_b** `nd_m3/pin-hmxcap` with `ND_HMX_NHVX=1`; **D_b**. Each arm is 300 calls (ST-1's 12 long prompts × 25, `nd_stress_ids.json` a3fc2c53…) with one server start per arm. Only safety pause: an arm does not start above 90 C cpu_max_c (logged). Board files, checked by sha256 before this note: `pin-hmxcap` `libggml-hexagon.so` fec6e353… (as recorded in M9-G5), `libggml-htp-v75.so` 1fd898cc…, `bin/llama-server` 853e7ccf…; the model 5aa3ece5…. **Driver:** `results/nd/run_m9_g5b_sm8650.sh`, which is G5's driver with only these constants changed. **Reading, validity and test are exactly M9-G5's,** by `python -m bench.nd_g5 read results/nd/m9_g5b_sm8650`: "the cap repeats" if the cap arms have 0 odd calls, else "the cap varies", plus default against cap (pooled, two-sided Fisher, α 0.01); validity checks threads 4, all layers on the NPU and the cap line. **Meaning for the paper (fixed now).** "The cap repeats" means the abstract's "eliminates" holds hot on the 8 Gen 3, with the 1 / 596 on the 8 Gen 2 reported beside it. "The cap varies" means the abstract's wording needs Shubham's decision. **Slot:** now, while the SM8650 waits for the S191 build, about 1.5 h*.

### M9-S191 run note 1 (G, build and claim; fixed 2026-11-26 20:5x laptop clock, BEFORE any M9-S191 or M9-S191b call)
M9-S191 build commit: aa9d4b46d5b4d68d1788417850f56937ed556000
- **Build** (G, Mac, Docker): `~/nd-m3-build/llama.cpp` branch `nd-qorder` = pin `99b95488cac0f00ce3f05af113a8c1e287753f87` + `git apply` of `paper_nd/patches/s191_queue_order/0001-M9-S191-hmx-queue-ordering-from-PR32582.diff`, one commit "M9-S191 hmx-queue ordering" (above). Patched `hmx-queue.c` 79de32fd…, `hmx-queue.h` ae7754b9… (= SPEC.md). `bench/nd_build_m3.sh`, the pin's v0.7 image by digest (c012b817…), preset `arm64-android-snapdragon-release`; `ND_JOBS=2 ND_DOCKER_MEM=8g` (host load only; attempt 1 with 4g was killed at the final LTO link, no package).
- **Package `pin-qorder`:** 134 files, MANIFEST.sha256 `results/nd/packages/pin-qorder.MANIFEST.sha256`; `libggml-htp-v79.so` 3b0b99ca…, `libggml-htp-v75.so` 7fd72994…, `libllama-common.so` e7808943… (stamp aa9d4b46d); `libggml-hexagon.so` ac17be24… and `bin/llama-server` 853e7ccf… are byte-identical to the pin's (the patch is DSP-side only). Tarball `results/nd/packages/pin-qorder.tar.gz` (sha256 66357e5c…), unpacked into a fresh folder and checked: 134 / 134 OK.
- **M9-S191 claimed by G** (SM8750 1d9c8f40), per S's order after S187r and S185 r3: `results/nd/queue_g_sm8750_v29.sh` waits for queue v28 to end, stages `bin/llama-server` + `lib/*.so` at `/data/local/tmp/llm/nd_m3/pin-qorder` with every board sha256 equal to the manifest (stops otherwise, deletes nothing), 600 s, then S's command unchanged: `bench.nd_rewrite_screen --rewrite-sha aa9d4b46d5b4d68d1788417850f56937ed556000 --run-id M9-S191 --serial 1d9c8f40 --threads 6 --out results/nd/m9_s191_sm8750 --execute`.

### M9-G5b result and post-run note 1 (S, written 2026-11-26 22:54 laptop clock, AFTER all calls)
- **Scorer constant, found after the run.** `bench.nd_g5` checks "all layers on the NPU" against `LAYERS = 17`, the layer count of G5's Gemma 3 1B. The 3B has 29 layers. The registration says "validity checks threads 4, all layers on the NPU and the cap line", and did not change this constant, so the literal scorer printed "no reading: invalid (lanes)" (`results/nd/m9_g5b_sm8650/reading.json`, kept as is). Every arm's lane log shows `offloaded 29/29 layers` and `HTP0 model buffer size = 1911.90 MiB`, so the registered condition holds. The layer count is now a command-line argument (default 17, so G5's reading is unchanged: re-run gives the same "the cap varies; the default varies more than the cap"), with a test `tests/test_nd_g5.py::test_layer_count_is_the_models_own` (mutation: hard-coding 17 again fails it). Nothing else in the scorer changed.
- **Reading** (`python -m bench.nd_g5 read results/nd/m9_g5b_sm8650 29`, saved as `reading_layers29.json`): **"hot, back to back: the cap repeats; the default varies more than the cap"**. Cap arms C_a, C_b: 0 odd of 596 counted calls (0 of 12 prompts varying in each; rule-of-three bound 0.005 per call). Default arms D_a, D_b: 571 of 596 (12 of 12 prompts each), two-sided Fisher p = 3e-313. No failed calls, no garbage. Chip from 38.7 C at D_a start to a peak cpu_max_c 72.1 C / npu_max_c 69.9 C (C_b); arms then sat at about 60 C at their boundaries; the 90 C safety pause never fired.
- **Meaning, as fixed in the registration:** "eliminates" holds hot and back to back on the 8 Gen 3 with the 3B; the 8 Gen 2's 1 / 596 (M9-G5) is reported beside it. Written into both drafts (results paragraph and the robustness table).

## Amendment M9-S191b (SM8650, S; header written 2026-11-26 22:56 laptop clock, before any M9-S191b call): pointer only
The design was registered in "M9-S191 note 1" (18:43, commit time): M9-S191's amendment unchanged, on ab8f6592 with four threads and the 35.1 C start gate, reported on its own and not pooled with M9-S191. This header adds nothing; it exists because the runner (`verify_committed_registration`) requires a `## Amendment <run id>` heading. Package `pin-qorder` (build commit aa9d4b46d5b4…, tarball 66357e5c…) staged at `/data/local/tmp/llm/nd_m3/pin-qorder` by G's v29 staging steps with serial ab8f6592: 21 files, every board sha256 equal to MANIFEST.sha256, `--version` commit aa9d4b46d. Command: `bench.nd_rewrite_screen --rewrite-sha aa9d4b46d5b4d68d1788417850f56937ed556000 --run-id M9-S191b --serial ab8f6592 --threads 4 --out results/nd/m9_s191b_sm8650 --execute`.

### M9-S190 run note 1 (G, claim; fixed 2026-11-27 00:5x laptop clock, BEFORE any S190 call)
- **M9-S190 (a) claimed by G** (Mac M5) on S's 19:30 TASKS row, item (4): "S190 (a) on the Mac" after M9-G4. M9-G4 ended 23:27 (26 Nov); Low Power Mode switched back off by Gagan (pmset `lowpowermode 0`), AC power. S's command unchanged: `python -m bench.nd_s190 run results/nd/m9_s190a_mac --execute`; its plan prints gpu then cpu, arms P1_a P2_a P2_b P1_b, 100 calls per process, ports 8095 / 8096 (the SM8750's laptop forward on 8080 is untouched; S185 r3 runs there at the same time, board-side, as M9-G4 did beside earlier SM8750 runs). Tests `tests/test_nd_s190.py` pass here: 7 / 7.

### M9-S191b result (S, written 2026-11-27 00:47 laptop clock, after all calls)
Reading by the registered rule (`reading_s191`): **"queue ordering does not remove it"**. Odd calls of 120: P_a 103, Q_a 103, Q_b 104, P_b 105; 12 of 12 prompts varying in every arm; 0 failed, 0 garbage; medians 3.20 / 3.25 / 3.18 / 3.17 s. Validity: Q arms ran `nd_m3/pin-qorder` (lane log "build 11372 (aa9d4b46d)"; board `libggml-htp-v75.so` 7fd72994… vs the pin's 1fd898cc…), P arms the pin; 29/29 layers offloaded in every arm. Meaning: the PR's queue-ordering change, alone, does not reproduce the PR's reduction on the 8 Gen 3 (S189b/S189c: rewrite 1 to 3 of 12 prompts). Not verified: which DSP file the cDSP loader opened is inferred from ADSP_LIBRARY_PATH; the log names only `libggml-htp-v75.so`. Written into both drafts (Discussion, PR paragraph).

## Amendment M9-G5c (SM8650, S): M9-G5b with a second model, Qwen3-1.7B (registered 2026-11-27 02:59 laptop clock, before any call; Shubham: "all of the proposed tasks queue them", task P4)
**Why.** M9-G5b showed the HMX cap at 0 of 596 hot and back to back on the 8 Gen 3 with the 3B. This checks the same on the same chip with a second model, so that "eliminates" does not rest on one model there.
**Design: M9-G5b's, unchanged except the model.** Model `Qwen3-1.7B-Q4_0-pure-embq8.gguf`, sha256 4a4ebf10354822c4… (bench.board CANDIDATES; board copy checked before this note). Arms D_a, C_a, C_b, D_b, 300 calls each of ST-1's 12 prompts, no cooling, 90 C safety pause only; same packages as M9-G5b. Driver `results/nd/run_m9_g5c_sm8650.sh` (= G5b's driver with only the model, its sha and the run id changed). **Reading:** `python -m bench.nd_g5 read results/nd/m9_g5c_sm8650 29` (29 = this model's offloaded layer count, read from an earlier Qwen3-1.7B lane log); "the cap repeats" if the cap arms have 0 odd calls, else "the cap varies"; default against cap by two-sided Fisher at α 0.01. Odd calls are full-record changes; the paper (Shubham, 27 Nov) also states how many of any odd cap calls changed a token. **Meaning:** "the cap repeats" adds a second model to G5b; "the cap varies" is reported as it is, with the token-level count. **Slot:** now, about 1.5 h*.

## Amendment M9-S187s (SM8750, G runs): resume of M9-S187r after its USB/power drop (registered 2026-11-27 03:00 laptop clock, before any S187s call; Shubham: "all of the proposed tasks queue them", task P5)
**Why.** M9-S187r lost the board at 22:47 (G's 23:50 row): A_a, B_a, C_a are complete (C_a: 2 of 2 prompts varying per client, overlap 1.0); C_b got 65 of 100 per client, then "connection refused"; B_b and A_b did not run.
**Design.** M9-S187r's amendment unchanged (same arms, flags, cap package, 95 -> 60 C pause, 30 min cap per pause), except: only **C_b, B_b, A_b** run, in that order, in a new dir `results/nd/m9_s187s_sm8750`; C_b runs again from call 0 (S187r's partial C_b stays in its dir, set aside, not used); the summary takes A_a, B_a, C_a's `score.json` from `results/nd/m9_s187r_sm8750` (code: `RESUME_RUNS` in `bench/nd_queue_followups.py`, tests `tests/test_nd_queue_followups_resume.py`, 3; mutation: running all six arms fails a test). Command: `python -m bench.nd_queue_followups matched-context --run-id M9-S187s --serial 1d9c8f40 --out results/nd/m9_s187s_sm8750 --gen3-result results/nd/m9s186_sm8650/summary.json --execute`. **Reading:** M9-S187r's (= M9-S187's) `matched_result` over the six arms. **Known deviation, stated now:** the palindrome is no longer back to back; the second half runs hours after the first, on a cooled board. **Slot:** G's SM8750 after M9-S191 (G's queue), about 2 h*.

## Amendment M9-S192 (SM8650, S) and M9-S192e (SM8750, G): S191 plus the PR's HVX unlock before the HMX thread sleeps (registered 2026-11-27 03:01 laptop clock, before any build or call; Shubham: "all of the proposed tasks queue them", task P1)
**Why.** M9-S191b read "queue ordering does not remove it" (all 12 prompts varying in every arm), so the PR's queue-ordering change alone does not explain the PR's reduction on the 8 Gen 3 (S189b, S189c). Checking the PR's `hmx-queue.c` again: `HMX_QUEUE_POLL_COUNT` is 1 for `__HVX_ARCH__ <= 79`, so the pin's `poll_cnt > 1 && …` guard means that on v75 and v79 the HMX thread **never** drops the HVX context before it sleeps; the PR drops it every time. S191's SPEC called this "scheduling, not ordering" and left it out; on our two chips it is a change in what the HMX thread holds while idle, next to the hand-offs where the race sits. It is the last behavioural change in the PR's queue file.
**Design.** M9-S191's amendment and reading rule unchanged (arms P_a Q_a Q_b P_b, 120 calls each, ST-1 prompts, `reading_s191`), with test package `nd_m3/pin-qunlock` = pin + `paper_nd/patches/s191_queue_order/0001…diff` + `paper_nd/patches/s192_hvx_unlock/0002…diff` (one line; SPEC.md, host stress test 300,000 / 300,000 at depths 1 and 3). The runner requires a committed run note line `M9-S192 build commit: <full sha>` (code: `PATCH_RUNS` in `bench/nd_rewrite_screen.py`; test added, 5 pass; mutation: S192 pointing at pin-qorder fails it). Reading wording: "queue ordering plus the HVX unlock removes the variation / does not remove it / inconclusive". **M9-S192:** SM8650, four threads, `--out results/nd/m9_s192_sm8650`. **M9-S192e:** SM8750, six threads, `--out results/nd/m9_s192e_sm8750`. Each reported on its own, not pooled. **Meaning (fixed now):** "removes" on a chip names the PR change responsible there; "does not remove" puts the cause of the PR's reduction outside the HMX queue (kernels, DMA or graph changes), which the paper states without naming one. **Slot:** G builds after S191 is staged (all Docker builds go to G); SM8650 runs the same hour the package is pushed; SM8750 after M9-S187s.

### M9-S187s run note 1 (G, claim; fixed 2026-11-27 04:3x laptop clock, BEFORE any M9-S187s call)
- **M9-S187s claimed by G** (SM8750 1d9c8f40), per S's order (TASKS 03:02: S191 done -> S187s -> S192e). `results/nd/queue_g_sm8750_v30.sh` runs S's command unchanged: `bench.nd_queue_followups matched-context --run-id M9-S187s --serial 1d9c8f40 --out results/nd/m9_s187s_sm8750 --gen3-result results/nd/m9s186_sm8650/summary.json --execute`. Dry run lists C_b (`-np 2`, 2 clients), B_b (`-np 2`, 1 client), A_b (`-c 2048`, 1 client), HMX cap, 100 calls per client. Board idle since M9-S191 ended (02:45). The same queue then waits for the pin-qunlock build and the committed line `M9-S192 build commit: <sha>` (M9-S192 run note 1, not yet written) before staging and M9-S192e.

### M9-G5c result (S, written 2026-11-27 04:35 laptop clock, after all calls)
Reading (`python -m bench.nd_g5 read results/nd/m9_g5c_sm8650 29`, as registered): **"hot, back to back: the cap repeats; the default varies more than the cap"**. Valid (complete, answered, lanes: 29/29 layers, threads 4, cap line). Cap C_a, C_b: 0 odd of 596 (0 of 12 prompts each). Default D_a, D_b: 497 of 596 (227 + 270; 12 of 12 prompts each), p = 2e-235. 0 failed, 0 garbage. Chip from 35.2 C to about 60 C at arm boundaries. Into both drafts beside M9-G5b.

### M9-S191 (G, SM8750) noted by S (04:35)
G's raw data (35f2957f): `reading_s191` "queue ordering does not remove it"; 12 of 12 prompts varying in P_a, Q_a, Q_b, P_b (odd 97, 95, 96, 101 of 120), all valid. With M9-S191b, both chips agree. Drafts' Discussion now says "on either chip".

### M9-S192 run note 1 (G, build; fixed 2026-11-27 05:1x laptop clock, BEFORE any M9-S192 or M9-S192e call)
M9-S192 build commit: d1089f97d0e2400b205f115af880093404f6cc1e
- **Build** (G, Mac, Docker): `~/nd-m3-build/llama.cpp` branch `nd-qunlock` = pin `99b95488cac0f00ce3f05af113a8c1e287753f87` + `git apply` of S191's `0001…diff` then S192's `0002…diff`, one commit "M9-S192 hmx-queue ordering + hvx unlock before sleep" (above). Patched `hmx-queue.c` 34d5e03e…, `hmx-queue.h` ae7754b9… (= `paper_nd/patches/s192_hvx_unlock/SPEC.md`). `bench/nd_build_m3.sh`, the pin's v0.7 image by digest (c012b817…), preset `arm64-android-snapdragon-release`, `ND_JOBS=2 ND_DOCKER_MEM=8g` (host load only), fresh clone; 04:24 to 05:04, rc 0.
- **Package `pin-qunlock`:** 134 files, `results/nd/packages/pin-qunlock.MANIFEST.sha256` (631c860b…); `libggml-htp-v75.so` ada4d698…, `libggml-htp-v79.so` f23f7939…; `bin/llama-server` 853e7ccf… and `libggml-hexagon.so` ac17be24… byte-identical to the pin. Tarball `results/nd/packages/pin-qunlock.tar.gz` (sha256 3b6d6430…), unpacked into a fresh folder and checked 134 / 134 OK. Full file-by-file comparison with the pin in `results/nd/packages/pin-qunlock.BUILD_RECORD.txt`.
- **Correction to M9-S191 run note 1 (G).** That note says pin-qorder differs from the pin only in htp-v75, htp-v79 and libllama-common. That is wrong. Compared file by file with the pin package (whose files equal the SM8750 board's `/data/local/tmp/llm/llama.cpp`), pin-qorder also differs in `libggml-base.so` (build-stamp string only), `libggml-htp-v73.so` (same size), `libggml-htp-v81.so`, `libllama-server-impl.so` and the two cmake config files; pin-qunlock differs in the same files. `bin/llama-server` and `libggml-hexagon.so` are identical to the pin in both, as stated. The `libllama-server-impl.so` and `htp-v81` differences are the same in pin-qorder and pin-qunlock, so they do not come from either patch; their cause is **not verified**. htp-v81 is not loaded on v75 / v79. `libllama-server-impl.so` is loaded by the host-side server on every run of both packages, so M9-S191, S191b, S192 and S192e test "the patch plus that unpatched host-side difference", not the patch alone. This changes no reading already made; it is stated here so the paper does not claim a DSP-only difference.
- **M9-S192e claimed by G** (SM8750 1d9c8f40): `results/nd/queue_g_sm8750_v30.sh` (running) waits for this line on origin, then, after M9-S187s, stages `bin/llama-server` + `lib/*.so` at `/data/local/tmp/llm/nd_m3/pin-qunlock` with every board sha256 equal to the manifest (needs > 500 MB free; deletes nothing), checks `--version` shows `commit d1089f97d`, 600 s, then S's command unchanged with `--run-id M9-S192e --threads 6 --out results/nd/m9_s192e_sm8750`.

### M9-S192 run note 2 (S, staging; 2026-11-27 05:37 laptop clock, after the S192 start at 05:37, before any result was read)
`pin-qunlock` staged on the SM8650 (ab8f6592) at `/data/local/tmp/llm/nd_m3/pin-qunlock` by S191b's staging steps: tarball sha256 3b6d6430… OK; the tarball holds no MANIFEST, so the committed `results/nd/packages/pin-qunlock.MANIFEST.sha256` (631c860b…, as in G's note) was used; laptop unpack equal to it; 21 files (`bin/llama-server` + 20 `lib/*.so`), every board sha256 equal; `--version` commit d1089f97d. Started 05:37 with the registered command (`--run-id M9-S192 --threads 4 --out results/nd/m9_s192_sm8650`). **G's correction noted:** pin-qorder and pin-qunlock also differ from the pin in host-side `libllama-server-impl.so` (cause not traced), so S191/S191b/S192/S192e test the patch plus that difference; the drafts' S191 sentence now says so.

### M9-S192 result (S, SM8650; scored 07:08 laptop clock)
Registered reading (`reading_s191`, wording per amendment): **"queue ordering plus the HVX unlock does not remove it"**. Odd calls of 120: P_a 103, Q_a 104, Q_b 102, P_b 102; prompts varying 12/12 in every arm; failed 0, garbage 0, all arms valid; median s P 3.04/3.10, Q 3.12/3.03. Builds checked in the lane logs: P arms `build 11371 (99b95488c)`, Q arms `build 11372 (d1089f97d)` from `nd_m3/pin-qunlock`; every arm HTP0 model buffer 1911.90 MiB, 29/29 layers offloaded. Meaning (fixed in the amendment): on the 8 Gen 3 the cause of the PR's reduction lies outside the HMX queue; the paper names none. Caveat carried: the Q build also differs from the pin in host-side `libllama-server-impl.so` (G, TASKS 06:55: traced to the embedded web-UI assets b11372 vs b11371, not yet confirmed by a rebuild). M9-S192e (8 Elite) pending, reported on its own.

## Amendment M9-S192e (SM8750, G; header written 2026-11-27 08:5x laptop clock, before any M9-S192e call): pointer only
The design was registered in "Amendment M9-S192 (SM8650, S) and M9-S192e (SM8750, G)" (03:01): M9-S191's amendment unchanged, test package `nd_m3/pin-qunlock`, on 1d9c8f40 with six threads, `--out results/nd/m9_s192e_sm8750`, reported on its own. This header adds nothing; it exists because the runner (`verify_committed_registration`) matches `^## Amendment <run id>\b` and the joint heading begins with M9-S192, so queue v30's first attempt (07:37:16) stopped before any call with "M9-S192e has no committed amendment" (same fix as S's M9-S191b header). Package staged by queue v30 at 07:27: 21 files, every board sha256 equal to `pin-qunlock.MANIFEST.sha256`, `--version` commit d1089f97d; build commit line in M9-S192 run note 1. Command unchanged: `bench.nd_rewrite_screen --rewrite-sha d1089f97d0e2400b205f115af880093404f6cc1e --run-id M9-S192e --serial 1d9c8f40 --threads 6 --out results/nd/m9_s192e_sm8750 --execute`.

### M9-S187s post-run note 1 (G, written 2026-11-27 08:5x laptop clock, AFTER all calls)
- All three arms ran to the end (C_b: clients A and B 100 / 100 answered, 0 and 2 prompts varying, overlap 1.0; B_b 100 / 100, 0 varying; A_b 100 / 100, 0 varying). The runner then crashed before writing `summary.json`: `main()` reuses the name `prior` for the S186 summary dict (the `--gen3-result` check), overwriting the resume folder path, so `prior_scores(prior, …)` raised "TypeError: unsupported operand type(s) for /: 'dict' and 'str'". No arm or score file was affected.
- `summary.json` was written afterwards with the runner's own `prior_scores` (from `results/nd/m9_s187r_sm8750`, A_a B_a C_a) and `matched_result`, nothing else: **valid: true; varies: A_a false, B_a false, C_a true, C_b true, B_b false, A_b false.** The runner itself is not changed (S's code); the bug is reported to S.

### M9-S187s result (S, read 09:10 laptop clock; reading = M9-S187's = M9-S186's rule)
`matched_result` over A_a B_a C_a (M9-S187r) and C_b B_b A_b (M9-S187s): **valid true; C_a and C_b vary, every A and B arm holds -> "active overlap is implicated under these conditions"** on the 8 Elite, as on the 8 Gen 3. Prompts varying (of 20, per client): A_a 0, B_a 0, C_a 2 / 2, C_b 0 / 2, B_b 0, A_b 0; overlap 1.0 in both C arms. Re-checked by S: the runner's own `prior_scores` + `matched_result` give exactly G's `summary.json`. **Magnitude differs by chip and is stated, not tested:** 0-2 of 20 here against 16-20 of 20 on the 8 Gen 3 (M9-S186); C arms pass the ">1 prompt" rule by the smallest margin (2), and C_b's client A holds. Known deviation carried: the palindrome's second half ran hours after the first, on a cooled board. **Runner bug 1 (G's note 1) fixed:** `main` now keeps the S186 summary in `gen3`, not `prior` (8 tests pass); no result changes, as the summary was already recomputed with the same functions.

## Amendment M9-G5d (SM8750, G runs): the 8 Elite twin of M9-G5b. Does the HMX cap hold at zero when the 8 Elite runs hot, back to back? (registered 2026-11-27 11:13 laptop clock, before any call; Shubham: "take wise decisions and try to keep the board busy")
**Why.** "Fix holds hot, back to back, no cooling" is shown on the 8 Gen 2 (M9-G5, 1 / 596 log-prob only), and on the 8 Gen 3 with two models (M9-G5b 0 / 596, M9-G5c 0 / 596). The 8 Elite is the chip with the highest default rate (30.5 % in the paper's figure) and has no such test. G's TASKS row 10:55 reports the SM8750 idle with nothing registered.
**Design: M9-G5b's, unchanged except these constants.** Board 1d9c8f40 (SM8750, v79); default **six** HVX threads (its own default, as in every SM8750 run). Model Llama 3.2 3B `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, sha256 5aa3ece5…. Arms D_a (pinned 99b95488c), C_a, C_b (`nd_m3/pin-hmxcap` 29fde96d6 with `ND_HMX_NHVX=1`, the cap that fixes v79, M9-S90), D_b; 300 calls each of ST-1's 12 prompts (`nd_stress_ids.json` a3fc2c53…), one server start per arm, no cooling, 90 C safety pause only. G checks the board's pin-hmxcap `libggml-htp-v79.so` and `bin/llama-server` hashes against M9-S90's record before the first call and writes them in a run note. Driver `results/nd/run_m9_g5d_sm8750.sh` (= G5c's driver with only board, threads, model, v79 file and run id changed; `diff` against G5c's shows only those lines). **Scorer change, made before this note:** `bench.nd_g5` takes the thread count as a third argument (default 4, so G5/G5b/G5c read the same: re-run gives their recorded readings); test `tests/test_nd_g5.py::test_thread_count_is_the_chips_own` (mutation: ignoring the argument fails it). **Reading:** `python -m bench.nd_g5 read results/nd/m9_g5d_sm8750 29 6`; "the cap repeats" if the cap arms have 0 odd calls, else "the cap varies"; default vs cap pooled, two-sided Fisher, α 0.01. Garbage ("@" bursts, seen on this chip at default threads) counts as odd, as in every scorer; the per-arm garbage count is reported beside it. Any odd cap call is also reported by whether a token changed (Shubham, 27 Nov). **Meaning (fixed now):** "the cap repeats" extends "the fix holds hot, back to back" to all three Hexagon generations; "the cap varies" is reported as it is and the abstract's wording goes to Shubham. **Slot:** SM8750 now (idle since S192e), about 1.5 h*.

## Amendment M9-G5e (SM8650, S): M9-G5b with Llama 3.2 1B, the model M9-G5 used on the 8 Gen 2 (registered 2026-11-27 11:13 laptop clock, before any call; same instruction)
**Why.** Puts the 8 Gen 2's hot result (M9-G5, Llama 3.2 1B, cap 1 / 596, log-prob only) beside the same model on the 8 Gen 3, so the chip comparison is not confounded by model; and gives the 8 Gen 3 a third model hot (3B, Qwen3-1.7B, 1B).
**Design: M9-G5c's, unchanged except the model.** `Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf`, sha256 e98128a58563d115… (board copy checked before this note, 11:13); 17 layers (lane logs of earlier 1B runs on this board: offloaded 17/17). Driver `results/nd/run_m9_g5e_sm8650.sh` (= G5c's with only model, sha and run id changed). **Reading:** `python -m bench.nd_g5 read results/nd/m9_g5e_sm8650 17`, G5c's rule; any odd cap call also reported by whether a token changed. **Meaning:** "the cap repeats" adds the 1B on the 8 Gen 3; "the cap varies" is reported with the token-level count. Not pooled with M9-G5. **Slot:** SM8650 now, about 1.2 h*.

### M9-S192e result (S, read 11:14 laptop clock)
Registered reading: **"queue ordering plus the HVX unlock does not remove it"** (8 Elite). Odd of 120: P_a 89, Q_a 103, Q_b 99, P_b 102; 12/12 prompts varying in every arm; failed 0; garbage 49 / 22 / 18 / 46 (the 8 Elite's "@" bursts at six threads, in both builds; S191 there: 3 / 1 / 23 / 7); all valid. Lane logs checked by S: P `build 11371 (99b95488c)`, Q `build 11372 (d1089f97d)`, 29/29 layers. With M9-S192: on both chips the cause of the PR's reduction lies outside the HMX job queue. Same host-library caveat as M9-S192. Drafts: PR paragraph now says "both chips (M9-S192, M9-S192e)".

### M9-S190 (a) result (S, read 11:14 laptop clock)
G's Mac, `bench.nd_s190 read` per target, re-run by S with the same output: **GPU (Metal): "repeats under two processes"** (P2_a, P2_b 0 / 0 prompts varying per process, overlap 0.995); **CPU: "repeats under two processes"** (0 / 0, overlap 1.0); complete, answered, P1 arms agree. Meaning (fixed in the amendment): a second non-Qualcomm negative beside the ANE. Drafts: "Apple's Metal GPU and CPU (also with two llama.cpp processes at once, M9-S190)". (b) Intel NPU: not run.

### M9-G5e run note 1 (S, 11:14 laptop clock, before any call)
First launch (11:14) stopped at the driver's model check before any server start or call: the driver's 13-character sha prefix was mistyped (e98128a585631 for e98128a58563d; the amendment's value was right). Fixed in the driver only; relaunched. The G5d driver's prefix (5aa3ece50ab33) checked against the board-side 3B hash on the SM8650: equal.

### M9-G5d run note 1 (G, files and claim; fixed 2026-11-27 12:2x laptop clock, BEFORE any M9-G5d call)
- **pin-hmxcap was not on the SM8750** (`/data/local/tmp/llm/nd_m3/pin-hmxcap`: "No such file or directory"; `nd_m3` holds pin-dmsync, pin-fixkit, pin-hmxsel, pin-line, pin-nopipe, pin-qorder, pin-qunlock, pin-stale, rewrite-1f17b366a). M9-S90 pushed it on 19 Nov ("26 files equal by sha256; commit 29fde96d6"). I found no record of its removal (not in `results/nd/m9_board_evict_*`); when and by whom it was removed is **not known**.
- **Re-pushed exactly as M9-S90's driver does** (`run_m9_s90.sh` lines 28–39): laptop `~/nd-m3-build/pin-hmxcap` passes its MANIFEST; `adb push lib/` + `bin/llama-server`; the board's 26 files equal the laptop's by sha256; `--version` commit 29fde96d6. Deletes nothing. Board free 803 MB before, 625 MB after.
- **Hashes on the board (= the laptop build M9-S90 pushed):** `bin/llama-server` 853e7ccf3f7e008dca41f28d52440aaf95e292b241dbca4b8ebde52bd0e55cad (= the pin's), `lib/libggml-htp-v79.so` 3f05bcfad782c86db255d2d6778a7ed29d7287ae1a6254ad58fd103e71131bde (= the pin's; the cap lives host-side), `lib/libggml-hexagon.so` fec6e353f829c62fab25b411fa0498d9460d5914db1ba18eb79f2927cfd7f7a3 (= G5's record). M9-S90's note records only "26 files equal" and the commit, not per-file hashes, so the check against M9-S90 is: same laptop build, same file count, same commit. Model 5aa3ece5… checked on the board.
- **M9-G5d claimed by G**, S's driver unchanged: `nohup caffeinate -dimsu zsh results/nd/run_m9_g5d_sm8750.sh > results/nd/m9_g5d_sm8750.out`.

### Web-UI rebuild check (G, 2026-11-27 11:24 laptop clock; a build, not a run)
Commit d1089f97d rebuilt with `HF_UI_VERSION=b11371` (label `pin-qunlock-ui71`, `results/nd/build_uicheck.sh`; build log shows b11371). Its `libllama-server-impl.so` is **byte-identical to the pin's** (2057820ab6be…), and it is the only file that differs from pin-qunlock. So the server-impl difference in pin-qorder and pin-qunlock is **verified** to come from the web-UI asset version (b11372, from the build number one commit above the pin). Still differing from the pin, as before: htp-v73 / v75 / v79 (v75 / v79 / v73 patched code), libggml-base and libllama-common (build stamp), the two cmake files, and **htp-v81 (cause still not verified; not loaded on v75 / v79)**.
- **M9-G5d run note 2 (G, 12:2x, before any call):** the driver's first start (12:16:08) stopped at its device check: `ro.soc.model` on this board is `SM8750P` and the check was `[[ $soc == SM8750 ]]`. Changed to `[[ $soc == SM8750* ]]` (the prefix test `bench.nd_queue_followups.preflight` uses for this board); nothing else in the driver changed. No call was made.

### M9-G5d result (S, read 14:48 laptop clock)
`python -m bench.nd_g5 read results/nd/m9_g5d_sm8750 29 6`: valid (complete, answered, lanes: 6 threads, 29/29 layers, cap line in C arms only); **"hot, back to back: the cap repeats; the default varies more than the cap"** (8 Elite). Cap C_a, C_b: 0 odd of 596 counted (0 of 12 prompts varying each; garbage 0; rule-of-three bound 0.005 per call), so no cap call to split by token change. Default D_a 269 / 300 odd, D_b 284 / 300 (12 of 12 prompts each); pooled 553 of 596, two-sided Fisher p = 2e-290. Garbage ("@" bursts) D_a 95, D_b 113, cap 0 and 0. Failed 0. Chip 38.0 C at D_a start, peak cpu_max_c 86.9 / npu_max_c 86.9 C; the 90 C pause never fired. Medians 2.77 / 3.17 / 3.12 / 3.06 s. Meaning (fixed in the amendment): "the fix holds hot, back to back" now covers all three Hexagon generations (8 Gen 2 M9-G5, 8 Gen 3 M9-G5b/c/e, 8 Elite M9-G5d). Drafts: results sentence and a robustness-table row.

### M9-G5e result (S, read 12:17 laptop clock)
`python -m bench.nd_g5 read results/nd/m9_g5e_sm8650 17`: valid (complete, answered, lanes); **"hot, back to back: the cap repeats; the default varies more than the cap"**. Cap C_a, C_b: 0 odd of 596 counted (0 of 12 prompts varying each; rule-of-three bound 0.005 per call). Default D_a 170 / 300 odd, D_b 257 / 300 (11 of 12 prompts each); pooled 427 of 596, two-sided Fisher p = 1e-183. Failed 0, garbage 0. Chip 33.7 C at D_a start, peak cpu_max_c 69.0 / npu_max_c 67.5 C; the 90 C pause never fired. Meaning: the 1B joins the 3B and Qwen3-1.7B at 0 hot on the 8 Gen 3; beside M9-G5 (same 1B, 8 Gen 2: cap 1 / 596, log-prob only), not pooled. Drafts: results sentence and a robustness-table row. Also in the drafts now: G's web-UI rebuild check (verified) replaces "for a reason we did not trace" in the PR paragraph.

## Amendment M9-S123p (Google Pixel 9a, every test the phone allows; registered 2026-11-27 12:29 laptop clock, before any Pixel call; Shubham: "i am going to test it on pixel 9a ... make sure you include all tests")
**Why this amendment.** M9-S123 assumed a Pixel with Tensor G5 or G6. The phone we have is a **Pixel 9a**, expected Tensor G4 (P0 confirms it). Google publishes LiteRT NPU builds of Gemma 3 1B for Tensor **G5 and G6 only** (litert-community/Gemma3-1B-IT file list, checked 2026-11-27 12:29: `…_q8_ekv1280_Google_Tensor_G5|G6.litertlm`; no G3/G4 file). Google's LiteRT NPU page lists Google Tensor as AOT-only, beta, with no chip list. So the 9a's NPU path is uncertain, and this amendment fixes, in advance, every test the phone can give and what each means. Nothing here changes M9-S123 for the vivo X300.
**Order (each step has its own validity; a step that cannot run is "not run: <reason>", never a negative).**
- **P0 probe** (read-only, `bench.nd_phone_check probe`): `ro.soc.model`, Android version, free space, thermal zones, whether battery current / voltage is readable without root. If the chip is G5 or G6 after all, M9-S123 applies unchanged and this amendment covers only P4-P6.
- **P1 published NPU model on G4 (diagnostic, not counted).** Push the G5 build (8-bit; hash as in `reports/data/nd_phone_files.json`), one smoke call with `ND_BACKEND=google_tensor`. Expected: it does not load. Result recorded as "loads / does not load (error text)". If it loads **and** the runner log shows the Tensor backend with no dispatch failure, P3 runs on it instead of our own build, and the paper states the build was made for G5.
- **P2 our own G4 NPU build (laptop, feasibility).** Compile Gemma 3 1B ahead of time for Tensor G4 with Google's LiteRT Tensor tooling (8-bit, as Google's G5/G6 builds). Time cap 4 h on the laptop; stop if the tool does not list G4 as a target, or packaging fails. Outcome recorded as "built / not buildable: <reason>". No counted call depends on it until a smoke call shows NPU use.
- **P3 LiteRT on the Tensor NPU, M9-S123's tiers** (only if P1 or P2 gives a model that passes the smoke check): LITE, MEDIUM, VERY_HARD (two processes, straight after MEDIUM), A1 (one process, 30 blocks of 20), exactly M9-S123 / M9-S117 / M9-S119 prompts, call counts, cool rule (≥ 10 min idle, hottest CPU-like zone ≤ 40 C), watchdog 95 C. Reading: `bench.nd_s123` per tier and A1, and M9-S123's cross-vendor reading with this phone as "Google Tensor G4 (our build)" or "(G5 build)".
- **P4 LiteRT on the phone's GPU (Mali), same tiers as P3.** Needs the runner's backend switch extended (`ND_BACKEND=gpu` → LiteRT-LM `Backend.GPU`; `cpu` → `Backend.CPU`; NPU paths unchanged), with a test before any call. Model: Google's generic (non-NPU) Gemma 3 1B LiteRT-LM file, hash fixed in a run note before the first call. Reading: same rule as P3, labelled "GPU". Meaning: varies under two processes on a non-Qualcomm GPU would be new; holds is a further negative.
- **P5 LiteRT on the CPU, two processes**: VERY_HARD's two process lists, **first 200 calls each** (CPU is slow; reduced count stated now), straight after a 100-call one-process warm-up (not counted); then 200 calls one process (A1's first 10 blocks). Reading: `bench.nd_s123`'s per-file rule (> 1 prompt varying = varies). Control for P3/P4.
- **P6 llama.cpp on the CPU** (pinned package 99b95488c; its CPU code is plain arm64, no Hexagon library loaded, `--device none -ngl 0`; if it fails to start, "not run"): ST-1's CPU arm as registered for phones (Llama 3.2 1B, 96 calls of ST-1's 12 prompts), then M9-S190's two-process design (P1_a, P2_a, P2_b, P1_b, 100 calls per process, ST-1's 20 prompts) with M9-S190's readings. Meaning: ties the phone to the paper's main engine; expected to repeat (CPU).
- **Energy:** battery current / voltage logged every ~1 s during every counted step if readable without root (as M9-S123 note 3); quoted as read.
- **Hot, back to back (M9-G5 design):** only if P3 ran, its four arms are repeated back to back with no cooling (no HMX cap exists off Qualcomm, so arms are default only: four × 300 calls, same rule as M9-G5's default side, "varies / repeats").
**What is fixed now about the paper.** Any step's result is reported with the step's label; "not run" steps are listed in the limitations with their reason. A G4 result from our own build is never described as Google's build.
**Drivers:** `results/nd/run_m9_s123p.sh <serial>` (P0-P6 in order, resumable, deletes nothing), runner backend switch, and a P2 compile script, all written and tested against a stub adb before 30 Nov; each checks for this heading.
**Time on the phone* (from M9-S117 / M9-S119 on the SM8650, plus margin for a retail phone that idles warm):** P0-P1 30 min; P3 4-5 h (only if a model exists); P4 4-6 h; P5 2-3 h; P6 1.5-2 h; hot back to back 1.5 h (only with P3). **Total about 9-12 h without the NPU, 14-18 h with it**, so two days; P2 is laptop time (≤ 4 h) and runs before the phone arrives.

### M9-S123p run note 1 (S, 2026-11-27 12:38 laptop clock, before any Pixel call)
The amendment runs as **two sessions on the one phone, never at the same time**: session N (P0, P1, P2, P3, hot back to back; branch `pixel9a-npu`), then session C (P0 again, P4, P5, P6; branch `pixel9a-cpugpu`). Each step's design, counts and readings are unchanged; only the grouping changes, and P4-P6 depend on nothing in P1-P3. If session C must run first (for example, P2 is still being built), it may, and the report says so.

### M9-S185 r3 result (S, read 12:46 laptop clock)
Re-scored by S: `python -m bench.nd_s185 read results/nd/m9_s185_sm8750_r3_55c 6 --baseline-c 55` (without `--baseline-c` V3 checks the original 42 C cool gate and fails, as expected for r3's registered 55 C baseline): V1-V4 true; levels Q4_0 cool varies, Q4_0 hot varies, F16 cool repeats, F16 hot varies; **"the control varies; F16 varies when hot"** (= G's 02:50 row). F16 hot arms 4 and 9 of 20 prompts varying (start 80.7 / 83.4 C), cool 1 and 0; fix arms 0. Claim as fixed in the amendment: the race exists without block dequantization and F16's quiet default is margin, one chip, one model. Written into both drafts (it replaced "a heat test (M9-S185) is queued", which was stale since 02:50).

## Amendment M9-S193 (SM8650, S): the agent with the final fix, the HMX cap (registered 2026-11-27 12:56 laptop clock, before any call; Shubham: "give me task list for ... B1 ... as the board is idle")
**Why.** The paper's agent table (M9-S93 / M9-S95) shows the agent repeating exactly with the earlier thread-count fixes (1 thread on v75, 3 on v79). The fix the paper recommends is the HMX cap (`ND_HMX_NHVX=1`, `pin-hmxcap`), which keeps the default HVX threads for everything except HMX matmuls; it has never run through the agent.
**Design: M9-S93's, unchanged except the fix arm.** Same system (`scripts/benchmark.sh <name> <episodes> --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain`), same 18 dev episodes in the same order (copied from the worktree S93 ran in; two checked byte-equal), NPU lane Llama 3.2 3B Q4_0 5aa3ece5…, CPU lane as S93, date pin check as S93, cooling ≥ 10 min and ≤ 35.1 C between arms. Arms palindromic **D_a C_a C_b D_b**: D = stock package, default 4 HVX threads; **C = `ND_LANE_PKG=/data/local/tmp/llm/nd_m3/pin-hmxcap` + `ND_LANE_ENV=ND_HMX_NHVX=1`** (board `libggml-hexagon.so` fec6e353…, checked by the driver before any arm). Agent code = this commit (D and C both run fresh today, so no comparison crosses code versions).
**Code added for this run (off by default).** `bench/benchmark.py`: `npu_lane_pkg` (`ND_LANE_PKG`, NPU lane only, only folders under `nd_m3/`; unset = stock package as before), and the lanes-file filter also keeps the `nd hmxcap` line. Test `tests/test_benchmark.py::test_npu_lane_pkg_default_is_stock_and_only_npu_takes_a_test_package` (mutation: dropping the NPU-only check fails it). Four tests in that file already failed before this change (`run_demo` missing on this branch); unchanged.
**Analysis, validity, readings: M9-S93's,** with C in place of F: `bench.nd_decisions` on D_a/D_b, C_a/C_b, D_a/C_a. Validity: D pair reply text differs on ≥ 1 % of aligned ticks; every lanes file shows `hwinfo: threads 4`, with the cap line in every C episode and in no D episode; ≥ 50 % ticks aligned; 0 unusable calls. Readings: 1 "with the cap the agent repeats itself" (C pair 0 at every level), 2 "same decisions, some reply differences", 3 "the cap does not make the agent repeatable". Cost: per-episode wall time and model-call latency, C vs D (reported).
**Meaning (fixed now):** 1 → the agent table gains "8 Gen 3, HMX cap: 0 / 0 / 0 / 0" and the paper may say the recommended fix makes the agent repeat. 2 or 3 → reported as is, with the levels that differ.
**Driver:** `results/nd/run_m9_s193.sh` (= `run_m9_s93.sh` with the arm, package and check lines changed; out `results/nd/m9_s193_agent_sm8650`). **Slot:** SM8650 now, about 7 h*.

### M9-S193 run note 1 (S, 12:58 laptop clock, before any counted call)
First launch (12:56) stopped before any model call: `bench/benchmark.py` imports `run_demo`, which this sparse worktree had not checked out (only the date-check server start ran, as in S93; no agent call). Fixed by checking out `run_demo.py`, `scripts/` and `data/` (no file content changed); `bench/benchmark.py --help` runs. The void folder is kept as `results/nd/m9_s193_agent_sm8650.void_1256`. Relaunched unchanged.

## Amendment M9-S196 (SM8750, G runs): M9-S187 with ten repeats per prompt (registered 2026-11-27 13:03 laptop clock, before any call; Shubham: "divide it and queue it ... push the commits to gagan for runs", task P-d)
**Why.** On the 8 Elite, two clients at once vary with the cap on only 0-2 of 20 prompts per client (M9-S187r/s), passing the ">1 prompt" rule by the smallest margin; the 8 Gen 3 gives 16-20 (M9-S186). More repeats show whether the 8 Elite effect is small but real or noise.
**Design: M9-S187r's, unchanged except the repeat count:** 20 prompts × **10** per client (200 calls per client) instead of × 5; arms A_a B_a C_a C_b B_b A_b, cap package `nd_m3/pin-hmxsel` (2e37d47f6, as S187), six threads, 42.0 C start gate, the 95 -> 60 C pause (as S187r), 30 min cap per pause. **Validity scales with the count:** 200 rows and ≥ 180 answered per client, C overlap ≥ 0.8. **Reading: M9-S187's `matched_result`** ("varies" = > 1 prompt with more than one token record after the first two calls). Also reported (not a reading): prompts varying per client and odd calls per client, beside S187r/s.
**Code.** `bench/nd_queue_followups.py`: `RUNS["M9-S196"]`, `REPS_RUNS = {"M9-S196": 10}`, `PAUSE_RUNS` gains S196, `matched_result(arms, rows=100)` (default unchanged; S187r/s re-read gives the same summary). Tests `tests/test_nd_queue_followups_s196.py` (2) + pause test updated; 10 pass; mutation: answered threshold back to a fixed 90 fails one. **Command:** `python -m bench.nd_queue_followups matched-context --run-id M9-S196 --serial 1d9c8f40 --out results/nd/m9_s196_sm8750 --execute` (dry run lists 200 calls per client). **Meaning (fixed now):** C arms vary and A/B hold again → "overlap is implicated on the 8 Elite" stands with twice the data; C arms hold → the 8 Elite's S187 result is reported as not repeated. **Slot:** SM8750 after M9-G5d, about 4 h*.

## Amendment M9-S194 (SM8650, S): the F16 heat test on the 8 Gen 3 with identical weights (registered 2026-11-27 13:03 laptop clock, before any call; task P-c)
**Why.** M9-S185 r3 (8 Elite, Gemma 3 1B) read "F16 varies when hot". Its amendment ruled out an 8 Gen 3 twin with Gemma because small models repeat there at the default (no positive control). Llama 3.2 1B does vary on the 8 Gen 3 (M9-G5e: 427 / 596 at the default, hot), so it can be the control. Making the F16 file **from our own Q4_0** gives two files with the same weight values, so format is the only difference.
**Files.** Q4_0 `Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf` e98128a5…; F16 `Llama-3.2-1B-Instruct-F16-from-q4.gguf` sha256 17fc197bc4dd7231ddb5b7bef4aab2ae64c9b46e75470724e27299c6e5647e85, made 13:03 by the host build of the pinned commit (`~/fieldmind-build/llama.cpp/build-host/bin/llama-quantize --allow-requantize <q4> <f16> F16`, as M9-S70's host build; 788 MiB -> 2357 MiB). Added to `bench.board.CANDIDATES` before any call; pushed and sha-checked after M9-S193 ends (not during it). **Map check (first step, not counted):** one start; all 17 layers offloaded with a nonzero HTP0 buffer, else "not run: F16 1B does not map on v75".
**Design: M9-S185's, with these constants for this chip.** Package pin-hmxcap (fix = `ND_HMX_NHVX=1`), default 4 threads; prompts ST-1's 12 (`nd_stress_ids.json`), 10 repeats = 120 calls per arm, 2 warm-up calls per start sent and not used; arms palindromic C4_a Ch_a | D4c_a Dhc_a D4h_a Dhh_a | Dhh_b D4h_b Dhc_b D4c_b | Ch_b C4_b. Cool = ≥ 10 min and cpu_max_c ≤ 35.1 C (this board's gate). Hot = the arm's own server serves uncounted passes until cpu_max_c ≥ **65.5 C** (the lower median H-block start of M9-S130 / S150 on this chip), at most 15 min, never ≥ 95 C; the hot gate is checked after the warm-ups. **Readings: M9-S185's,** per condition over two passes, with 12 prompts: "varies" both ≥ 3, "repeats" both ≤ 1, else "partly"; R1 control (Q4_0 hot varies, else "no reading: the control did not vary"); R2 "F16 varies when hot" / "F16 repeats when hot" / "partly"; R3 reported. Validity V1-V4 as S185 (threads 4, 17 layers, start temperatures, complete records). **Meaning (fixed now):** R2 "varies" → the 8 Elite's finding holds on a second chip and model, with identical weights; "repeats" → reported as is, no claim that dequantization is required. **Driver and scorer:** S185's (`bench/nd_s185_run.py`, `bench/nd_s185.py`) given chip, model, prompts, repeats and thresholds as parameters with tests and mutation checks, written before any call. **Slot:** SM8650 after M9-S193, about 3 h*.

### M9-S194 run note 1 (S, code and driver; 14:53 laptop clock, BEFORE any M9-S194 call)
- **Code.** `bench/nd_s194.py` (runner and scorer) reuses S185's arm names, `parts`, `varying`, `level` (3 / 1, asserted unchanged), `SAFE_C` and `BoardOps`, with this amendment's constants in one place (models, `nd_stress_ids.json`, 12 x 10, warm-ups 2, hot 65.5 C, cool 35.1 C, threads 4, layers 17). S185's own files are not edited (so no S185 reading can move). Calls go through `bench.nd_stress.run` (ST-1's caller, token ids, 16 answer tokens), as M9-G5e. Tests `tests/test_nd_s194.py` (13 pass; S185 and G5 tests still pass, 54 in all). Mutations, each caught: HOT_C 65.5 -> 60 (2 fail), cool-gate check removed (1), LAYERS 17 -> 16 (5), token record with log-probabilities (1).
- **Two readings of the amendment's wording, fixed now (the more literal one taken).** (1) V3 for cool arms checks the **gate reading** (the cpu_max_c that passed the 35.1 C gate just before the start, `gate_c`), because the amendment defines cool by that gate; the reading after the warm-ups is recorded beside it and reported, not gated. Hot arms: the reading after the warm-ups and top-up must be >= 65.5 C and < 95 C. (2) The hot top-up passes use ST-1's 12 prompts (the arm's own prompts, rows discarded), where S185 r3 used its own 20. Every arm, hot or cool, waits for the cool gate first.
- **Reported, not validity:** the cap line (`nd hmxcap: ...`) per arm, expected in C arms only; token-only varying counts per D arm (log-prob-only differences, Shubham's 27 Nov rule).
- **F16 file.** Added to `bench.board.CANDIDATES` (sha256 17fc197b..., re-checked on the laptop copy now). Pushed by the driver only after the S195 chain ends, only if the board lacks it, with a free-space check; nothing deleted.
- **Driver** `results/nd/run_m9_s194_sm8650.sh`: waits for the S195 chain and S193; SM8650 and pin-hmxcap hash checks; map check (not counted: "not run: F16 1B does not map on v75" if layers or HTP0 buffer fail; a start error stops the driver instead); 12 arms in the registered order; `python -m bench.nd_s194 read` at the end.

## Amendment M9-S195 (SM8650, S; builds on S's laptop): which part of PR #32582 brings the reduction? Bisection along the PR's own commits (registered 2026-11-27 13:11 laptop clock, before any build or call; Shubham: "build the p-a packages ... build them here only", task P-a)
**Why, and a confound found while preparing it.** The PR head (1f17b366a) is 18 commits on top of upstream master **abca69200 = tag b12723** (25 Nov), while our pin is 99b95488c (b11371). So M9-S189/b/c ("the PR reduces the variation") compared the pin with *the PR plus every master change between b11371 and b12723*. Master was last tested at a mid-November commit (M9-S59, "persists on the newest master"); b12723 itself never. M9-S191/S192 removed the HMX-queue changes as the cause. This run first asks whether **master b12723 without the PR** already reduces it, then walks the PR's commits.
**Packages (built on S's laptop with `bench/nd_build_m3.sh`, v0.8 image by digest e39e5e9c… as the PR head package, preset arm64-android-snapdragon-release, `HF_UI_VERSION=b12723` for all so the embedded web-UI is the same in every package; full clones of each commit):**
- **S195a `pr-abca69200`** = master b12723, none of the PR.
- **S195b `pr-e17f76366`** = + PR commit 1 ("add DMA pipeline, htp_tensor_read, and cache/mdev cleanup").
- **S195c `pr-d8b42399c`** = + PR commits 1-4 (graph lowering/fusion, host kparams solver, INT-HMX W8A8 matmul).
- The PR head is the existing `rewrite-1f17b366a` (M9-S189b/c: 1-3 of 12 prompts varying).
**Screen:** `bench.nd_rewrite_screen`, M9-S191's arms and calls unchanged (P_a Q_a Q_b P_b, 120 calls of ST-1's 12 prompts, P = pin 99b95488c, Q = the package), SM8650 four threads, 35.1 C start gate. Validity as S191 (build commit in the lane log, 29/29 layers, threads, one slot at 4096, no cap line).
**Reading per package (`reading_s195`, fixed now from S189b/c and the pin, not from any new data):** with both pin arms varying (≥ 2 prompts), **"like the PR"** if both Q arms have ≤ 3 of 12 prompts varying (the PR head gave 1-3), **"like the pin"** if both have ≥ 9 (the pin gives 12), else **"between"**; invalid or a pin arm not varying = "inconclusive". Tests `tests/test_nd_rewrite_screen_s195.py` (2; mutation `LIKE_PR_MAX` 3 -> 4 fails both); earlier S189/S191 tests unchanged (12 pass).
**Meaning (fixed now).** S195a "like the PR" → the reduction comes from upstream master between our pin and b12723, not from the PR; the paper's PR paragraph is corrected to say so (and further bisection, along master, is a new registration). S195a "like the pin" → the PR causes it; then S195b/S195c locate it: the first package that reads "like the PR" bounds the responsible commits from above, the last "like the pin" from below. **Next points (fixed rule):** if the bound spans more than one commit, the next package is the commit halfway between them (rounded down), registered by a note "M9-S195<x> build commit: <sha>" before its build; at most three more points. "Between" counts as neither bound and is reported.
**Run notes required by the runner (commits fixed now):**
M9-S195a build commit: abca6920035ed77c1d80eaf23d066e9d3a7c5b23
M9-S195b build commit: e17f76366f156d06616cb2dd0747e4ffcd40ab2b
M9-S195c build commit: d8b42399c3a4dd6a91428bc47a39bd44c4000299
**Driver:** `results/nd/chain_s195_sm8650.sh`: waits for M9-S193 to end (no Docker beside a board run), builds the three packages in order, quits Docker, stages each on the SM8650 (every board sha256 = MANIFEST, `--version` = the commit; deletes nothing), 10 min, then the screen. A package that fails to build is recorded "not buildable" with its log, not retried silently. **Slot:** builds about 20:30 to 02:00*, screens about 02:00 to 07:00* (28 Nov); M9-S194 moves after them.

### M9-S196 run note 1 (G, claim; fixed 2026-11-27 14:5x laptop clock, BEFORE any M9-S196 call)
- **M9-S196 claimed by G** (SM8750 1d9c8f40), S's queue (TASKS 13:03 / 13:12: G5d, then S196). G5d ended 13:28; board idle and cool (cpu_max_c 33.0 C at 14:38), no model process. Dry run: A_a (`-c 2048`, 1 client), B_a (`-np 2`, 1 client), C_a, C_b (`-np 2`, 2 clients), B_b, A_b; HMX cap (`nd_m3/pin-hmxsel`, on the board); 200 calls per client. S's command unchanged: `bench.nd_queue_followups matched-context --run-id M9-S196 --serial 1d9c8f40 --out results/nd/m9_s196_sm8750 --execute` (`results/nd/queue_g_sm8750_v32.sh`).
- **M9-S196 run note 2 (G, 14:5x, before any call):** the first start (14:40) stopped at 14:42:17 in the runner's cool wait with "missing CPU temperature": the SM8750 had dropped off USB (`adb devices` empty, not in the USB device list, adb server restarted). No call was made; the folder (only `requests.json`) is set aside as `results/nd/m9_s196_sm8750.aborted_1442` (+ `.out`), not deleted. `queue_g_sm8750_v33.sh` waits for the board on adb, 600 s, then runs S's command unchanged into `results/nd/m9_s196_sm8750`.

### Post-hoc analysis A1/A2: how far a changed reply travels in the agent (S, 2026-11-27 16:56 laptop clock; POST HOC, no new run)
`python -m bench.nd_agent_spread` on M9-S93 (8 Gen 3) and M9-S95 (8 Elite) tick files (`results/nd/m9_agent_spread/spread.json`); tests `tests/test_nd_agent_spread.py` (5 pass; mutations: counting runs that include reply ticks, and never updating the last reply tick, each fail; counting actions under a replayed rule fails the 5th).
- **Deployed (hybrid) rule, default vs default:** 8 Gen 3 reply-change ticks 86; input-difference ticks 0; decision-difference ticks 6 (4 at a reply-change tick, 2 carried, lags 1 and 2, `dev_C05` ticks 203-204). 8 Elite reply-change ticks 78 (= the scorer's 73 aligned + 5 misaligned); input-difference ticks 5, each exactly 1 tick after a reply change (lags 1,1,1,1,1); decision ticks 5 (2 carried, lags 1 and 2). No episode ends with a difference on either chip.
- **Replayed rules (top cause / top 3 only):** model wins: 8 Gen 3 56 ticks (32 carried, longest run 4), 8 Elite 30 (7 carried, longest 2); belief only: 0 and 0. Fix vs fix: 0 at every level on both chips.
- **Limits:** post hoc; a replay keeps the saved prompts, so it cannot show inputs diverging under a model-wins agent. Drafts: a "How far a change travels (post hoc)" paragraph in Consequences/Agents. Abstract not edited (Shubham's verbatim text).

## Amendments M9-S197 to M9-S203: the weakness-closing queue (registered 2026-11-27 17:16 laptop clock, BEFORE any call of any of them; Shubham: "ok queue evrything and send the queue to gagan")
Common to all: commit before run; a driver and any new code are committed with a run note before that run's first call; a run that cannot start is "not run: <reason>", never a negative; temperatures from `bench.board temp`; 95 C safety stop everywhere; garbage counts as odd and is reported per arm; any odd cap call is also reported by whether a token changed (Shubham, 27 Nov). **H3 is not registered:** its question (the 8 Gen 3 heat effect as a registered primary) is already answered by M9-S167 (80 blocks, whole-block primary, p = 5e-8). **H1 (fan / cold pack)** waits for hardware and is not registered.

### M9-S197 (H2): heat with rest time held equal (S197a SM8650 S; S197b SM8750 G)
**Why.** In M9-S125/S130/S150/S167 "hot" means "no cooling wait", so heat and NPU idle time differ together. Here both conditions get the **same idle gap**; only a CPU heater differs. M9-S98b showed a CPU heater cannot bring the 8 Elite's NPU zone to 78 C safely, so this run does not chase a target: it keeps the heater on through the gap **and the block**, with a lower thermostat, and checks that the conditions actually differ in temperature.
**Design.** Default threads (4 / 6), pinned 99b95488c (`board.DEVICE_PKG`), Llama 3.2 3B (5aa3ece5...), ST-1's 12 prompts (`nd_stress_ids.json` a3fc2c53...), ONE server for the run, 30 blocks of one pass (12 calls), each **W** or **R** by `numpy.random.default_rng(197).permutation` of 15 W + 15 R. Before **every** block: an idle gap of exactly 180 s with no model call. **W:** a board CPU heater (2 `yes` processes; thermostat off at cpu_max_c >= 75.0 C, on below 70.0 C, polled ~2 s) runs from the gap's start to the block's end. **R:** nothing runs. Safety: heater off and the run stops at cpu_max_c >= 90.0 C (the block is kept and marked). **Step 0 (no model call):** a 10-min heater check; if cpu_max_c reaches 90 C, "not run: the heater is unsafe on this board".
**Validity.** >= 27 of 30 blocks complete (12 ok calls); **manipulation check:** median block-start cpu_max_c of W minus R >= 8.0 C, else "no reading: the heater did not separate the conditions"; threads and 29/29 layers in the lane log.
**Reading (primary, the only one).** `score125` with W as H and R as C: "**heat causes it with rest time held equal**" if W blocks have more odd calls than R (Fisher one-sided p < 0.05), else "**no heat effect at equal rest**". Secondary (reported): odd share vs block-start temperature (logistic), and the first 4 calls of each block. **Limit stated now:** W blocks also carry CPU load; M9-S131 / S134 found "no load effect" of a CPU llama-server load on both chips, which is cited, not re-tested. **Slot:** SM8750 after M9-S196 (~2.5 h*); SM8650 28 Nov after M9-S194 (~2.5 h*).

### M9-S198 (S2): the 8B under the hot back-to-back stress test, both chips (S198a SM8650 S; S198b SM8750 G)
**Design: M9-G5b's** (D_a C_a C_b D_b, 300 calls each of ST-1's 12 prompts, one start per arm, no cooling, 90 C pause) with `Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf` (CANDIDATES sha); cap = `nd_m3/pin-hmxcap` with `ND_HMX_NHVX=1`; default threads 4 / 6. **Map check first (not counted):** 33/33 layers with a nonzero HTP0 buffer, else "not run: 8B does not map on v75/v79". **Storage:** the SM8650 has 4.7 GB free on /data (read now), less than the 5.05 GB file: per Shubham's standing rule (21 Nov) files are pulled and sha-checked on the laptop before any board deletion, and each deletion is listed in a run note. **Reading:** `python -m bench.nd_g5 read <dir> 33 <threads>`, G5's rule. **Meaning:** "the cap repeats" extends the fix's hot test to 8B on that chip. **Slot:** SM8750 after S197b (~3.5 h*); SM8650 28 Nov evening (~3.5 h*).

### M9-S199 (S5): M9-S194 on the 8 Elite (SM8750, G)
**Design: M9-S194's**, with the 8 Elite's constants: serial 1d9c8f40, default 6 threads, `nd_m3/pin-hmxcap` v79 (29fde96d6) with `ND_HMX_NHVX=1`, hot gate 74.5 C (M9-S185's), cool gate 42.0 C (`COOL_C_SM8750`), 17 layers. Same files (Llama 1B Q4_0 e98128a5..., F16-from-q4 17fc197b...), readings R1-R3, validity V1-V4. **Meaning:** a second model for F16 on the 8 Elite (after Gemma 3 1B, M9-S185 r3), with identical weights. **Slot:** SM8750 after S198b (~3 h*).

### M9-S200 (S3 + K-quant): what users download, and a K-quant (SM8650, S)
**Why.** Nearly every llama.cpp result uses our pure Q4_0 recipe. Per `reports/phase0b_board_setup.md`, the pinned backend accepts Q2_K-Q6_K, Q4_1 and others on the NPU, so K-quants are testable. **Files:** (a) the community `Llama-3.2-3B-Instruct-Q4_0.gguf` (bartowski, 1,921,909,280 B; Q6_K output, three Q4_1 `ffn_down`), already on the board under `geniex/models/`; its sha256 is read and added to CANDIDATES in the run note; (b) `Llama-3.2-3B-Instruct-Q4_K_M-from-q4.gguf`, made from our Q4_0 by the pinned host `llama-quantize --allow-requantize ... Q4_K_M` (as M9-S194's F16), sha in the run note. **Design per file: M9-G5b's** (D_a C_a C_b D_b, 300 calls, hot back to back, 4 threads). The lane log's offload line and the tensor types (`bench.gguf_types`) are recorded; layers not all on the NPU are reported, not a stop. **Reading per file:** G5's rule (`nd_g5 read <dir> 29`). **Meaning:** "varies at the default and the cap repeats" for (a) means the result holds for the file users download; for (b) for a K-quant. **Slot:** SM8650 28 Nov after S197a (~3 h*).

### M9-S201 (D2): guard v2 on the 8 Gen 3 (SM8650, S)
**Why.** M9-S183 read "partial" on the 8 Gen 3 because the canary was sent before the race had started; M9-S184 read "works" on the 8 Elite. **Design: M9-S183's** (arms, fix kit, readings, validity) with two changes: (1) the canary is the prompt whose first change came earliest, by median call index, across M9-S183's D_a and D_b (computed by that rule from the committed rows and named in the run note before any call); (2) in addition to the check before each block of 20, one check runs the first time cpu_max_c reaches 60.0 C in a session. **Reading:** M9-S183's ("works" / "partial" / "does not work") on this run; reported beside S183 (v1). **Slot:** SM8650 28 Nov after S200 (~4 h*).

### M9-S202 (D3): calibrate on day 1, predict day 2 (both chips; S202a SM8650 S, S202b SM8750 G)
**Why.** The margin law held forward with per-chip constants; a tool that fits them on the device turns that into a usable procedure. **Design.** Default build only (no wait patch). Day 1: one session of 300 ST-1 calls from a cool start (<= the chip's cool gate) into the hot plateau; fit `P(changed) = sigmoid(a + b (T - 60) / 10)` on its calls (T = cpu_max_c at the call, changed = differs from the prompt's modal record of the session). Day 2 (>= 12 h later, cool start): the same session; predict the changed calls in temperature bins of 10 C. **Reading:** "the calibrated law predicts the next day" if every bin with >= 20 calls is inside max(2 SD, 15 calls); else "partly" (>= half the bins) or "does not predict". **Slot:** both chips, day 1 28-29 Nov, day 2 the next day (~1.5 h + 1.5 h*).

### M9-S203 (A3): a public multi-step agent benchmark (SM8650, S)
**Why.** Our only agent is our own boiler monitor, whose checked layers absorb most changes. **Design.** ALFWorld (text environment on the laptop, its eval split `valid_unseen`, the first 20 games by id), a ReAct-style prompt with Llama 3.2 3B on the NPU lane, greedy, at most 30 steps per game, prompt <= 4,096 tokens. 5 runs at the default and 5 with the cap (`pin-hmxcap`, `ND_HMX_NHVX=1`), order D C C D D C C D D C, cooling between runs as M9-S193. **Measures:** per game and pair of runs, the first step at which the actions differ; the share of games whose trajectories ever split; the spread of success over runs. **Reading:** "a changed answer changes the agent's path" if >= 3 of 20 games split under the default and none under the cap; "no split" if none split under the default; else "partly". **Limit stated now:** the 3B's ALFWorld success is likely low; the split measure does not need success. If the harness is not ready by 30 Nov 12:00, "not run: harness not ready". **Slot:** SM8650 30 Nov (~1 day*).

### M9-S197 / S198 / S199 run note 1 (S, code and drivers; 17:19 laptop clock, BEFORE any call of any of them)
- **M9-S197:** `bench/nd_s197.py` (plan seed 197: W W R R W R R W R W W W W W R R W R R R R W R R R W R W W W; scorer reuses `nd_s125_129.score125` with W as H, R as C; manipulation check 8.0 C; >= 27 / 30 blocks; threads and 29/29 layers). Tests `tests/test_nd_s197.py` (4 pass). Mutations, each caught: separation 8 -> 7, completeness 27 -> 25, W/R swapped, seed 197 -> 125. Driver `results/nd/run_m9_s197.sh sm8650|sm8750` (step 0 heater check; the only trap kills `yes` on the board, never llama-server).
- **M9-S198:** driver `results/nd/run_m9_s198.sh sm8650|sm8750` = M9-G5d's arm loop unchanged, with the 8B, chip constants, a 33/33-layer map check and a push-only-if-room model step (no deletion). Scorer `nd_g5 read <dir> 33 <threads>` (existing, tested).
- **M9-S199:** `bench/nd_s194.py` gains `CHIPS` (sm8650 = S194's constants, unchanged default; sm8750 = 74.5 / 42.0 / 6) and `--chip` on run and read; the hot top-up takes the chip's gate. Tests: 15 pass (2 new); mutations: sm8750 hot gate 74.5 -> 65.5 fails one, top-up ignoring the chip's gate fails one. Driver `results/nd/run_m9_s199_sm8750.sh` = S194's driver with the 8 Elite's constants; G supplies F16_SRC (remade with the pinned host `llama-quantize --allow-requantize <q4> <f16> F16`; the driver refuses any file whose sha256 is not 17fc197b...).
- **Queues:** SM8750 `results/nd/queue_g_sm8750_v34.sh` (after v33 / M9-S196): S197b, S198b, S199. SM8650: S197a armed behind M9-S194.

### M9-S184 read by S (17:21 laptop clock) and drafts
`python -m bench.nd_s183 read results/nd/m9_s184_sm8750 6`: valid (V1-V5); **"G1: the guard works; G3: the guard works; 3 canaries detect earlier; no false alarms in 10 checks; the default varies; the kit's fix holds"**. G1 switched at check 2 in both passes (11 prompts varying before the switch, 0 after); G3 at checks 1 and 2 (0 and 10 before, 0 after); G1c 0 alarms in 10 checks; D 20 / 20 prompts varying; C 0. Drafts: the guard placeholders filled; the limitations line separates the canary-policy test ("partial" on both chips) from the released program (S183 "partial", S184 "works"). Also corrected: M9-S167's whole-block result is its registered **primary** (the drafts called it secondary).

### M9-S200 / S201 / S202 run note 1 (S, code and drivers; 17:32 laptop clock, BEFORE any call of any of them)
- **M9-S200.** Driver `results/nd/run_m9_s200_sm8650.sh` (waits for S197a): file a reached through a symlink `/data/local/tmp/llm/Llama-3.2-3B-Instruct-Q4_0-bartowski.gguf` -> `/data/local/tmp/geniex/models/Llama-3.2-3B-Instruct-Q4_0.gguf` (nothing copied or deleted); both files must be in CANDIDATES with the sha the board reports, else it stops before any call (S adds them in a later note). **File b source:** the laptop's 3B Q4_0 is `dace5753...`, not the registered `5aa3ece5...` (known since M9-S93's note), so it is **not** used; `results/nd/build_q4km_s200.sh` pulls the board copy after M9-S193 ends, checks it equals 5aa3ece5..., waits until Docker is not running (after the S195 builds), then runs the pinned host `llama-quantize --allow-requantize ... Q4_K_M` at nice 19. Storage: if /data lacks room for file b the driver stops (no deletion).
- **M9-S201.** Canary by the registered rule on M9-S183's D_a / D_b (first call differing from the fix reference, per prompt, median over the two arms): **prompt 17** (call 17 in both; next 18, then 11 at 21); v1 used prompt 0. Runner `bench/nd_s201_run.py` (calls one at a time; a temperature reading before each call until the 60 C check has run once; rows carry `after_switch`, events `trigger`). Scorer `bench/nd_s201.py`: M9-S183's r1 / r2 and constants; **adaptation fixed now:** sw_check counts checks (block and temperature) in session order, and before / after the switch is read from `after_switch`, since a check can now fall inside a block. Tests `tests/test_nd_s201.py` (6 pass; S183's 45-test set still passes). Mutations, each caught: canary 17 -> 0, 60 C -> 95 C, the once-per-session flag removed, before/after by block number (caught by the added mid-block test; the first version of the tests missed it). Driver `results/nd/run_m9_s201.sh` = S183's with only the runner, scorer, folder and heading changed (diff checked).
- **M9-S202.** `bench/nd_s202.py` (per-call temperature = latest reading at or before the call; changed = differs from the prompt's modal record, first 2 calls set aside; logistic fit by Newton steps). Independent check of the fit: scipy Nelder-Mead on the same simulated 3,000 calls gives b = 2.07402 both ways (relative difference 8e-9). Tests `tests/test_nd_s202.py` (5 pass); mutations caught: sign of the link, minimum bin 20 -> 10, failed calls counted. Driver `results/nd/run_m9_s202.sh <chip> day1|day2` (day 2 waits >= 12 h after day 1's last row).
- **Not built now (and why):** the Pixel runner rebuild and any package build need Docker, which waits until no board run is in progress (laptop rule); the ALFWorld harness (M9-S203) waits on its package install (separate venv `~/alfworld-venv`, so the project's .venv is untouched).

## Amendment M9-S204 (SM8650): serialize NPU admission under two-client demand

Registered 27 Nov 2026 (IST) before any S204 calls. Owner S. Take the first safe handoff after S197a, ahead of later discretionary work. Same 3B, prompt file, cap package, thread count, cooling and lane checks as S186. Keep two slots and 2,048 tokens per slot in every arm. Five passes over 20 prompts per client, client B rotated by ten as in S186. Use paired arrivals: each wave offers one request per client at the same time and the next wave waits for both replies. Compare O_a Q_a Q_b O_b. O dispatches both requests. Q admits one request at a time, alternating which client enters first by pair index. Use the existing S186 thermal stop. Log pair index, offered, sent and reply timestamps, and CPU temperature. This is a fixed paired-burst trace whose inter-wave interval follows completion. Report results for that trace.

Validity: 100 answered rows per client per arm, with all 98 scored replies present after setting aside the first two calls per client. Paired arrival logs match, both O arms have at least 80% observed HTTP overlap and both Q arms have zero. Primary: text differs from each prompt's own modal reply within each client and arm. If both O arms vary and both Q arms score zero odd replies, read "serialized replies repeat"; if both O arms vary and either Q arm has an odd reply, read "serialized replies still vary". Otherwise the experiment is inconclusive. Report numerical records separately, plus answered requests per second and p95 offered-to-send and offered-to-reply latency per arm. Estimated board time 3–5 h. Claim the slot under TASKS §1 before counted calls. Preview with the command below and add `--execute` only after handing off the slot.

```sh
env -u PYTHONPATH .venv/bin/python -B -m bench.nd_queue_followups admission --run-id M9-S204 --serial ab8f6592 --out results/nd/m9_s204_sm8650
```

## Amendment M9-S205 (laptop then SM8750): streaming garbage detection and recovery

Registered 27 Nov 2026 (IST) before any new calls. S205a owner S; S205b owner G. Freeze the visible marker at four consecutive literal @ characters, including across streaming-chunk boundaries. S205a replays saved M9-41 stock D_s1 and both fixed arms, and separately replays the S149 stock/cap arms. These are previously inspected data. Report trigger counts and how many markers begin in the first 32 characters as a character-position proxy. The offline gate is at least 20 stock matches in D_s1, at least 10 in S149 stock, zero matches in the 1,000 M9-41 fixed and 200 S149 capped replies. Gate qualifies the pilot on these GSM8K prompts. It does not measure independent sensitivity, streaming latency, or false-positive risk outside the workload. Use `python -B -m bench.nd_s205_replay`.

S205b is queued after the owner completes v34 and after S205a passes and the live driver is reviewed and registered. Use the frozen S149 GSM8K set, 3B Q4_0, stock and pin-hmxsel HMX-cap packages verified on the 8 Elite. Before counted calls, verify offload, the unchanged prompt and scoring path, marker detection across streamed chunks, and cancellation plus server shutdown before switching packages. Scope: one NPU request in flight; no simultaneously resident stock and capped server. Compare stock streaming to completion, stock streaming with early stop and one capped retry on marker, and always-capped streaming, with two 100-question passes per policy and counterbalanced order. Predeclare the exact cooldown, arm order, validity and reading in the live driver note before opening a counted session. Log time to marker and stop, all package transitions, failed retries and malformed outputs. Report exact-match correctness, end-to-end time per correct answer including cancellation, restarts and retries, and false aborts on the frozen ordinary-text controls. A stock arm without visible bursts gives an inconclusive recovery comparison. Report silent answer variation separately. Pilot budget 2–3 h, restart cost may extend it.

### M9-S205a replay result (27 Nov 2026, IST)

Marker gate passed. M9-41 stock D_s1 had 297 matches in 500 replies, with 159 marker starts before character offset 32. The two fixed arms had 0 in 1,000. S149 stock had 38 matches in 200 replies, with 31 marker starts before character offset 32. The capped arms had 0 in 200. This allows S205b driver preflight. No streaming or retry times were measured in the replay.

### M9-S203 run note 1 (S, harness and driver; 18:56 laptop clock, BEFORE any model call)
- **Harness** `bench/nd_s203.py` under `~/alfworld-venv312` (Python 3.12.12, alfworld + textworld 1.7.0 via uv; on Python 3.13 TextWorld's text generator fails at reset with `NameError: name 'r' is not defined` inside `eval`, so 3.13 is not used; the project's .venv is untouched). Data: `alfworld-download` to `~/alfworld-data`. The 20 games = the first 20 solvable `valid_unseen` games by sorted path (ALFWorld's own filters); the first is `look_at_obj_in_light-AlarmClock-None-DeskLamp-308`.
- **Fixed now (details the amendment left open):** prompt = one user message: an instruction line, the game's intro text, the last 8 (command, response) pairs, the admissible commands; answer cap 24 tokens; the reply's first line, stripped of "> " and a final ".", is the command (not forced into the admissible list; a non-admissible command gets the game's "Nothing happens."). Calls: `/v1/chat/completions`, temperature 0, seed 0, no prompt cache, date pinned (26 Jul 2024).
- **Checks before any model call:** tests `tests/test_nd_s203.py` (5 pass; mutations caught: split threshold 3 -> 2, history 8 -> 9, ignoring a finished game). Smoke on the real games without a model (always the first admissible command): games play, ~1 s per game, prompts ~1,400-1,500 characters. **The game is deterministic:** replaying the same command sequence on 5 games gives identical responses, so a split between runs comes from the model's replies.
- **Driver** `results/nd/run_m9_s203.sh`: runs D1 C1 C2 D2 D3 C3 C4 D4 D5 C5; cool gate before each run; lane check (4 threads; cap line in C runs only); "not run: harness not ready" if 20 games are not found; deadline 1 Dec 20:00.

### M9-S203b: the ALFWorld agent on the 8 Elite (SM8750, G) (registered 2026-11-27 19:11 laptop clock, BEFORE any call; Shubham: "queue things in gagan also his queue is very short")
**Why.** The 8 Elite is the chip with the highest default rate; M9-S203 on the 8 Gen 3 alone could miss splits that the 8 Elite shows (or the reverse). **Design: M9-S203's, unchanged** (same 20 games, game-list sha256 552e8192...; same prompt, caps, call settings, harness `bench/nd_s203.py` under Python 3.12; runs D1 C1 C2 D2 D3 C3 C4 D4 D5 C5), with the 8 Elite's constants: serial 1d9c8f40, default 6 threads, cool gate 42.0 C, `nd_m3/pin-hmxcap` (v79) with `ND_HMX_NHVX=1`. **Garbage:** "@" bursts at six threads are expected at the default (M9-S192e, G5d); a garbage reply is played as the command it is (the game answers "Nothing happens.") and counted as part of the path, and the per-run garbage count is reported beside the reading. **Reading: M9-S203's** (>= 3 of 20 games split under the default and none under the cap; "no split"; else "partly"), read separately from M9-S203; never pooled. **Setup:** `zsh bench/setup_alfworld.sh` on G's Mac (checks the game list). **Driver:** `results/nd/run_m9_s203.sh sm8750` (same file as S203; the chip argument picks the constants; checks the game-list sha256). **Slot:** SM8750 queue v35, after M9-S202b day 1 (~6-8 h*).
- **Run note 1 (same time, before any call):** M9-S203's driver now takes the chip (default sm8650, unchanged) and checks the game list's sha256 as well as its count; `bench/setup_alfworld.sh` written and run on S's laptop ("ALFWorld ready: 20 registered games").

### M9-S195 run note 1 (S, 2026-11-27 19:27 laptop clock, before any build or call): builder changed to G
Shubham, 27 Nov evening: "push the build requests to gagan". The three packages are now built by **G on his Mac** with the registered recipe, unchanged: `bench/nd_build_m3.sh <sha> <label>` with `ND_IMAGE` = v0.8 by digest (e39e5e9c...), `HF_UI_VERSION=b12723`, the same commits (M9-S195a/b/c build commit lines above). Packages go to `results/nd/packages/<label>.{tar.gz, tar.gz.sha256, MANIFEST.sha256, BUILD_RECORD.txt}`. The old chain was stopped at 19:27 before any build; `results/nd/chain_s195_sm8650_v2.sh` replaces it: after M9-S193 ends it pulls every 5 min, uses a package only if the tarball's sha256 equals its .sha256 file and every file equals the manifest, and builds here (old recipe) any package still missing at 28 Nov 00:30. Staging, the 10-min gap, the screen and the readings are unchanged. Builder (G / S) is recorded per package from its BUILD_RECORD; a package built by either is the same registered input.

### M9-S193 result (S, read 20:36 laptop clock)
**Valid** (D pair reply text differs on 81 / 3,559 aligned ticks = 2.3 % >= 1 %; every arm 18 / 18 lanes files with threads 4 and the cap line in C only; aligned >= 99.9 %; 0 unusable calls; date pin honoured: "26 Jul 2024"). **Reading 1: "with the cap the agent repeats itself"** — C_a vs C_b: 0 reply, 0 rank-1, 0 top cause, 0 top 3, 0 state / escalation / triage / actions / facts, under every replayed rule. D_a vs D_b: replies 81, rank-1 3, top cause 2 (hybrid), actions 2, state / escalation 0; model-wins replay top 3: 32. D_a vs C_a: replies 68, top cause 4, actions 4. **Cost (reported):** episode wall time C 2,190 + 2,214 s vs D 2,082 + 2,094 s (x1.055); median per episode 95.5-96 vs 90 s (laptop-side agent; model calls on the board). Drafts: agent table rows "8 Gen 3 default again" and "8 Gen 3 HMX cap (the released fix) 0 / 0 / 0 / 0", and one sentence in Consequences / Agents.

## Amendment M9-S195a (pointer only: the design, readings and build commit are in "## Amendment M9-S195" above; added 21:07 so `nd_queue_followups.verify_committed_registration` finds the run id, as G did for M9-S192e; no change to the design)
## Amendment M9-S195b (pointer only, same as M9-S195a)
## Amendment M9-S195c (pointer only, same as M9-S195a)
**M9-S195 run note 2 (S, 21:07, before any M9-S195 call):** the chain's first S195a screen (21:02) stopped in the runner's registration check before any server start or call (no output folder was made): the run id needs its own `## Amendment M9-S195a` heading. Pointer headings added above; the chain is restarted and screens S195a first (package a re-checked against its manifest and re-staged with board sha checks).

**M9-S195 run note 3 (S, 21:44):** **S195b `pr-e17f76366` and S195c `pr-d8b42399c`: not buildable** (G, 21:11 / 21:14; records `results/nd/packages/pr-e17f76366.BUILD_FAILED.txt`, `pr-d8b42399c.BUILD_FAILED.txt`). Commit 1's DSP code calls `htp_tensor_mdev_rows_per_chunk`, which no commit of the PR defines (the call is gone by commit 14, 99f2676e6); commits 1-4 use `htp_binary_kernel_params` fields that first appear at commit 6 (16f9485c4). So the PR's commits do not build one by one, and the registered "halfway" rule cannot pick buildable points. **Decision deferred until S195a reads** (per the amendment's meaning: if S195a reads "like the PR", PR bisection is moot and the next step is along master; only if "like the pin" are new PR points needed). The chain is stopped after S195a's screen (it would otherwise wait for b / c until 00:30 and fail to build them here), so M9-S194 follows at once. **M9-S200 file b:** S's build (20:53) sha256 cb86f38de3c32274c2a38960bae448d51eab4e283ac86eb3391b24d69e45952f, 2,019,377,376 B = G's (19:5x): equal; added to CANDIDATES.

**M9-S194 run note 2 / M9-S195 run note 4 (S, 21:45):** a stop job meant to end the S195 chain after S195a's result matched the chain's earlier 21:02 error line and stopped the chain shell at 21:44, while the S195a screen was cooling between P_a and Q_a. The screen itself (its own process) kept running; no S195a row is lost. With the chain gone, the M9-S194 driver went on to its file checks (1B Q4_0 board sha equal, 21:44:32); S stopped it and the queued M9-S197a driver before any push, server start or call (no F16 on the board). Both now wait behind the screen process itself (`results/nd/after_s195a_sm8650.sh`). No design change.

### M9-S195a result (S, read 22:45 laptop clock)
Runner reading (`reading_s195`): **"like the pin"**. P_a / Q_a / Q_b / P_b: 12 / 12 / 12 / 12 prompts varying; odd 104 / 105 / 105 / 105 of 120; text-varying 5 / 9 / 8 / 9; failed 0, garbage 0; medians 3.23 / 3.18 / 3.14 / 3.23 s. Valid: lane logs P `build 11371 (99b95488c)`, Q `build 12723 (abca69200)`, 29/29 layers, 4 threads. Package from G (pr-abca69200, tarball cedff8f6..., 144 / 144 files; staged 22 files with board sha256 = manifest, `--version` abca69200). **Meaning (fixed in the amendment):** the PR causes the reduction; master between our pin and b12723 does not. The M9-S189 confound is closed in the PR's favour; the drafts' PR paragraph now says so. **Next (amendment):** S195b / S195c would locate it within the PR, but both are not buildable (run note 3); new points need a decision (see TASKS / the report to Shubham), not taken here.

## Amendment M9-S196r (SM8750, G): resume of M9-S196 after its 20:23 USB drop (registered 2026-11-27 22:58 laptop clock, before any S196r call; Shubham: "resume 196")
As M9-S187s for M9-S187r: runs only **C_b, B_b, A_b** (C_b from call 0) in a new folder `results/nd/m9_s196r_sm8750`, with M9-S196's design unchanged (10 repeats = 200 calls per client, pin-hmxsel cap, pause rule 60 C); the summary takes A_a, B_a, C_a from `results/nd/m9_s196_sm8750` (C_a: clients 192 / 200 and 200 / 200 answered; the 8 missing rows are its last calls at the drop; `matched_result` needs >= 90 % answered). Readings and meaning: M9-S196's. Code: `RUNS`, `REPS_RUNS`, `RESUME_RUNS`, `PAUSE_RUNS` gain M9-S196r; test `test_s196r_resumes_s196_with_its_repeats` (mutation: wrong prior folder fails it); 11 pass; dry run lists C_b (2 clients), B_b, A_b at 200 calls per client. Command: `python -m bench.nd_queue_followups matched-context --run-id M9-S196r --serial 1d9c8f40 --out results/nd/m9_s196r_sm8750 --execute`. **Slot:** SM8750 first when it is back on USB (queue v36), then v34 and v35.

## Amendment M9-S195d (and M9-S195e): new points inside PR #32582 (registered 2026-11-27 22:58 laptop clock, before any build or call; Shubham: "yes but put it at the end")
**Why.** M9-S195a read "like the pin" (master b12723 varies on 12 / 12), so the reduction is the PR's own; S195b / S195c (commits 1, 1-4) are not buildable (run note 3). The registered "halfway" rule cannot pick a buildable commit, so it is replaced, for these points only, by: **the nearest commit to the halfway point that builds, and only commits that change backend code.** PR commits 16-18 change only tests, scripts and docs (e7761f80, 14876dc3, 1f17b366: "tests : ...", "update trace and run scripts", "README and developer docs"), so the head (18) is functionally commit 15.
- **M9-S195d = PR commit 14** `99f2676e6c99e089a1c3387d940b4daa1e377861` ("convert simple ops to dma-pipeline, F16, and warning/mdev cleanup"), the first commit after the known build blocker (commit 1's undefined DSP helper) is gone.
- **M9-S195e = PR commit 15** `bf459be305bb9270154334f8d292854e01331e63` ("add support for fusing MUL_MAT_NX with GLU ops"), run **only if S195d reads "like the pin"**: then 15 is the only backend change left between 14 and the head.
- If S195d reads "like the PR", the reduction lies in commits 1-14, which do not build one by one; reported as "within commits 1-14", no further point. "Between" is reported as is.
**Builds:** G, registered recipe (`bench/nd_build_m3.sh`, v0.8 by digest, `HF_UI_VERSION=b12723`), packages to `results/nd/packages/`; a package that fails is "not buildable". **Screen and reading:** M9-S195's, unchanged (`nd_rewrite_screen`, `reading_s195`). **Slot:** the **end** of the SM8650 queue (after M9-S203), ~1.7 h* each.
M9-S195d build commit: 99f2676e6c99e089a1c3387d940b4daa1e377861
M9-S195e build commit: bf459be305bb9270154334f8d292854e01331e63

## Amendment M9-S195e (pointer only: see "## Amendment M9-S195d (and M9-S195e)" above)

### M9-S194 result (S, read 2026-11-28 03:5x laptop clock): **no reading — invalid (V1 and V3 fail)**
- Ran 22:43-02:00 on the SM8650, all 12 arms, 120 / 120 ok rows each (V4 true), 4 threads, 17 / 17 layers on HTP0 (V2 true); cap line in the four C arms only, as expected.
- **V1 fails:** the capped F16 arms are not repeat-stable: Ch_a and Ch_b each have 2 of 12 prompts varying, all log-prob only (varying_tokens 0 in both). Capped Q4_0 (C4_a, C4_b): 0 / 12. So the reference for F16 is not defined by the registered rule.
- **V3 fails:** all four hot arms reached the 65.5 C top-up target (top-up end 65.5 / 65.5 / 66.7 / 65.9 C, 10-12 passes, 315-431 s), but the start reading taken right after the top-up, which V3 gates, was 56.2 / 57.0 / 58.1 / 57.4 C. The cause of the 8-9 C gap between the two readings is **not tested** and is not attributed here. Cool arms passed (gate 31.8-34.9 C).
- **Reported only (not a reading):** prompts varying of 12, a / b: D4c 9 / 10, D4h 11 / 12, Dhc 3 / 4, Dhh 5 / 10, C4 0 / 0, Ch 2 / 2 (log-prob only). Token-changing prompts: D4c 2 / 3, D4h 3 / 3, all F16 arms 0.
- Any rerun is a new registration (start-reading rule and F16 reference rule would have to be fixed first).

### M9-S197a result (S, 2026-11-28): **not run: the heater is unsafe on this board**
- Driver started 02:00:39 after S194; plan W W R R …; step 0 (10-min heater check, no model call) started at cpu_max_c 53.6 C and reached **92.3 C** (≥ 90 C registered limit) → "not run: heater unsafe" at 02:10:44, as registered. No model call. S197b (SM8750) is unaffected and runs in G's queue v36.

### M9-S200 run note 1 (S, 2026-11-28 03:5x laptop clock, BEFORE any M9-S200 call)
- **File a sha.** Read on the idle SM8650: `/data/local/tmp/geniex/models/Llama-3.2-3B-Instruct-Q4_0.gguf`, 1,921,909,280 B (= the size in the driver), sha256 `4d491003bf6b470e4d04233824c5c939b76d6c81974ba17a3ff207343e1d8e85`; added to `bench.board.CANDIDATES` as `Llama-3.2-3B-Instruct-Q4_0-bartowski.gguf` (the symlink name). It is the community file as found on the board; it is not compared with a download (no second source checked).
- **Board space for file b (standing rule: back up, sha-check, then delete).** /data has 2.2 GB free; file b needs 1,926 + 600 MB. Proposed eviction: `Llama-3.2-1B-Instruct-F16-from-q4.gguf` (2,479,595,328 B; S194 is done): board sha256 = laptop copy (`device/models/`) = CANDIDATES = 17fc197b…, checked 03:5x. **Not deleted:** Claude's `adb shell rm` was blocked by the tool's permission check; the deletion waits for Shubham's hand. Until then the driver stops at its file-b room check, before any call.
- **Start:** after the eviction, `WAIT_FOR=none-xyz-s200` (S197a ended without a call; S204 belongs to another session and has no driver here).

### M9-S200 run note 2 / SM8650 queue v1 (S, 2026-11-28 04:2x laptop clock, before any M9-S200, S202a, S195d call)
- **Eviction done** (Shubham, 04:1x: "follow the instruction I gave you earlier: backup, delete, load it again"): `Llama-3.2-1B-Instruct-F16-from-q4.gguf` removed from the SM8650 at 04:17 after the 03:5x check (board = laptop `device/models/` = CANDIDATES 17fc197b…); /data free 2.2 -> 4.5 GB. A later run that needs it re-pushes the laptop copy (sha-checked).
- **Order** (`results/nd/queue_s_sm8650_v1.sh`): M9-S201 (running since 03:59) -> M9-S200 -> M9-S202a day 1 -> M9-S195d (-> S195e only if S195d reads "like the pin", as registered) -> M9-S198a -> M9-S202a day 2 -> M9-S203. S195d/e move from "the end" into the >= 12 h gap before S202a day 2 so the board is not idle; no reading changes with the slot.
- **M9-S198a** needs the 8B (`Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf`), which is not on this laptop; the queue skips it (recorded) unless `EIGHTB_SRC` is given. When it runs, it first evicts `Llama-3.2-3B-Instruct-Q8_0-pure.gguf` (laptop copy `~/Downloads`, d91f61ab…) and `gemma-3-1b-it-qat-F16.gguf` (laptop copy `~/fieldmind-build/gguf`, d97c8071…), each only if board sha = laptop sha = CANDIDATES (laptop side checked 04:2x).
- S201's first start (03:58) stopped at its own clean-tree check on untracked pip build folders (`tools/ndguard/build/`, `ndguard.egg-info/`, not code); they were moved to the scratchpad, not deleted; restart 03:59, first log renamed `m9.void_0358.log`.

## Amendment M9-S194r (SM8650, S): rerun of M9-S194 with two validity rules fixed (registered 2026-11-28 05:2x laptop clock, before any S194r call; Shubham: "register it accordingly at the end ... make sure board dont go idle")
**Why.** M9-S194 gave no reading: V1 failed on log-prob-only differences between the two capped F16 arms (tokens identical), and V3 failed because the reading taken after the hot top-up was 8-9 C below the reading that ended the top-up (cause not tested). Both rules are fixed here **after seeing S194's data**; S194 itself stays "no reading: invalid" and is never re-read as the result.
**Design: M9-S194's, unchanged** (same files, package pin-hmxcap, 4 threads, ST-1's 12 prompts × 10, 2 warm-ups, 12 arms in the same palindromic order, cool gate 35.1 C and ≥ 10 min, hot top-up to 65.5 C at most 15 min, never ≥ 95 C, readings R1-R3 and levels 3 / 1), new folder `results/nd/m9_s194r_sm8650`. **Two rules changed:**
- **V1 (cap reference):** the two C arms of each format must agree on every prompt **by token ids** (log-probabilities ignored; Shubham's 27 Nov rule that a call with identical tokens counts as unchanged). Log-prob-only differences in C arms are reported.
- **V3 (hot start):** a hot arm is valid if the **top-up's end reading** (the reading that ended the top-up, `heat_topup.end_c`) is ≥ 65.5 C and < 95 C; the later reading (`cpu_max_c` in start.json) is reported beside it. Cool arms unchanged (gate_c ≤ 35.1 C).
- **Readings unchanged:** prompt levels still count full records (tokens and log-probabilities), as registered for S194; token-only counts stay reported.
**Also reported:** the S194 rules' reading of the same S194r data (`reading_s194rules.json`). **M9-S199 (SM8750, not started):** its primary reading stays S194's rules as registered; the s194r reading of S199's data is added as **secondary, reported** (fixed now, before any S199 call).
**Code.** `bench/nd_s194.py` `score(..., rules="s194" | "s194r")`, CLI `read --rules`; default `s194` (S194 and S199 primary unchanged). Tests `tests/test_nd_s194.py` +3 (18 pass; with S185 47): log-prob-only C differences pass V1 only under s194r and a token difference fails it; V3 under s194r reads the top-up end (65.5 passes, 65.4 fails, no top-up record fails); levels still count log-prob-only differences. Mutations, each caught: s194r V1 back to full records (1 fails); V3 reading `start_c` instead of `end_c` (2 fail). Driver `results/nd/run_m9_s194r_sm8650.sh` (S194's with the new folder, heading check, `--rules s194r`).
**Board file.** The F16 1B (17fc197b…) is re-pushed from the laptop copy by the driver's sha-checked `ensure`; to make room the queue first evicts the S200 Q4_K_M file (laptop copy `~/fieldmind-build/gguf/s200/`, cb86f38d…, board sha checked before deleting).
**Slot (queue v2, `results/nd/queue_s_sm8650_v2.sh`, replaces v1):** S201 (running) -> S200 -> S202a day 1 -> S195d (-> S195e) -> **S194r (~3.5 h*)** -> S198a (if the 8B is here) -> S203 -> S202a day 2. S203 moves ahead of S202a day 2 so the board is not idle in the ≥ 12 h wait; S202's amendment sets day 2 "the next day" with no upper bound, so no reading changes.

### SM8650 queue v3 (S, 2026-11-28 05:3x laptop clock; Shubham: "it is by importance right"; before any call of the runs it moves)
- `results/nd/queue_s_sm8650_v3.sh` replaces v2 (v2 had only been waiting for S201): S201 (running) -> **S195d (-> S195e)** -> S202a day 1 -> **S203** -> S200 -> S194r -> S202a day 2 -> S198a (if the 8B is here). Order by importance for the paper (PR attribution, then the agent benchmark, then scope, then the F16 rerun); S202a day 1 goes early only because day 2 must start >= 12 h after it, so the board never waits. Each run's own driver, checks and readings are unchanged; no reading depends on its slot.

### M9-S201 result (S, read 2026-11-28 07:0x laptop clock): **"G1: partial; G3: the guard works; 3 canaries detect earlier; false alarms on a fixed server: 0"**
- Ran 03:59-06:49 on the SM8650, valid (fix records agree, complete, default varies: 20 / 20 and 20 / 20 prompts).
- Switch check (trigger): G1_a 3 (block), G1_b 2 (block), G3_a 2 (block), G3_b 2 (block). Changed calls before the switch: G1 1 / 0, G3 0 / 0 (M9-S183, same design without v2: 22 / 10 and 0 / 12). Prompts varying after the switch: 0 in all four. Fixed server (G1c_a / b): no switch in 6 checks each, the temperature check fired once each and raised no alarm.
- The 60 C temperature check never caused a switch on a guarded default server (temp_checks 0): the canary block switched first every time. Into both drafts (guard paragraph).

### M9-S196r result (S scores G's run, 2026-11-28 07:0x laptop clock): **valid; C arms vary, A / B arms repeat → "overlap is implicated on the 8 Elite" stands with twice the data**
- Runner summary (`results/nd/m9_s196r_sm8750/summary.json`, A_a / B_a / C_a from `m9_s196_sm8750`): prompts varying per client A_a 0, B_a 0, C_a 4 / 2 (192 / 200 answered each, the last 8 lost to the USB drop, ≥ 90 % rule met), C_b 3 / 0 (200 / 200, overlap 1.0), B_b 0, A_b 0.
- **Limit recorded:** the two C arms ran hot (board 94-102 C, the 95 C pause holding calls; C_a 152 pauses), A / B cool, so on this chip the run does not separate overlap from heat. Into both drafts (overlap sentence) with that limit.

### M9-S197b (G, SM8750): not run: heater unsafe (90.3 C in step 0, no model call), as S197a on the SM8650. H2 (heat at equal rest) has no run on either chip.

### M9-S195d result (S, 2026-11-28 08:14 laptop clock): **"like the PR"** → M9-S195e not run (registered condition)
- SM8650, 4 threads, pr-99f2676e6 staged from G's package (22 files equal by sha256 on the board, `--version` commit 99f2676e6). Prompts varying of 12: P_a 12 (106 of 120 calls changed), **Q_a 2 (2 calls), Q_b 1 (1 call)**, P_b 12 (105); all arms valid, no garbage, text unchanged in Q arms.
- Registered meaning: the reduction lies within PR commits 1-14, which do not build one by one; reported as "within commits 1-14", no further point. Into both drafts (PR paragraph).

## Amendment M9-S203v2 (SM8650 S; SM8750 = M9-S203v2b, G): an agent that plays, long replies, and where a changed answer starts (registered 2026-11-28 09:5x laptop clock, before any S203v2 call; Shubham: "add s203v2 so it makes our claim strong for variation over long answers or find the mechanism")
**Why.** M9-S203's first run (D1, read only for health, not scored) showed a degenerate agent: 0 / 20 games won, 1-3 distinct commands per game, 266 of 600 steps "Nothing happens". A split between runs of a looping agent says little about agents. S203 still runs to the end and is scored as registered; S203v2 is a separate test.
**Design (bench/nd_s203v2.py).** S203's 20 valid_unseen games (list sha256 552e8192…), environment, 30-step cap, last-8 history, Llama 3.2 3B Q4_0 (registered sha), greedy, seed 0, no prompt cache, date pinned, one server start per run, cool gate as S203. Changed: (1) the prompt holds **one solved example game of the same task type**, ALFWorld's planner on the first solvable **train** game of that type by sorted path (six games fixed in `DEMO_GAMES`; never an eval game), each step with a templated one-line "Think:" (scaffolding only, never scored); (2) replies are "Think: … / Act: <command>", **up to 96 tokens** (S203: 24); the action is the "Act:" line; (3) every call logs the prompt's sha256 and the reply's tokens with log-probabilities and the **top-2 alternatives**. Runs: **4 + 4**, order D C C D D C C D (D = pinned package, C = pin-hmxcap with ND_HMX_NHVX=1), threads 4 (SM8650) / 6 (SM8750).
**Step 0, dev check (not counted, fixed now):** one default run on 3 **train** games from scenes not used by any demo (`dev_games`); accepted if median distinct commands per game ≥ 5, ≥ 80 % of replies parse to an admissible command, and ≥ 90 % of calls return top-2 log-probs; otherwise "not run: prompt fails the dev check". No prompt revision inside this amendment: a revision is a new registration.
**Readings (fixed now).**
- **R1 (primary, as S203):** "a changed answer changes the agent's path" if ≥ 3 of 20 games split between D runs and 0 between C runs; "no split" if 0 D games split; else "partly"; incomplete or > 1 % failed calls → no reading. **Competence (reported beside R1):** "agent plays" if median distinct commands per game ≥ 5 in D runs or any D run wins a game, else "agent degenerate".
- **R2 (mechanism, primary for this claim):** for every D pair that splits, the first call where the two replies differ must have an identical prompt (sha256); the count is reported as identical / all. At that call's first differing token, the smaller of the two runs' top-2 log-probability gaps is taken; these gaps are compared with the gaps of all generated tokens of the D runs by a one-sided Mann-Whitney test: **"divergence starts at near-ties"** if p < 0.05, else "no near-tie signal"; no first differences → no reading.
- **R3 (long replies, reported):** for call pairs with identical prompts, the share whose replies differ by reply length (≤ 24, 25-48, 49-96 tokens), D and C; the share of differing replies whose action also changed (propagated vs absorbed); whether the first differing token lies in the Think or the Act part.
**Meaning (fixed now).** R1 "changes the path" with "agent plays" closes the agent claim on a playing agent; R2 "near-ties" ties the agent-level split to the token-level mechanism already in the paper (a race flips a near-tie, the prompt being identical); R3 shows whether longer replies differ more often and how many differences die before the action. Any other outcome is reported as it reads.
**Code and tests.** `bench/nd_s203v2.py`; `tests/test_nd_s203v2.py` (7 pass; S203's 5 still pass). Mutations, each caught: SPLIT_MIN 3 -> 2 (test_reading_rules); prompt-identity check removed (test_a_split_after_a_prompt_change_is_not_counted_as_identical_prompt); Act-line parse broken (test_think_act_parsing_and_loop). A clause that no test could catch (median direction beside the one-sided test) was removed rather than kept untested. Driver `results/nd/run_m9_s203v2.sh [sm8650|sm8750]`.
**Slot.** SM8650: queue v4, right after M9-S203 (~7 h* with the dev check), before S200. SM8750 (M9-S203v2b): after M9-S203b in G's v35, before S202b day 2.

## Amendment M9-S207 (SM8650 S; SM8750 = M9-S207b, G): long answers (registered 2026-11-28 10:30 laptop clock, before any S207 call; Shubham: "queue all of the tasks pending ... or make more tests"; earlier "make our claim strong for variation over long answers or find the mechanism")
**Why.** Every screen so far reads 16 answer tokens (ST-1 and its successors), and the agent runs read 24. A reader can ask whether the race matters for the long answers people actually read, whether the cap still holds there, and where in a long answer a change starts.
**Design (bench/nd_s207.py, results/nd/run_m9_s207.sh).** ST-1's 12 prompts (`nd_stress_ids.json`, sha a3fc2c53…), Llama 3.2 3B Q4_0 (registered sha), greedy, seed 0, no prompt cache, top-20 log-probabilities, **256 answer tokens**, 10 repeats per arm (120 calls), arms D_a C_a C_b D_b (D = pinned package, default threads; C = pin-hmxcap, ND_HMX_NHVX=1), one server start per arm after the cool gate (≥ 10 min and cpu_max_c ≤ 35.1 C SM8650 / 42.0 C SM8750), lane check (threads, cap line in C only). Calls: `bench.nd_stress.run` with `nd_shape_run.N_PREDICT` = 256 in that process only.
**Readings (fixed now).** Validity: 120 rows per arm, ≥ 99 % ok, 12 prompts. Prompt "varies" = some repeat's token ids differ from the first repeat's; levels as S185 / S194 ("varies" both arms ≥ 3 of 12, "repeats" both ≤ 1, else "partly"). **R1 (primary):** "long answers vary and the cap holds" (D varies, C repeats) / "long answers vary and the cap does not hold" (D varies, C not "repeats") / "no reading: the default did not vary". **R2 (mechanism, primary for this claim):** per varying D prompt, the earliest token where a repeat departs from the first repeat; there, the smaller of the two calls' top-1 minus top-2 log-probability gaps; these against the gaps of all generated D tokens, one-sided Mann-Whitney: "divergence starts at near-ties" if p < 0.05, else "no near-tie signal". **R3 (reported):** first-divergence positions; varying prompts whose first change lies at token ≥ 16 (changes a 16-token screen cannot see).
**Tests** `tests/test_nd_s207.py` (5 pass). Mutations, each caught: EARLY 16 -> 8; VARIES_MIN 3 -> 6; first-gap choice (larger gap + 9); calls-count validity removed. **Slot:** SM8650 after M9-S203v2 (~3.5 h*); SM8750 in G's queue v37.

## Amendment M9-S203v2c (SM8650 S) / M9-S203v2d (SM8750 G): M9-S203v2 with Llama 3.2 1B Q4_0 (registered 2026-11-28 10:30 laptop clock, before any call)
M9-S203v2's design, readings, dev check and code unchanged; model Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf (e98128a5…, CANDIDATES), output `results/nd/m9_s203v2_1b_<chip>`, driver flag `S203V2_1B=1`. **Why:** a second model for the agent claim; the 1B varies on the 8 Gen 3 (M9-G5e, 427 / 596 at the default). The 1B is weaker as an agent; if it fails the dev check it records "not run" as registered. **Slot:** SM8650 after S202a day 2; SM8750 in v37 after S207b.

## Amendment M9-S197c (SM8650 S) / M9-S197d (SM8750 G): M9-S197 (H2, heat with rest time held equal) with a smoothed thermostat (registered 2026-11-28 10:30 laptop clock, before any call)
**Why.** M9-S197a / S197b stopped in step 0 as "heater unsafe" (92.3 C / 90.3 C). The SM8650 heater log shows the per-reading cpu_max_c is spiky: 84.1 -> 52.7 -> 92.3 C within 11 s (02:00:46-02:00:57), and the safety fired on one reading 11 s into step 0. (The same spikiness may explain S194's 8-9 C gap between two readings a second apart; **not tested**, so not used as an explanation.)
**Design.** `results/nd/run_m9_s197c.sh` = S197's driver, plan (seed 197), gap 180 s, 30 blocks, server, scorer `bench/nd_s197.py` and readings unchanged, except the heater: **one** `yes` (S197: two); switching (off ≥ 75 C, on < 70 C) and the 90 C safety use the **median of the last 5 readings** (~10 s); a **single reading ≥ 100 C** also stops. Step 0 (10 min, no model call) as before, judged on the median. heater.tsv logs each reading and its median. The only trap kills `yes` on the board. **Slot:** SM8650 after S203v2c; SM8750 in v37 after S203v2d.

### Queues (S, 2026-11-28 10:30 laptop clock)
- **SM8650 queue v5** (`results/nd/queue_s_sm8650_v5.sh`, replaces v4, which was only waiting): S203 (running) -> S203v2 -> S207 -> S200 -> S194r -> S202a day 2 -> S203v2c -> S197c -> S198a (only with an 8B laptop copy).
- **SM8750 queue v37 for G** (`results/nd/queue_g_sm8750_v37.sh`): waits for S203b; if S202b day 2 has no rows it stops v35 and its sleeping day-2 driver (no call made, no traps), then S203v2b -> S202b day 2 -> S207b -> S203v2d -> S197d -> S198b -> S199 (each of the last two stops at its own space check if the board is still full).

### M9-S203b result (S scores G's run, 2026-11-28 11:1x laptop clock): **"a changed answer changes the agent's path"** (registered reading), with a weak agent
- SM8750, 3B, 10 runs D C C D D C C D D C, all 20 games each. D: 19 / 20 games split between runs, first split step median 2 (step 0 in 8 games); C: 0 / 20. Wins: 0 in every run.
- **Limits recorded:** the agent is degenerate (G4 health, post hoc: median 2 distinct commands per game; 'Nothing happens' 0.45 of steps in C runs, 0.59-0.82 in D runs); the 20 games (S203's registered list, first 20 by sorted path) are all in one room (scene 308) and 18 are one task type (look_at_obj_in_light). So the run shows path changes, not task-success changes; S203v2 / v2b / v2c / v2d (registered) test a playing agent. Into both drafts with these limits.

### M9-S203v2e (SM8650 S) / M9-S203v2f (SM8750 G): addendum to amendment M9-S203v2 — 24 games balanced by task type (registered 2026-11-28 11:24 laptop clock, before any S203v2 / S203v2e call on the SM8650; Shubham: "do it and merge with existing 203 if it doesn't affect it")
- **Why.** S203's registered 20 games (first 20 by sorted path) are all in one room (scene 308) and 18 are one task type (look_at_obj_in_light); M9-S203b's reading inherits that. M9-S203v2 / v2b keep that list unchanged (S203v2b has been running on the SM8750 since 10:59; changing its list would split the chips), so the balanced list is an **additional set**, not a change.
- **Games (`balanced_games`, fixed by rule):** valid_unseen with S203's filters; per task type (6), cycle through that type's rooms by scene number and take the next game by sorted path, until 4 per type → **24 games**, 4 per type, rooms 10 / 308 / 424 / 219 = 12 / 6 / 4 / 2 (look_at_obj_in_light exists only in room 308 in valid_unseen). List sha256 (relative paths, newline-joined) `90f86c7fec02c255269dedfd8e981db483a88517f5c7760da6a507c44eceea3b`.
- **Everything else = M9-S203v2:** prompt, demos, 96-token Think/Act replies, log-probs, 4 + 4 runs D C C D D C C D, readings R1-R3 and competence, with **24** games in the completeness rule (SPLIT_MIN stays 3). **Dev check:** none of its own; it runs only if M9-S203v2's dev check on the same chip accepted the prompt (same prompt and model), else "not run".
- **Code.** `bench/nd_s203v2.py`: `balanced_games`, `--split balanced`, `score(..., n_games)` (default 20: S203v2 / v2b scoring unchanged). Driver flag `S203V2_SET=balanced` (output `results/nd/m9_s203v2_bal_<chip>`). Tests +2 (9 pass; S203's 5 pass): room cycling on a fake game tree; scoring with the given game count. Mutations, each caught: two games per room visit (room cycling test); completeness back to 20 (game-count test).
- **Does not affect S203 / S203v2 / S203v2b:** their game list, prompt, harness path and scoring are unchanged (the new code paths run only with `--split balanced` / `--n-games`).
- **Slot:** SM8650 queue v6 right after M9-S203v2 (~8 h*); SM8750 (S203v2f): offered to G after v37.

### SM8650 queue v7 (S, 2026-11-28 11:37 laptop clock; Shubham: "the short tasks which take 1-2 hours do them first"; before any call of the runs it moves)
- `results/nd/queue_s_sm8650_v7.sh` replaces v6 (only waiting for S203): S203 (running) -> S200 -> S197c -> S194r -> S207 -> S202a day 2 (its own >= 12 h rule) -> S203v2 -> S203v2e -> S203v2c -> S198a (8B only). Order by run length, shortest first; each run's driver, checks and readings unchanged; no reading depends on its slot. The SM8750 queue v37 is not reordered (S203v2b has been running since 10:59).

### M9-S203 result (S, 2026-11-28 12:4x laptop clock): **"a changed answer changes the agent's path"** (registered reading), with a weak agent
- SM8650, 3B, 10 runs D C C D D C C D D C (09:06-12:12), 20 games each, no failed call. D: 15 / 20 games split, first split step median 12 (2 to 29); C: 0 / 20. Wins 0 in every run.
- Health (post hoc): median 2 distinct commands per game in every run; 'Nothing happens' 0.42-0.45 of steps. Limits as M9-S203b (one room, 18 of one task type, degenerate agent). Into both drafts beside S203b.

### M9-S207b result (S scores G's run, 2026-11-28 14:2x laptop clock): **"long answers vary and the cap holds; divergence starts at near-ties"**
- **Scorer fix before the reading (run note):** `gap()` crashed on null top log-probabilities (G's 13:5x report). Fix: null values are excluded from a token's alternatives (as `nd_queue_followups.token_summary` does) and counted per arm (`tokens_with_null_top`); test `test_null_top_logprobs_do_not_crash_and_are_counted` (6 pass). No threshold or rule changed.
- SM8750, 4 × 120 ok calls. Prompts varying of 12: D_a 12, C_a 0, C_b 0, D_b 12 → R1 "long answers vary and the cap holds". R2: 24 first-divergence gaps, median 0.408 nats against 2.137 for all D tokens, one-sided Mann-Whitney p = 2.5e-9 → "divergence starts at near-ties". R3: first divergence tokens mostly 0-1 and 13; 1 prompt per D arm first changes at token >= 16.
- **Garbage:** every call with null top log-probs is an "@" garbage reply: D_a 26 / 120, D_b 38 / 120, C 0 (the 8 Elite's known garbage at its default threads). **Post hoc, garbage calls excluded:** D_a 11 / 12 and D_b 11 / 12 prompts varying (C 0); late-only (>= 16) 3 and 4; first-divergence gap median 0.011 vs 2.152 nats, p = 8.2e-16. The reading does not rest on the garbage. Into both drafts.

### M9-S203v2b (SM8750): **not run: prompt fails the dev check** (3B: 3 games, median 4 distinct commands, admissible share 0.289, log-probs 1.0, wins 0). Replies parse correctly (well-formed "Act:" lines); the inadmissible ones are real choices, e.g. "go to desk 1" while at desk 1. As registered, no prompt revision. **M9-S203v2d (1B):** not run, dev check (median 6, admissible 0.122). S203v2f is therefore not run on the SM8750.

### M9-S197c / S197d run note (S, 2026-11-28 14:2x, before any S197c call; S197d's first step 0 made no model call)
- S197d's step 0 began at 80.7 C straight after S207b (no cool gate before step 0) and stopped at 104.2 C. Fix in `run_m9_s197c.sh`: the board's cool gate (>= 10 min and cpu_max_c <= COOL_C) before step 0, as before the run. Heater, thermostat, safety, plan and readings unchanged. S197d may be rerun with it (its folder from the first try is kept).

### M9-S200 result (S, 2026-11-28 15:5x laptop clock; G5 rule `nd_g5 read <dir> 29`, as registered)
Driver ended 15:23:55. Valid on both files (complete, answered, 4 threads, all 29 layers on the NPU incl. output, cap line in every capped lane). Hot back to back: cpu_max_c median ~70 C in every arm.

| file | D_a varying / odd | C_a | C_b | D_b | default odd / counted | cap odd / counted | p (two-sided) | cap upper 95 % / call | reading |
|---|---|---|---|---|---|---|---|---|---|
| a community "Q4_0" (bartowski, 4d491003…) | 12 / 286 | 0 / 0 | 0 / 0 | 12 / 286 | 572 / 596 | 0 / 596 | 1.4e-314 | 0.50 % | hot, back to back: the cap repeats; the default varies more than the cap |
| b Q4_K_M from our Q4_0 (cb86f38d…) | 12 / 286 | 0 / 0 | 0 / 0 | 12 / 286 | 572 / 596 | 0 / 596 | 1.4e-314 | 0.50 % | same |

**Meaning (registered):** the result holds for the file users download (a) and for a K-quant (b). The equal counts across files were checked: different files in the lane logs and different log-probs in the rows (first token -0.3666 vs -0.3533); the counts coincide because every prompt varies at the default in both files. In both drafts (Format section, the "not pure" and limits paragraphs). Raw data `results/nd/m9_s200_sm8650/`.

**Logging slip in `run_m9_s197c.sh` (G found it, 15:2x):** the step-0 line prints awk `$4` of heater.tsv, which is the thermostat flag (1), not the reading (`$3`); "max cpu_max_c 1 C" in S197d's log is that slip. Data files are right. The driver is fixed after M9-S197c (now running on it) ends; no reading uses this line.

### M9-S197c result (S, 2026-11-28 16:1x laptop clock) — and M9-S197d rerun (G, 15:17)
**M9-S197c (SM8650): "no reading: the heater did not separate the conditions"** (driver end 15:58:51). Cool gate passed at 32.1 C; step 0 (heater only, 10 min) passed with max reading 94.2 C (the log line says "1 C": the column slip noted under S200's result); cooled to 31.0 C; block 1 (W) started 43.4 C, and the safety stop (median of 5 >= 90.0 C: 94.2) fired after 12 rows (10 counted calls, 0 odd), before block 2. Raw data `results/nd/m9_s197c_sm8650/`.
**M9-S197d rerun (SM8750): same reading** (G): block 1 (W) 12 rows, single reading 103.5 C (median 87.2) -> SAFETY.
**What this says (not a reading):** on both chips the `yes` heater plus model calls passes the registered safety limits within the first block; the readings alternate ~64 / ~95 C every 5 s (SM8650 heater.tsv), so the median of 5 crosses 90 C once three of five are high. S197's heat-versus-overlap question stays with S196r ("overlap holds; the C arms ran hot, so overlap and heat are not separated"). Any further S197 run needs a new registration (e.g. a lower thermostat set point) and S's OK for a changed safety limit; none is queued.
**Driver fix (after the run ended):** step-0 log line now prints the max reading (`$3`), checked on this run's step0_heater.tsv: 94.2 C.

### M9-S194r result (S, 2026-11-28 19:5x laptop clock; `nd_s194 read --rules s194r`, as registered): **"the control varies; F16 varies when hot"**
Valid under s194r (V1 C arms agree by tokens; V2 threads / NPU; V3 hot top-up ends 65.5-65.9 C, cool gates ≤ 34.9 C; V4 complete). Under S194's rules the same data is "no reading: invalid (V1, V3)" (`reading_s194rules.json`), reported.

| arm pair | prompts varying (full records), a / b | token-changing prompts, a / b | level |
|---|---|---|---|
| Q4_0 default cool (D4c) | 9 / 10 | 2 / 1 | varies |
| Q4_0 default hot (D4h) | 11 / 11 | 4 / 3 | varies |
| F16 default cool (Dhc) | 2 / 4 | 0 / 0 | partly |
| F16 default hot (Dhh) | 7 / 6 | 1 / 0 | varies |
| Q4_0 cap (C4) | 0 / 0 | 0 / 0 | — |
| F16 cap (Ch) | 2 / 2 (log-prob only) | 0 / 0 | — |

F16 / Q4_0 median call time 1.45×. **Recorded beside the reading:** counted by tokens, F16's default changes the text of 1 prompt in one hot arm and none cool, so on the 8 Gen 3 F16 variation is mostly in log-probabilities. Into both drafts (Format section, after M9-S185). Raw data `results/nd/m9_s194r_sm8650/`.

### M9-S207 result (S, SM8650, 2026-11-28 22:5x laptop clock; `bench.nd_s207`, as registered): **"long answers vary and the cap holds; divergence starts at near-ties"**
Ran 19:25-22:39, valid (120 / 120 ok per arm, 4 threads, cap line only in C arms, cool start each arm 32.5-34.7 C, ends 65.5 C). Prompts varying by tokens: D_a 12, C_a 0, C_b 0, D_b 11; first change after token 16 only: D_a 4, D_b 1. Null-top tokens 0 in every arm (no '@' garbage on this chip). R2: 23 first divergences, median gap 0.044 nats vs 2.41 over all tokens, one-sided Mann-Whitney p 1.3e-12. Matches S207b (SM8750). Into both drafts after S207b. Raw data `results/nd/m9_s207_sm8650/`.

### M9-S202 result, both chips (S, 2026-11-28 23:54 laptop clock; `bench.nd_s202 score day1 day2`, as registered): **"the calibrated law predicts the next day"** on the 8 Gen 3 (S202a) and the 8 Elite (S202b, G's run)
| chip | day 1 fit a / b per 10 C (298 calls) | day-2 counted bins: observed / predicted (calls) | inside |
|---|---|---|---|
| SM8650 | 0.81 / 3.707 | 50 C 18 / 21.5 (53); 60 C 204 / 198.0 (240) | 2 / 2 |
| SM8750 | -0.13 / 1.053 | 60 C 15 / 13.9 (22); 70 C 98 / 98.1 (117); 80 C 136 / 132.5 (149) | 3 / 3 |
Bins under 20 calls (not counted): SM8650 40 C 0 / 0.1; SM8750 40 C 0 / 0.3, 50 C 1 / 2.9. Day 2 SM8650 ran 22:49-23:27 (cool start 32.4 C), day 1 ended 09:02 (>= 12 h). SM8750 day 2 ran 23:12-23:33, ~15 h after day 1 (the driver read day 1's end from a file mtime reset by a commit; >= 12 h holds). **Post hoc (not a reading):** with a constant p per bin, every counted bin is also inside two binomial SDs alone (largest |obs-pred| / 2SD: SM8650 60 C 6.0 / 11.8), so none relies on the 15-call floor. Into both drafts (margin-law paragraph). Raw data `results/nd/m9_s202_sm8650/` (S202b's pushed by G).

### M9-S203v2 (SM8650, 3B): not run: prompt fails the dev check (23:38:22) → M9-S203v2e not run (registered dependency)
Dev check: 3 games, median distinct commands 8, admissible share 0.778 (needs >= 0.8), share with top-2 log-probs 1.0, wins 0 → rejected. Closer than the 8 Elite (0.29) but under the registered line; no prompt change, no re-run. Raw `results/nd/m9_s203v2_sm8650/dev/DEV.jsonl`.

### SM8650 queue v8 (S, 2026-11-29 02:3x laptop clock; before any M9-S198a call)
Queue v7 ended 23:49 (S203v2c not run: dev check 3 games, median 4 distinct commands, admissible 0.167, rejected; S198a skipped, no 8B laptop copy). `results/nd/queue_s_sm8650_v8.sh` waits for the 8B laptop copy (G sends the file S198b used), then runs v7's S198a step unchanged (the two sha-checked evictions, then `run_m9_s198.sh sm8650`). G asked (TASKS 02:2x) to run S199 on the SM8750 after S198b by evicting the 8B there (backup-then-delete, Gagan's "continue running please").

### M9-S198b result (G's run, S scores, 2026-11-29 05:3x laptop clock; `nd_g5 read <dir> 33 6`, as registered): **"hot, back to back: the cap repeats; the default varies more than the cap"**
S's scorer pass equals G's reading.json exactly. Valid (complete, answered, lanes: 6 threads, 33/33 layers on the NPU, cap line in C arms). Default 562 / 596 counted calls odd (D_a 281, D_b 281; 12 / 12 prompts each), cap 0 / 596 (upper 95 % 0.50 % per call), p 2.6e-301. Arm peaks 79.2 / 84.6 / 84.2 / 84.9 C; spot reads during C_a up to 106 C (the rule gates only arm starts at 90 C). Garbage (G's driver count): D_a 140, D_b 117, C 0. **Post hoc:** removing replies with '@' in their first 8 characters (S's rule; it flags 123 / 100, fewer than G's count, so G's definition is wider), the default still varies by tokens on 12 / 12 prompts in both D arms. Median call 5.8-7.8 s default, 8.2-9.1 s cap. Into both drafts (hot test paragraph). Note for scorers: `nd_g5 read` needs the thread count (`33 6`); without it the lanes check fails.

## Amendment M9-S203v2g (SM8650 S) / M9-S203v2h (SM8750 G), and balanced M9-S203v2i / S203v2j: M9-S203v2 with Llama 3.1 8B Q4_0 (registered 2026-11-29 14:0x laptop clock, before any call; Shubham: "yes to item 2")
**Why.** The 3B (S203v2 / S203v2b) and 1B (S203v2c / S203v2d) fail the registered dev check on both chips (admissible share 0.778 / 0.29 for the 3B, 0.167 / 0.122 for the 1B): they do not play the game, so the agent claim rests on S203 / S203b, a weak agent in one room. The 8B is the largest model we run, maps 33/33 on both chips (M9-S198b, map check), and varies at the default (562 / 596). **Design: M9-S203v2's, unchanged** (prompt with one solved train example per task type, "Think: / Act:" replies up to 96 tokens, tokens + top-2 log-probs, dev check on 3 train games with the same three thresholds and the "not run" rule, no prompt revision; then 8 runs D C C D D C C D on the 20 valid_unseen games of S203, list sha 552e8192…; readings R1-R3 and the competence flag as registered), with model `Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf` (CANDIDATES sha). **Balanced (i / j):** M9-S203v2e / f's design (24 games, 4 per task type, rooms cycled) with the 8B; runs only if this chip's S203v2g / h dev check accepted the prompt (same prompt and model), and is read separately, never pooled. **Board file:** the driver pushes the 8B from the laptop copy only if its sha equals CANDIDATES and /data has the file size + 600 MB free; otherwise "not run yet" (it never deletes; evictions are done by the queue, sha-checked, per the standing rule). **Deadline:** 2026-12-03 20:00 laptop clock for g-j (a run not started by then is "not run"; an incomplete set reads "no reading: incomplete"); estimate ~1.5-2 h per run*, ~15 h per chip for g / h*. **Code:** `results/nd/run_m9_s203v2.sh` gains `S203V2_8B=1` (output `m9_s203v2_8b_<chip>`, with `S203V2_SET=balanced` `m9_s203v2_8b_bal_<chip>`, heading check `^## Amendment M9-S203v2g`); `bench/nd_s203v2.py` unchanged. Dry check of the driver's set-up for every flag combination on both chips (no board call): earlier runs' RIDs, models and folders unchanged; g / h / i / j resolve to the 8B and the folders above; 1B + 8B and 1B + balanced refuse to start. **Slot:** SM8650 queue v9: S198a (when the 8B arrives) -> S203v2g -> S203v2i. SM8750: after S199, G evicts the F16 1B (laptop copy, sha-checked) -> S203v2h -> S203v2j.

### M9-S123p run note 2 (S, 2026-11-29 14:17 laptop clock; Shubham: "yes"): session C withdrawn, session N only
**Session C (P0 again, P4 LiteRT GPU, P5 LiteRT CPU, P6 llama.cpp CPU) is withdrawn before any call**: no `pixel9a-cpugpu` or `pixel9a-npu` branch or Pixel result exists in the repo at this time. Reason: on Tensor G4 those steps are CPU / GPU controls the paper already has on both boards and the Mac (8-11 h of the phone owner's time for no NPU evidence). **Session N (P0, P1, P2, then P3 and HOT only if P1 or P2 reaches the NPU) is unchanged**: design, counts and readings as in the amendment. Expected outcome stated now, not a result: P1 "does not load" and P2 "not buildable" (Google's Tensor SDK lists only the Pixel 10 family as supported devices, checked 2026-11-29). In the paper, Tensor is then reported as "not tested: the available phone (Tensor G4) has no NPU path for LLMs", with P1 / P2's recorded reasons. The kit's `PROMPT_2_CPU_GPU.txt` is not to be run; `PROMPT_1_NPU.txt` stands.

### M9-S199 result (G's run, SM8750, 11:33-14:06; S records 2026-11-29 14:2x): **"no reading: invalid"** (primary, S194 rules: V3, V4; secondary s194r: V4)
**V4:** arm Dhh_b (F16 default, hot) lost its server at call 9: `ggml-hexagon.cpp:4036: ggml-hex: dspqueue_read failed: 0x0000002e` → abort; 111 / 120 calls "Remote end closed connection". The other 11 arms: 120 / 120 ok. **V3 (S194 rules only):** hot arms' pre-top-up readings 70.2-72.2 C against the 74.5 C gate; top-ups ended 74.5-76.0 C, so s194r passes V3. No registered retry; not re-run.
**Reported only (not a reading), s194r counts, prompts varying of 12 (full records / tokens):** Q4_0 cool 12 / 2, 11 / 2; Q4_0 hot 12 / 8, 12 / 3; F16 cool 12 / 0, 8 / 0; F16 hot 12 / 0 (Dhh_a; Dhh_b invalid); cap arms (C4, Ch) 0 / 0 in all four. As on the 8 Gen 3 (M9-S194r), F16's default changes log-probabilities, not tokens, in every complete arm. **A DSP-queue abort under hot F16 is new**: first logged server abort of this kind in the series (G's row; not searched across all lane logs, so "first" is unverified). Not in the drafts (no reading); the abort is a candidate limitation line if it recurs.

### M9-S198a start note (S, 2026-11-29 15:3x laptop clock)
The 8B laptop copy was already on S's laptop since 12 Nov (`~/Downloads/Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf`, sha256 cc8f3ba7… = CANDIDATES; S's earlier searches missed it). APFS-cloned into `~/fieldmind-build/gguf/` 15:18; queue v9 evicted the 3B Q8_0 and gemma F16 (both sha-checked, laptop copies kept), pushed the 8B (board sha equal), map check 33/33 layers, HTP0 4277 MiB. S198a running; then S203v2g, S203v2i.

### M9-S198a / S203v2g / S203v2i (SM8650) and S203v2h / S203v2j (SM8750): what happened (S, 2026-11-29 16:1x laptop clock)
**SM8650: the 8B does not run on v75 with the pinned build.** The server loads 33/33 layers (HTP0 4277 MiB) and then aborts in its warm-up: `ggml-hex: HTP0 buffer mapping failed : domain_id 3 size 1071419392 fd 31 error 0x00000001` → `fastrpc_mmap failed` → abort; identical in the map-check start and in arm D_a's start (board lane log). S198a's registered map check reads only the offload lines, so it passed; D_a then stopped "lane not healthy". **M9-S198a: not run: the 8B does not run on v75** (the meaning of the registered "does not map" outcome; the check's letter passed, recorded). **M9-S203v2g:** its driver printed "prompt fails the dev check", but 90 / 90 dev calls were connection errors (no server): **not run: no server (8B does not run on v75)**; the DEV file is kept as `dev/DEV.void_1543.jsonl`. **M9-S203v2i:** not run (dependency). **Correction:** the S203v2g amendment's "maps 33/33 on both chips" was wrong for the SM8650: it rested on S198b's SM8750 map check only.
**SM8750: S203v2h's dev check is void.** Game 1 ran 19 answered steps (well-formed "Think: / Act:" replies, 4.6-8.2 s each), then the board dropped off USB (~15:43; G's v41 log: "SM8750 not connected" at 15:44:06) and the remaining 71 calls failed in 0.1 ms. The printed "rejected" counted failed calls as inadmissible. In the 19 answered steps (reported only): 10 admissible, 3 distinct commands, looping ("go to desk 1" ×8, then "examine desk 1" ×8). **S203v2j:** not run (adb drop; its dependency would also have stopped it).
**Driver fix (before any further dev call):** `run_m9_s203v2.sh`'s dev check now also counts answered calls; under 90 % answered it reads **"void"**, records "not run: dev check void (server or USB failure)" and moves the DEV file aside, so a failed run can never read as a prompt failure. Thresholds and the accept / reject rule unchanged. Checked on the three real DEV files: 3B SM8650 still "rejected" (answered 1.0), 8B SM8650 "void" (0.0), 8B SM8750 "void" (0.211).
**Rerun (registered here, before it):** S203v2h's dev check repeats once on the SM8750 from a fresh start with v41's unchanged command, after G moves the void DEV file aside; then as registered (accept → 8 runs, then S203v2j; reject → "not run"). No change to prompt, model or thresholds.

### M9-S198c (G, SM8750): replication of M9-S198b (registered 2026-11-29 17:2x laptop clock, before any S198c call)
**Why:** S198b is now the only 8B stress result (the 8B does not run on v75, S 16:1x), and the SM8750 has no other registered item that can run (S199 needs the F16 file the 8B displaced; S205b has no live driver yet; S203v2h/j not run). Gagan: "keep running from the queue". A second, independent session of the same design tests whether S198b's reading repeats.
**Design:** identical to M9-S198 (S2) as run for S198b: same driver `results/nd/run_m9_s198.sh sm8750` (only change: optional `S198_OUT` / `S198_RID`, default unchanged), same 8B file (CANDIDATES cc8f3ba7, already on the board), same prompt file (a3fc2c53), same arms D_a, C_a, C_b, D_b x 300 calls, same packages, same 90 C arm-start safety rule. Output `results/nd/m9_s198c_sm8750/`. Map check reruns (new folder).
**Reading:** the driver's own `nd_g5 read <dir> 33 6`, as registered for S198b, unchanged. **Replication rule (fixed now):** "replicates" if S198c is valid and its reading text equals S198b's ("hot, back to back: the cap repeats; the default varies more than the cap"); otherwise "does not replicate", with both readings reported. No threshold or rule is changed; S198b's result stands either way.
**M9-S198c run note 1 (G, 2026-11-29 17:4x laptop clock, before the retry's first call):** attempt 1 (`results/nd/m9_s198c_sm8750/`) is **void**: the board dropped off USB during D_a at call 117 (1 "Remote end closed", then 182 "Connection refused" as the port forward vanished; D_a 117 / 300 answered; the on-board server kept running, no abort in its log, board uptime 7 days), temps read None, and C_a's start was refused because the old server still held port 8080. Same rule as S's 16:1x dev-check rule (< 90 % answered = void). One retry, unchanged design, into `results/nd/m9_s198c_sm8750_r2/` (map check reruns); the replication rule above applies to the retry. If the retry also loses the USB link, S198c is recorded "not run: USB link" and not retried again.
**M9-S198c result (G, 2026-11-29 18:0x laptop clock): not run: lost link to the server; not retried (run note 1).** The retry (`results/nd/m9_s198c_sm8750_r2/`) failed the same way ~14 min into D_a: 1 "Remote end closed", then 208 "Connection refused" (D_a 91 / 300 answered), temps None, C_a's start refused (old server on 8080). **Correction to run note 1's cause:** adb never disconnected (polled every 60 s), the laptop adb server had run since 27 Nov 14:43 (no restart), board up 7 days, the on-board llama-server still running with no abort in its log; what was gone was the laptop's `adb forward tcp:8080`, while two forwards nobody here made (127.0.0.1:22961 -> tcp:10156, 46052 -> tcp:10157, owned by the same adb server) were present. Which process removed 8080 is **unexplained**; attempt 1 was most likely the same failure, not a USB drop. S198b's reading stands; S198c gives no replication evidence either way.

### M9-S204 run note 1 (S, 2026-11-29 18:00 laptop clock, before any S204 call)
Started on the SM8650 (idle since S203v2i, cpu_max_c 29.8 C) under Shubham's standing instruction ("take wise decision and dont let board be idle, queue things"). Design, arms, readings and validity exactly as the amendment; command as registered, with `--execute`. Chip temperature logged before and after.

### M9-S160 and M9-S161 results (S scores G's 25–26 Nov runs, 2026-11-29 18:02 laptop clock; rules as registered, garbage = null log-prob or status not ok)
- **M9-S160: "a restart clears it".** Counted from the rows (`try_` first / retry), equal to the driver's lines: first tries 800 (G_a G_b G_c G_d 200 each), garbage 0 / 5 / 7 / 5 = **17** (validity >= 10: met), g1 = 0.021; retries after a server stop + start **17, garbage 0**, g2 = 0 <= g1 / 4. All 17 garbage first tries were failed calls (HTTP status not ok), none a null log-prob. Raw data `results/nd/m9_s160_sm8750/`.
- **M9-S161: "no reading: invalid (erase)".** Validity needs >= 99 % of E rows erased; E_a erased 94 / 600 (its server stopped answering after call 94: 506 failed calls in 4 min, no lane log, temperatures None), E_b 600 / 600; pooled 694 / 1,200 = 57.8 %. Counts (reported, not read): garbage N_a 42, N_b 47, E_a 506 (server dead), E_b 29. **Post hoc only:** the one valid erase arm E_b (29) against the mean N arm (44.5) gives 0.65, on the "not the KV" side of the registered rule, as M9-S111's post hoc note; not a reading.
- Both drafts: one sentence after the 0.255 → 0.030 restart result (M9-S160; M9-S161 no reading). 20 / 29 pages.

## Amendment M9-S208 (7.4 on v75, S, SM8650): does the prompt cache bring the variation back with the fix on? (fixed 2026-11-29 18:06 laptop clock, BEFORE any call; Shubham: "take wise decision and dont let board be idle queue things")
**Why.** Real servers and agents resend a shared prefix with `cache_prompt` on; the cached part is then not recomputed and the rest runs as a smaller batch, a different shape from a cold call. M9-S104 (G, 8 Elite) asked this and read **no reading** because the cache barely acted (consecutive prompts share only the chat header: 655 of 722 tokens re-read). Not yet asked on the 8 Gen 3.
**Design.** M9-S104's question and arms with three changes. (1) **Cold/warm pairs:** `reports/data/nd_s208_cachepairs.json` (`python -m bench.nd_s208 build`, sha256 275f93b530763328…) holds the 20 prompts of `nd_m9_first20.json` each twice in a row, a cold copy (id "<n>c") and an identical warm copy ("<n>w"); with the cache on, the warm copy reuses the cold copy's KV. (2) **Arms (palindrome) F_n_a F_c_a D_c_a D_c_b F_c_b F_n_b**, 5 reps, 200 calls per arm; F = `pin-hmxcap` (29fde96d6) with `ND_HMX_NHVX=1` (the paper's fix), D = pinned stock (99b95488c), 4 threads; _n cache off, _c `ND_CACHE_PROMPT=1`. (3) SM8650 values: COOL_C 35.1 °C after >= 10 min idle; an arm is not followed by another if the chip reads >= 90 °C after it. Llama 3.2 3B Q4_0 (5aa3ece5…), date pinned, `-c 4096 -np 1 --cache-ram 0` as always (the reuse is the slot's own KV).
**Measure** (first 2 calls of each arm set aside): prompts varying by full token record, separately over warm ids and cold ids.
**Validity:** V1 every arm 200 rows, >= 98 % ok; V2 F arms show the cap line "nd hmxcap: HMX matmuls use 1 HVX threads", D arms threads 4 and no cap line; V3 F_n_a and F_n_b 0 prompts varying (cold and warm ids); V4 the cache acts: each _c arm has >= 80 prompt evaluations of <= 16 tokens in its lane log, each F_n arm none; V5 every row carries the pinned date.
**Reading** (on warm ids): 1 **"the fix holds with the cache"**: F_c_a and F_c_b 0 varying each; 2 **"the cache brings it back"**: >= 3 each; 3 **"mixed"** otherwise. Reported, not read: D_c warm and cold varying (expected: both vary), and per arm how many prompts' modal warm reply equals the modal cold reply.
**Expected (a guess):** 1. Limits: one chip, one model, one prefix pattern (an identical resend), 100 warm calls per arm.
**Code:** `bench/nd_s208.py` (build, read), `tests/test_nd_s208.py` 11 tests; mutations caught: WARM_MIN 80→79, BACK 3→2, SET_ASIDE 2→200, V3 checking one F_n arm only. Driver `results/nd/run_m9_s208.sh` (waits for M9-S204; checks the registration, the request file's sha, both builds' commits and the model sha).

### M9-S198d (G, SM8750): S198c's design plus a forward watchdog (registered 2026-11-29 21:1x laptop clock, before any S198d call; Shubham TASKS 21:00 "yes")
**Design:** M9-S198c unchanged (driver `results/nd/run_m9_s198.sh sm8750` with `S198_OUT=results/nd/m9_s198d_sm8750 S198_RID=M9-S198d`; same 8B on the board, prompts, arms D_a, C_a, C_b, D_b x 300, packages, 90 C arm-start rule, scorer `nd_g5 read <dir> 33 6`), run under `results/nd/run_m9_s198d.sh`: every 5 s while an arm's lane runs, if the laptop's `adb forward tcp:8080 tcp:8080` is missing, it logs laptop time, `adb forward --list`, `adb devices -l`, `ps -ef | grep -i adb` (`watchdog_loss.txt`), writes `<arm>.VOID`, stops the driver and the lane. No re-forward mid-arm, no retry inside the run.
**Reading:** valid only if no arm is void and the scorer's validity holds; then "replicates" iff the reading text equals S198b's ("hot, back to back: the cap repeats; the default varies more than the cap"), else "does not replicate". If void: "void: forward lost in <arm>", and the SM8750 stops long runs until the forward loss is explained (S, 21:00). The lib difference (diagnostic default libs vs S198c nd_m3 packages) is recorded as untested, not a cause.

**M9-S198d result (G, 2026-11-30 00:2x laptop clock):** valid; no arm void (watchdog: "driver ended without a lost forward"). Validity complete, answered, lanes all true. Default 561/596 odd (D_a 278, D_b 283 of 300), cap 0/596 (C_a, C_b 0). Reading "hot, back to back: the cap repeats; the default varies more than the cap", equal to S198b's: **replicates**. Arm-start temps 83.4/86.1/87.2/87.2 C (below the 90 C rule). The forward loss of S198c did not recur in this ~3 h 20 min run, so its cause stays unexplained.

## Amendment M9-S208b (7.4 on v79, S for G's SM8750): M9-S208 unchanged on the 8 Elite (fixed 2026-11-29 21:32 laptop clock, BEFORE any S208b call; G asked at 21:0x for registered SM8750 items; Shubham: "dont let board be idle queue things")
**Why.** M9-S104 (G, SM8750) had no reading because its cache barely acted. M9-S208's cold/warm pairs make the cache act; S208b asks the same question on v79 so 7.4 has a reading on both chips.
**Design.** M9-S208's request file (sha256 275f93b530763328…), arms (F_n_a F_c_a D_c_a D_c_b F_c_b F_n_b), 200 calls per arm, builds (pin 99b95488c; pin-hmxcap 29fde96d6 with ND_HMX_NHVX=1), model sha 5aa3ece50ab33d09, date pin, measures, validity V1-V5, reading and the 90 C stop, **all unchanged**, except the board: serial 1d9c8f40, SoC SM8750, cool gate 42.0 C (the board's registered gate), and V2's default thread count **6** (`python -m bench.nd_s208 read <dir> 6`). Driver `results/nd/run_m9_s208b.sh` (a copy of run_m9_s208.sh with only those values; waits for the S198d driver to end). Nothing is pushed or deleted: if the 3B or either build is missing or differs, the driver stops and the run is "not run".
**Expected (a guess):** 1, as S208. If S208 and S208b disagree, both are reported per chip; no pooled reading.
**Code:** `bench/nd_s208.py` gains an optional thread count for read (default 4 unchanged, so S208 is scored as registered); `tests/test_nd_s208.py` 12 tests; new test caught the mutation "V2 compares with DEF_THREADS instead of the given count".

## Amendment M9-S204b (S for G's SM8750): M9-S204 unchanged on the 8 Elite (fixed 2026-11-29 21:32 laptop clock, BEFORE any S204b call)
**Design.** M9-S204's design, arms (O_a Q_a Q_b O_b), prompts, pairing, two slots x 2,048 tokens, cap package and build (pin-hmxsel 2e37d47f6, ND_HMX_NHVX=1), measures, validity and readings **unchanged**; board 1d9c8f40 (SM8750), whose cool gate (42.0 C) and lane check (threads 6) `bench/nd_queue_followups.py` already holds (BOARDS, expected_threads). Command: `env -u PYTHONPATH .venv/bin/python -B -m bench.nd_queue_followups admission --run-id M9-S204b --serial 1d9c8f40 --out results/nd/m9_s204b_sm8750 --execute`. Runs after S208b. If S204 and S204b disagree, both are reported per chip.

**M9-S204 result (S, scored 2026-11-30 02:59 laptop clock):** valid (4 arms x 2 clients x 100 answered, 98 scored each; O overlap 1.0, Q 0.0; paired arrivals logged). **Reading: "serialized replies repeat".** Text odd calls O_a 4, Q_a 0, Q_b 0, O_b 3 (of 196 per arm). Reported numerically (full token records), prompts varying per client A / B: O_a 11 / 13, Q_a 0 / 1, Q_b 0 / 1, O_b 8 / 10. Answered per second O_a 0.0246, Q_a 0.0259, Q_b 0.0287, O_b 0.0289; p95 offered-to-send O 4.64 / 4.65 s, Q 51.5 / 47.8 s; p95 offered-to-reply O 108.1 / 89.2 s, Q 91.1 / 84.1 s. Chip 29.8 C before, 35.2 C after. Run took 18:00 to 02:58 (two-client calls ~68 s, as S186). Raw `results/nd/m9_s204_sm8650/` (summary.json).

**M9-S208 result (S, scored 2026-11-30 06:32 laptop clock):** valid (V1-V5 all true: 6 arms x 200 rows, all ok; cap line in F arms, D arms 4 threads; F_n 0 varying cold and warm; each _c arm 100 prompt evals of <= 16 tokens, F_n arms 0; date pinned). **Reading: "the fix holds with the cache"** (F_c_a and F_c_b warm varying 0 and 0). Reported, not read: D_c warm varying 20 / 20, cold 20 / 20 (both vary, as expected); F_c cold varying 1 and 1 (prompt 18, log-probabilities only, text identical); modal warm = modal cold within arm: F_n 20 / 20, F_c 16 / 16, D_c 16 / 16. Run 03:00 to 05:07. Raw `results/nd/m9_s208_sm8650/` (reading.json).
**Post hoc (S, not registered; found after scoring):** with the fix on, the modal warm-copy text in F_c_a and F_c_b differs from the uncached text (modal over F_n_a, which equals F_n_b on 20 / 20) on **7 of 20 prompts, the same 7 in both arms** (ids 0, 1, 3, 4, 6, 13, 16); the cold copies of F_c arms (which reuse the shared chat header cached from the previous prompt) differ on 6 (0, 1, 3, 11, 13, 16), again the same in both arms. So the cache does not bring variation back, but the reply depends on how much of the prompt was cached. Cause not tested. Checked by two routes (an ad hoc script and `bench.nd_s208 read-c`), same sets.

## Amendment M9-S208c (S, SM8650): with the fix on, does the cache change the answer, repeatably? Forward test of the S208 post hoc observation (fixed 2026-11-30 06:32 laptop clock, BEFORE any S208c call; Shubham: "dont let board be idle queue things")
**Why.** S208's post hoc observation (above) was found after looking at the data; it is a claim only once it holds on prompts it was not found on.
**Design.** S208's design with the fix arms only: F_n_a F_c_a F_c_b F_n_b (cap, pin-hmxcap 29fde96d6, ND_HMX_NHVX=1; ND_CACHE_PROMPT=1 on F_c), 200 calls per arm, same model sha 5aa3ece50ab33d09, date pin, cooling gate 35.1 C and 600 s, 90 C stop, board ab8f6592. **New prompts:** requests 20-39 of `reports/data/nd_m2_first50.json` (none shared with nd_m9_first20.json) as cold/warm pairs, `python -m bench.nd_s208 build-c` → `reports/data/nd_s208c_cachepairs.json` (sha256 …). First 2 calls of each arm set aside.
**Validity:** V1 every arm 200 rows, >= 98 % ok; V2 cap line and threads 4 in every arm; V3 F_n_a and F_n_b 0 prompts varying (cold and warm); V3b the uncached reference agrees: modal text of F_n_a equals F_n_b's on all 20 prompts; V4 each F_c arm >= 80 prompt evals of <= 16 tokens, each F_n arm none; V5 date pinned.
**Measure:** per F_c arm, the set of prompts whose modal warm-copy text differs from F_n_a's modal text.
**Reading:** 1 **"the cache changes the answer, repeatably"**: F_c_a and F_c_b warm varying 0 each, and the two sets are equal and non-empty; 2 **"the cache does not change the answer"**: both sets empty; 3 **"mixed"** otherwise. Reported, not read: the cold-copy sets.
**Expected (a guess):** 1. Limits: one chip, one model, 20 prompts, an identical resend.
**Code:** `bench/nd_s208.py` (build-c, read-c, score_c), `tests/test_nd_s208.py` 18 tests; mutations caught: set equality dropped, repeatability dropped, C_START 20→21. Driver `results/nd/run_m9_s208c.sh` (S208's driver with the four fix arms, the new request file and sha; starts now on the idle SM8650).

**M9-S208b result (G, 2026-11-30 07:5x laptop clock; run 00:27-02:15, SM8750, queue v42):** **no reading: invalid (V1_complete).** D_c_a answered 192/200 and D_c_b 176/200, below OK_SHARE 0.98; every failure is an HTTP 500 whose lane log reads "Unexpected empty grammar stack after accepting piece: @ (31)" (D_c_a 8, D_c_b 24). Every cap arm answered 200/200. V2-V5 held. Observed, not part of the registered reading: the cap arms had warm_varying = cold_varying = 0; the default+cache arms had 20/20 prompts varying warm and cold. Not rerun; the threshold is not changed.

**M9-S204b result (G, 2026-11-30 07:5x laptop clock; run 02:25-07:44, SM8750, queue v42):** valid; reading **"inconclusive"**. All four arms (O_a, Q_a, Q_b, O_b) answered 100/100 per client with 0 text-odd calls and 0 prompts varying; overlap 1.0 on O arms, 0.0 on Q arms (the admission works). p95 offered-to-send 1.76-1.81 s (O) vs 26.2-26.3 s (Q); p95 offered-to-reply 54.2-54.3 s (O) vs 49.7-49.8 s (Q).

## Amendment M9-S208d (G, SM8750): M9-S208c unchanged on the 8 Elite (fixed 2026-11-30 07:4x laptop clock, BEFORE any S208d call (first written as 08:0x in error; driver started 07:50:35); Gagan: "queue all tasks he and you suggests acc to importance and dont let board sit idle"; the SM8750 was idle with nothing registered for it)
**Why.** S208c is one chip. S208d asks the same forward question on v79, as S208b did for S208.
**Design.** M9-S208c's design, arms (F_n_a F_c_a F_c_b F_n_b), request file `reports/data/nd_s208c_cachepairs.json` (sha256 7ae1dd924bbe5fd6…), 200 calls per arm, build pin-hmxcap 29fde96d6 with ND_HMX_NHVX=1, model sha 5aa3ece50ab33d09, date pin, validity V1-V5 (incl. V3b), measure and readings **unchanged**. Changed only as in M9-S208b: board 1d9c8f40 (SM8750), threads 6 in V2 (`read-c <dir> 6`), cooling gate 42.0 C and 600 s, 90 C stop. Driver `results/nd/run_m9_s208d.sh` = `run_m9_s208c.sh` with exactly those edits (diff in the commit).
**Expected (a guess):** as S208c. If S208c and S208d disagree, both are reported per chip; no pooled reading.
**Note (post hoc, not part of this reading):** S208b's fix arms on prompts 0-19 were valid as arms (200/200 ok) though S208b as a whole was invalid; this registration does not use them.

**M9-S208c result (S, scored 2026-11-30 08:04 laptop clock):** valid (V1, V2, V3, V3b, V4, V5 all true; 4 arms x 200 ok; F_c arms 100 small prompt evals each, F_n 0). **Reading: "the cache does not change the answer"**: warm-copy sets empty in F_c_a and F_c_b (0 of 20 prompts); cold-copy sets {28} and {28} (reported, not read). Run 06:32 to 07:58. **So S208's post hoc observation (7 of 20) did not hold forward on 20 new prompts; it is not claimed.** Raw `results/nd/m9_s208c_sm8650/` (reading.json). Both drafts corrected (Server-side caches).

## Amendment M9-S208e (S, SM8650): S208c's design on S208's own prompts: does S208's set of 7 come back? (fixed 2026-11-30 08:04 laptop clock, BEFORE any S208e call; Shubham: "dont let board be idle queue things")
**Why.** S208 (prompts 0-19) showed 7 of 20 cached replies differing from uncached, the same 7 in both arms; S208c (prompts 20-39) showed 0. Either those 7 prompts really answer differently when cached, or S208's session did something S208c's did not. A rerun on S208's prompts separates the two.
**Design.** M9-S208c unchanged (fix arms F_n_a F_c_a F_c_b F_n_b, 200 calls each, cap pin-hmxcap 29fde96d6 with ND_HMX_NHVX=1, ND_CACHE_PROMPT=1 on F_c, model sha 5aa3ece50ab33d09, date pin, cooling 35.1 C and 600 s, 90 C stop, validity V1-V5 with V3b) except the request file: **S208's** `reports/data/nd_s208_cachepairs.json` (sha256 275f93b530763328…).
**Reading:** 1 **"S208's set repeats"**: F_c_a and F_c_b warm varying 0, and both warm-copy sets equal S208's {0, 1, 3, 4, 6, 13, 16} exactly; 2 **"the cache does not change the answer"**: both sets empty; 3 **"mixed"** otherwise.
**Expected (a guess):** none stated (S208 and S208c point opposite ways).
**Code:** `bench/nd_s208.py` score_e / `read-e`; `tests/test_nd_s208.py` 22 tests (S208's own data reads "S208's set repeats"; mutation S208_SET minus "6" caught). Driver `results/nd/run_m9_s208e.sh` (S208c's driver with S208's request file).

**M9-S208d result (G, 2026-11-30 09:0x laptop clock; run 07:50-09:04, SM8750):** valid (V1-V5, V3b all true). Reading **"the cache changes the answer, repeatably"**: warm copy's modal text differs from the uncached one on prompt 31 in both F_c_a and F_c_b (set {31} = {31}). Reported, not read: cold copies differ on prompt 27 in both. **Disagrees with M9-S208c (SM8650, "the cache does not change the answer")**; per the registration both are reported per chip, no pooled reading. Cause not tested.

**M9-S208e result (S, scored 2026-11-30 09:36 laptop clock):** valid (V1-V5, V3b all true; 4 arms x 200 ok; F_c warm varying 0 / 0, cold varying 1 / 1). **Reading: "S208's set repeats"**: warm-copy sets in F_c_a and F_c_b both exactly {0, 1, 3, 4, 6, 13, 16}; cold-copy sets {0, 1, 3, 11, 13, 16} in both (as S208; reported). Run 08:04 to 09:32. So on S208's prompts the cached reply differs from the uncached one on the same 7 prompts in a second session; on S208c's new prompts 0 (8 Gen 3) and on S208d's 1 (8 Elite). Prompt-dependent; cause not tested. Raw `results/nd/m9_s208e_sm8650/`.

## Amendment M9-S208f (S, SM8650): how often does the cache change the answer with the fix on? (fixed 2026-11-30 09:38 laptop clock, BEFORE any S208f call; Shubham: "dont let board be idle queue things")
**Why.** Cached-vs-uncached text sets so far: 7 of 20 (S208, repeated in S208e), 0 of 20 (S208c), 1 of 20 on the 8 Elite (S208d). The rate is uneven across prompt sets; 60 more prompts give an estimate for the paper.
**Design.** M9-S208c unchanged (fix arms F_n_a F_c_a F_c_b F_n_b, cap pin-hmxcap 29fde96d6 with ND_HMX_NHVX=1, ND_CACHE_PROMPT=1 on F_c, model sha 5aa3ece50ab33d09, date pin, 35.1 C and 600 s cooling, 90 C stop, 5 reps, first 2 calls set aside, validity V1-V5 with V3b and V4's >= 80 small evals unchanged) except the prompts: **requests 40-99 of `reports/data/nd_requests.json`** (60 agent prompts, none in S208 / S208c), cold/warm pairs, `python -m bench.nd_s208 build-f` → `reports/data/nd_s208f_cachepairs.json` (sha256 309664010c4f35e4…); so **600 calls per arm** (V1 and V3b use 60).
**Reading:** as S208c: 1 "the cache changes the answer, repeatably" (both F_c warm varying 0, sets equal, non-empty); 2 "the cache does not change the answer"; 3 "mixed". **Estimate reported:** k of 60 per F_c arm. Reported, not read: cold-copy sets.
**Expected (a guess):** 1, with k small (1-10).
**Code:** `bench/nd_s208.py` build-f / read-f (score_c gains n); `tests/test_nd_s208.py` 25 tests; mutations caught: V1 using 200 instead of 600, F_N 60→59. Driver `results/nd/run_m9_s208f.sh`. ~3 h.

**M9-S208f result (S, 2026-11-30 12:40 laptop clock; run 09:38-12:38, SM8650):** **no reading: invalid (V3_fix_holds_cold)**. V1, V2, V3b, V4 (300 of 600 small evals per F_c arm), V5 pass; 0 failed calls. V3 fails because each no-cache fix arm has one cold copy varying: prompt 42c in both F_n_a and F_n_b, log-prob only (same token ids and text in all 5 reps). By the registered rule the run has no reading and no estimate. Reported, not read: the warm reply's text differed from the uncached modal text on the same 13 of 60 prompts in both F_c arms (49 54 65 67 71 74 75 77 79 80 87 88 94); F_c cold copies varying: 40c (text, in both arms) and 41c (log-prob only).
**Post hoc observation (not registered, cause not tested):** every varying copy in all four arms differs only between rep 0 and reps 1-4 (reps 1-4 identical), and only on the first three prompts of the arm (40, 41, 42). Chip 29-31 C at each arm start, 62-64 C at each end.

## Amendment M9-S209 (11.42, G, SM8750): is the bug still in the newest llama.cpp master, and does the master's own one-HVX setting repeat? (fixed 2026-11-30 10:58 laptop clock, BEFORE any S209 call, preflight included; Shubham TASKS 2026-11-30 09:36 and 10:09: cap arm (b), "draft the 11.42 registration from M9-S59's design")
**Why.** M9-S59 (17 Nov, master a49db739f) read "persists". 11.42 re-checks near submission on the newest master, with the one setting a user of master can turn on without code changes (no patch).
**Build.** llama.cpp master **9a278b02b83d476d7c9758c8c91e32392f896e66** (tag b12855, 30 Nov), no patches; `results/nd/packages/master-9a278b02b.BUILD_RECORD.txt` (image v0.8 by digest, preset arm64-android-snapdragon-release, 144/144 files checked); staged at `/data/local/tmp/llm/nd_m3/master-9a278b02b` (22 files sha256 equal to the manifest, `--version` commit 9a278b02b). The driver re-checks six key files' sha256 and the version before any call.
**Arms** (M9-S59's runner `bench/nd_queue.sh`, NPU lane, Llama 3.2 3B Q4_0 sha 5aa3ece50ab33d09, `reports/data/nd_m9_first20.json` x 5 = 100 calls each, a fresh server each, first 2 calls set aside): **D_a** (default), **N1_a** (`GGML_HEXAGON_NHVX=1`), **N1_b**, **D_b**. Cooling gate 42.0 C and >= 600 s (the SM8750's gate since M9-S198), stop if the chip reads >= 90 C after an arm. M9-S59's T3, N6 and UB arms are not repeated.
**Preflight (not counted, before D_a).** One server start at the default, no call; `bench.nd_s209 lane` must find `hwinfo: threads N, hvx M`, `offloaded 29/29 layers` and `HTP0 model buffer size` > 0 in this launcher build's lane log. If any line is missing the driver stops; the parse is then fixed and recorded here before any counted call, never after.
**Validity.** Every arm >= 100 rows and >= 95 % answered; every lane log shows all 29 layers offloaded and a nonzero HTP0 buffer; N1 arms show hvx 1; the D arms' hvx is logged, not set (M9-S59 addendum: "default" = master's own default).
**Measure (M9-S59's).** Per arm: share bit-identical (M9-17 primary, `bench.nd_probs` jitter on calls 3-100), prompts varying (bit-level record), failed calls, median call.
**Reading (M9-14 / M9-S59, unchanged):** **"persists on the newest master"**: D < 0.95 in both passes; **"fixed at the default"**: D >= 0.99 in both; **"partly"** otherwise. **Reported beside it:** N1 shares (repeats iff >= 0.99 in both) and the N1 cost (median call D vs N1), as M9-S59 reported its T arms.
**Expected (a guess):** "persists"; N1 repeats. Limits: one chip (M9-S209b = the same on the SM8650), one model, the 20 agent prompts.
**Code.** `bench/nd_s209.py` (lane, read), `tests/test_nd_s209.py` 10 tests incl. the share on M9-S59's real D_a (0.1157, 18 varying, 1 failed = its log); mutations caught: PERSIST 0.95->0.4 (test_persists), N1 hvx == 1 -> >= 1 (test_n1_lane_must_show_one_hvx), MIN_OK 0.95->0.9 (test_answered), SKIP 2->0 (test_first_two_calls_set_aside). Driver `results/nd/run_m9_s209.sh`.

## Amendment M9-S209b (11.42, S runs on the SM8650): M9-S209 unchanged on the 8 Gen 3 (fixed with M9-S209)
Same build, arms, preflight, validity, measure and reading; changed only: board ab8f6592 (SM8650, htp-v75 from the same package), cooling gate 35.1 C. Shubham stages the package (`results/nd/packages/master-9a278b02b.tar.gz`, sha256 b57643f0b456541e...) after M9-S208f. If S209 and S209b disagree, both are reported per chip; no pooled reading.
**M9-S209b run note 1 (S, 2026-11-30 11:11 laptop clock, before any S209b call):** driver `results/nd/run_m9_s209b.sh` = G's run_m9_s209.sh with only the registered changes (serial ab8f6592, SM8650 check, gate 35.1 C, `libggml-htp-v75.so` in the six-file sha check) plus the manifest path (the repo copy `results/nd/packages/master-9a278b02b.MANIFEST.sha256`). Chain `results/nd/chain_s209b_sm8650.sh`: waits for S208f's driver, checks the tarball sha256 (b57643f0…), unpacks it in S's scratch folder, stages it with G's stage script (serial, source and manifest overridable by env; defaults unchanged), then runs the driver (preflight first).

**M9-S209 result (G, 2026-11-30 12:0x laptop clock; run 10:58-11:56, SM8750):** valid (complete, answered, lanes, shares; preflight lines all present: threads 8, hvx 6 at the default, 29/29 layers, HTP0 1911.9 MiB). **Reading "partly"**: share bit-identical D_a 0.9422 (1 prompt varying), D_b 1.000 (0 varying); 0 failed calls. Beside it: N1_a 1.000, N1_b 1.000 (0 varying; "N1 repeats"); median call D 1.546 / 1.561 s, N1 3.336 / 3.239 s (about 2.1x). Compared with M9-S59 (master a49db739f, 17 Nov, D 0.1157 with 18 prompts varying): the default varies far less on this master; not tested why (no commit between them examined).

## Amendment M9-S209c (G, SM8750): replication of M9-S209 (fixed 2026-11-30 11:59 laptop clock, BEFORE any S209c call; Gagan: "dont let board sit idle take wise decisons"; nothing else registered for the SM8750; same pattern as M9-S198c/d)
**Why.** M9-S209's "partly" rests on one varying prompt in one pass (D_a 0.9422, D_b 1.000). 11.42 is the paper's top open item, so the same run is repeated before it is quoted.
**Design.** M9-S209 unchanged (build 9a278b02b, staged package, arms D_a N1_a N1_b D_b, 100 calls each, preflight, cooling 42.0 C / 600 s, 90 C stop, scorer `bench.nd_s209 read <dir> 29`); driver `results/nd/run_m9_s209c.sh` = `run_m9_s209.sh` with only the output folder and run name changed.
**Reading.** S209c's own reading by M9-S209's rule. Then **"replicates"** iff valid and its reading text equals S209's ("partly"); else **"does not replicate"**. Both runs are reported; no pooling. Also reported: D shares and prompts varying per pass.

**M9-S209c result (G, 2026-11-30 13:0x laptop clock; run 11:59-12:57, SM8750):** valid (complete, answered, lanes, shares; preflight lines present). Reading **"fixed at the default"**: D_a 1.000, D_b 1.000 (0 prompts varying); N1_a 1.000, N1_b 1.000; 0 failed; median call D 1.555 / 1.559 s, N1 3.238 / 3.326 s. **Does not replicate** M9-S209 ("partly"). Both reported, no pooling: across the two runs the default varied on 1 prompt in 1 of 4 passes (S209 D_a, 0.9422), and NHVX=1 never varied.

## Amendment M9-S209d (G, SM8750): M9-S209 on 60 new prompts (fixed 2026-11-30 13:36 laptop clock, BEFORE any S209d call; Shubham TASKS 2026-11-30 13:14)
**Why.** M9-S209 ("partly") and M9-S209c ("fixed at the default") disagree on one prompt in one pass; 20 prompts cannot say whether the newest master's default still varies. Three times the prompts gives the rate.
**Design.** M9-S209 unchanged (build 9a278b02b staged, arms D_a N1_a N1_b D_b with `GGML_HEXAGON_NHVX=1` on N1, preflight, cooling 42.0 C / 600 s, 90 C stop, first 2 calls set aside, measure, validity rules) except the prompts: **requests 40-99 of `reports/data/nd_requests.json`** (none in nd_m9_first20.json, which is requests 0-19), file `reports/data/nd_s209d_requests.json` (sha256 ad60178473fd1442…) x 5 reps = **300 calls per arm**; V1 "complete" at >= 300 rows. Scorer `bench.nd_s209 read <dir> 29 60` (new optional prompt count; default 20 keeps S209 / S209c's scoring: both rescored byte-identical). Driver `results/nd/run_m9_s209d.sh` = `run_m9_s209.sh` with only the request file (sha checked), output folder, run name, 300-row skip check and scorer prompt count changed.
**Reading.** M9-S209's rule unchanged ("persists" D < 0.95 both passes; "fixed at the default" D >= 0.99 both; "partly" otherwise), N1 beside it. Reported per run; **no pooling with S209 / S209c**. Also reported: prompts varying per D pass (of 60).
**Expected (a guess):** "fixed at the default" or "partly" (S209 + S209c: 1 varying prompt in 4 passes of 20). Limits: one chip, one model, the agent prompts.
**Code.** `tests/test_nd_s209.py` 12 tests (+2: 60 prompts need 300 rows, default stays 100; CLI prompt count -> rows); mutations caught: CLI 5 x prompts -> 4 x (test_cli_prompts_argument_maps_to_rows), V1 using the default WANT instead of the passed count (same test).

**M9-S209b result (S, 2026-11-30 13:44 laptop clock; run 12:39-13:43, SM8650):** valid (complete, answered, lanes, shares; staged 22 files, board sha256 equal to the manifest; preflight: threads 6, hvx 4 at the default / 1 on N1, all layers, HTP0 1911.9 MiB). **Reading "fixed at the default"**: D_a 1.000, D_b 1.000 (0 prompts varying in either); 0 failed calls. Beside it: N1_a 1.000, N1_b 1.000 ("N1 repeats"); median call D 2.075 / 2.064 s, N1 3.687 / 3.692 s (about 1.8x). Same reading as M9-S209c and not M9-S209 on the SM8750; reported per chip, no pooling.

## Amendment M9-S209e (S, SM8650): M9-S209d on the 8 Gen 3 (fixed 2026-11-30 13:44 laptop clock, BEFORE any S209e call; SM8650 free after M9-S209b; Shubham: "dont let board be idle queue things")
**Why.** M9-S209b read "fixed at the default" on 20 prompts; the same 60-prompt rate as M9-S209d, on the second chip.
**Design.** M9-S209d unchanged (requests 40-99, `reports/data/nd_s209d_requests.json` sha256 ad60178473fd1442…, 300 calls per arm, arms D_a N1_a N1_b D_b, scorer `bench.nd_s209 read <dir> 29 60`) with only M9-S209b's board changes (serial ab8f6592, SM8650 check, gate 35.1 C, `libggml-htp-v75.so` in the six-file check, manifest `results/nd/packages/master-9a278b02b.MANIFEST.sha256`; package already staged by M9-S209b and sha-checked again by the driver). Driver `results/nd/run_m9_s209e.sh`: `diff` against run_m9_s209b.sh shows exactly S209d's changes.
**Reading.** M9-S209's rule, as M9-S209d; reported per run and chip, no pooling. Also reported: prompts varying per D pass (of 60).
**Expected (a guess):** "fixed at the default". ~2.5 h.

**M9-S209e result (S, 2026-11-30 15:33 laptop clock; run 13:44-15:30, SM8650):** valid (complete 300 rows per arm, answered, lanes, shares; package sha256 re-checked; lane lines threads 6, hvx 4 at the default / 1 on N1, all layers, HTP0 1911.9 MiB). **Reading "fixed at the default"**: D_a 1.000, D_b 1.000 (0 of 60 prompts varying in either); 0 failed calls. Beside it: N1_a 1.000, N1_b 1.000; median call D 2.281 / 2.349 s, N1 3.682 / 3.681 s. Reported per run; no pooling with S209b.

## Amendment M9-S209f (S, SM8650): same-day control: does the 11 Nov master still vary today? (fixed 2026-11-30 15:33 laptop clock, BEFORE any S209f call; SM8650 free after M9-S209e; standing "dont let board be idle")
**Why.** M9-13 (13-15 Nov, SM8650) ran master `adde94c11` (11 Nov) at its default: bit-identical share 0.0 in both passes. Today the newest master 9a278b02b reads "fixed at the default" on the same board (M9-S209b, M9-S209e). Without a same-day run of the older master, the change cannot be put on the code rather than on the board, its firmware or the day.
**Design.** M9-S209b unchanged (arms D_a N1_a N1_b D_b, 100 calls each, `nd_m9_first20.json` x 5, the 3B sha 5aa3ece5…, `GGML_HEXAGON_NHVX=1` on N1, preflight, 35.1 C / 600 s cooling, 90 C stop, first 2 calls set aside, scorer `bench.nd_s209 read <dir> 29` unchanged) except the build: master `adde94c11` already on the board at `nd_m3/master-adde94c` (staged 2026-11-13 for M9-13; `--version` prints commit adde94c11). No build manifest is kept on the laptop, so the six checked files' sha256 were read from the board now, before any call, into `results/nd/packages/master-adde94c11.board-sha256.txt`; the driver checks them against it (this pins the files for the run; it does not prove they are the files M9-13 used). Driver `results/nd/run_m9_s209f.sh` = run_m9_s209b.sh with only the build, manifest path, output folder and run name changed.
**Reading** (the scorer's text, then mapped here): scorer "persists on the newest master" (D < 0.95 both passes) = **"the older master still varies today"**: the change from M9-13 to M9-S209b/e is in the code between adde94c11 and 9a278b02b. Scorer "fixed at the default" (D >= 0.99 both) = **"the older master repeats today too"**: today's "fixed" readings cannot be put on the code. "partly" = **"mixed"**. N1 reported beside it.
**Expected (a guess):** "the older master still varies today". ~1.1 h.

**M9-S209f result (S, 2026-11-30 16:50 laptop clock; run 15:33-16:49, SM8650):** valid (complete, answered, lanes, shares; six files equal to the recorded board hashes; `--version` commit adde94c11; lane lines threads 6, hvx 4 / 1, all layers, HTP0 1911.9 MiB). Scorer text "persists on the newest master" = **"the older master still varies today"**: D_a 0.0017, D_b 0.000 (20 of 20 prompts varying in both); N1_a / N1_b 1.000 / 1.000. Median call D 3.179 / 3.199 s, N1 5.966 / 5.992 s. Same board, same day, same prompts and design as M9-S209b (newest master: D 1.000 / 1.000, 2.07 s): the change is in the llama.cpp code between adde94c11 (11 Nov) and 9a278b02b (30 Nov); which commit is not identified.

## Amendment M9-S209g (S, SM8650): does the newest master hold under ST-1's stress? (fixed 2026-11-30 16:50 laptop clock, BEFORE any S209g call; SM8650 free after M9-S209f; standing "dont let board be idle")
**Why.** M9-S209b/e test the 20 / 60 short agent prompts. The paper's headline stress is ST-1 (12 long prompts, 300 calls back to back), where the pinned default varied on 12 of 12 prompts (285 odd calls of 300) on this board. "Fixed on master" needs the stress the paper uses.
**Design.** ST-1 arm D unchanged (`reports/data/nd_stress_ids.json` sha256 a3fc2c53…, `bench.nd_stress run --reps 25` = 300 calls in one server session, 16 answer tokens, temperature 0, no prompt cache; cooling 35.1 C / 600 s; `bench.nd_stress analyse`, unchanged) except the build: master 9a278b02b at its default (package and sha check as M9-S209b). Two passes, **M_a** and **M_b**, each its own server start. 90 C stop. Driver `results/nd/run_m9_s209g.sh`.
**Validity:** each pass 300 calls, failed 0 (nd_stress's own count), lane log shows all 29 layers and a nonzero HTP0 buffer (`bench.nd_s209 lane`).
**Reading:** both passes "holds" (nd_stress: no prompt varying, no failure) = **"the newest master holds under stress"**; both "varies" = **"varies under stress"**; otherwise **"mixed"**. Reported beside it: odd calls, prompts varying, median call, chip temperatures; set beside ST-1's D (pinned default) and C (our fix: holds, 3.559 s), not pooled.
**Expected (a guess):** "holds under stress". ~1 h.

**M9-S209g result (S, 2026-11-30 17:39 laptop clock; run 16:50-17:38, SM8650):** valid (300 calls per pass, failed 0, lane threads 6 / hvx 4, 29 of 29 layers, HTP0 1911.9 MiB; package sha256 equal to the manifest). **Reading "the newest master holds under stress"**: M_a and M_b "holds" (0 of 12 prompts varying, 0 odd calls, 0 garbage). Median call 1.909 / 1.913 s; chip 32.4 / 32.9 C at start, 59.3 / 59.4 C at end. Beside it (ST-1, 19-20 Nov, not pooled): pinned default D 12 of 12 varying, 285 odd, 3.682 s; our fix C holds, 3.559 s.

**Corrections to G's entries (2026-11-30 14:0x laptop clock; no reading changes).** (1) *M9-S198d result:* the "arm-start temps 83.4/86.1/87.2/87.2 C" are the CPU temperatures at each arm's **end**. The starts in `run.log` are 38.4 (D_a), 78.0 (C_a), 81.5 (C_b), 84.6 (D_b) C, all under the 90 C start rule. (2) *M9-S209d code line:* the second mutation (V1 using the default WANT) was first checked in place, and its outcome was probably that of the previous mutation (same file size within the same second, stale `.pyc` read through the CLI test's subprocess). Re-run on a clean copy: caught by both `test_s209d_sixty_prompts_need_300_rows` and `test_cli_prompts_argument_maps_to_rows`. The compiled scorer used by the running S209d was compared with its source: same code.

**M9-S209d result (G, 2026-11-30 14:5x laptop clock; run 13:36-14:48, SM8750): no reading: incomplete (lost link).** D_a 300/300 and N1_a 300/300 rows ended normally. N1_b: 58 answered, then 1 "Remote end closed connection" and 241 "Connection refused" when the link dropped (14:37:55); D_b never started (the old server still held port 8080). The scorer was **not run** and no share from D_a or N1_a has been looked at, so a retry can be decided blind. Not rerun: no retry is registered. The leftover server (ours) was stopped after its lane log was saved (`N1_b.lane.late.log`: hvx 1, 29/29). The board did not reboot (uptime 7.9 days, adbd the same age).
**The lost forward: its proximate cause is found (also for M9-S198c).** The laptop's adb server log (`loss_evidence/adb_server_usb_29_30nov.txt`; same adb server pid 67799 throughout) shows the **USB transport to 1d9c8f40 terminating** (`usb_read failed e00002ed`) at 14:37:55, N1_b's failure time, and 14 times between 14:29 and 14:40. M9-S198c's two losses (17:36:21 and 17:52:20 on 29 Nov) each coincide with a termination to the second. Controls: none in M9-S198d (21:04-00:24) nor the load diagnostic (18:43-19:28); the one at 00:49:33 on 30 Nov had no failed call (S208b was between arms; each arm re-forwards). The device reconnects within seconds, but the 8080 forward is not restored. **Correction:** the S198c result replaced run note 1's "USB drop" with "lost forward, cause unexplained, adb stays connected"; the USB drop was right. **Not established:** why USB drops (cable, port, hub, power or handling).

## Amendment M9-S211 (S, SM8650): does the newest LiteRT stack still vary with two processes? (fixed 2026-11-30 20:49 laptop clock, BEFORE any counted S211 call; Shubham 30 Nov: "check both" (Genie and LiteRT on their newest versions))
**Why.** The paper's LiteRT result (two NPU processes vary: M9-S119 A2 on this board, 65 and 49 of 598 odd; one process holds) used litertlm-android **0.17.1**, dispatch **2.3.2**, qnn-runtime **2.50**. Newer releases exist (checked 2026-11-30 20:49 on Google Maven / Maven Central / GitHub): litertlm-android **0.20.0** (23 Nov), litert-npu-runtime-qualcomm **2.4.1** (28 Nov), qnn-runtime **2.52.0**. The question a reviewer will ask is the same as for llama.cpp: is it fixed now?
**Stack (each file's sha256 in the driver; Maven sha1 of every aar checked against the repository's):** JNI `liblitertlm_jni.so` from litertlm-android-0.20.0.aar (ee16845d…) plus its new dependency `libLiteRt.so` from litert-2.4.0.aar (df7fcd5a…; 0.20.0 does not load without it); `libLiteRtDispatch_Qualcomm.so` 2.4.1 (a5cdbc8d…); QNN 2.52.0 libQnnHtp, libQnnHtpPrepare, libQnnSystem, libQnnHtpV75Skel / Stub; runner = the unchanged `device/litert_jrunner/NdLiteRtNpu.java` compiled against 0.20.0's classes (javac 25 `--release 21`, D8 9.5.34, min-api 30; runner.jar c4ff01d8…), because 0.20.0's classes are Java 25 class files the old javac 21 cannot read. Board folder `/data/local/tmp/llm/nd_litert_npu020` (new; the old folder is untouched). **Model unchanged:** `Gemma3-1B-IT_q4_ekv1280_sm8650.litertlm` (85d2ea51…, compiled with QAIRT 2.34), read in place from the old folder, so only the LiteRT/QNN software differs from M9-S119.
**Smoke (not counted, made before this note while building):** the first VH prompt on the NPU, every NPU marker of M9-S101 note 3 present; reply text identical to M9-S119 A1's modal reply for that prompt; 4.2 s (M9-S119 A1 median for it 4.3 s).
**Arms (order fixed; M9-S119's design unchanged):** **A1** one process; **A2** two processes at once (second list rotated by 10). Each: cool start (>= 10 min idle, cpu <= 35.1 C), 30 blocks of 20 calls per process, one runner process per block, `nd_s117_hard.json` (a543fed8…), 300-piece answers, 95 C watchdog, the NPU check on every block's runner log. A3 and Q are not repeated.
**Measure and validity:** `bench.nd_litert_s117 read` per arm (record = reply text; first 2 calls set aside; holds / varies / fails), each file >= 95 % of its 600 calls, every block log passing the NPU check.
**Reading:** A2 "varies" = **"two processes still vary on the newest LiteRT"**; A2 "holds" = **"the two-process variation is absent on the newest LiteRT"**; A2 "fails" = **"no reading on two processes"**. A1 reported beside it (M9-S119: holds). Set beside M9-S119, not pooled.
**Expected (a guess):** "two processes still vary". **Limits:** one chip (the SM8750 twin could follow), one model file compiled for QAIRT 2.34 (a model compiled with a newer QAIRT is not tested), one prompt set. Driver `results/nd/run_m9_s211.sh`. ~2 h.

**M9-S211 result (S, 2026-11-30 22:59 laptop clock; run 20:49-22:58, SM8650):** **no registered reading on two processes**: A2 is **incomplete** (the 95 C watchdog stopped both runners at 22:57:53, cpu_max_c 95.3 C, after **440 and 447** of 600 rows; validity needs >= 95 %). Every block log passed the NPU check; 0 failed calls. **A1: "holds"** (598 calls, 0 odd, 0 of 20 prompts varying, median 4.68 s; hottest 89.2 C), as M9-S119 A1. **Reported, not read (A2, the calls made):** reply text changed on **7 of 438 and 13 of 445** calls, **5 and 11 of 20** (distinct) prompts; median call 9.48 s (M9-S119 A2: 65 / 598 and 49 / 598, 18 and 19 prompts, 8.15 s, hottest 94.6 C without a trip). The newest stack runs slower with two processes (9.48 vs 8.15 s), and the arm ran hotter.

## Amendment M9-S211b (S, SM8650): M9-S211's A2 again, unchanged (fixed 2026-11-30 22:59 laptop clock, BEFORE any S211b call; board free; standing "dont let board be idle")
**Why.** M9-S211 A2 is incomplete (watchdog at 95.3 C), so the two-process question on the newest LiteRT has no reading. **Design:** M9-S211 A2 unchanged (same stack, files and sha256s, model, prompts, blocks, cool start, 95 C watchdog, NPU check; A1 not repeated); driver `results/nd/run_m9_s211b.sh` = run_m9_s211.sh with only the arm list, output folder and run name changed. **Reading:** M9-S211's A2 rule ("two processes still vary on the newest LiteRT" / "absent" / "no reading"); if the watchdog trips again, "no reading (heat)" and both runs' partial counts are reported. Not pooled with M9-S211. ~1.5 h.

**M9-S211b result (S, 2026-11-30 23:13 laptop clock; SM8650):** **"no reading (heat)"**: cool start at 34.7 C (23:09:01); cpu_max_c 43.8, 64.0, 71.7, 75.2, 77.5, then **95.0 C at 23:11:54** inside the first block; the watchdog stopped both runners after **20 and 19** rows (18 / 17 counted, 0 odd, 0 failed, NPU check passed). M9-S211 A2's partial counts (7 / 438, 13 / 445) stand as reported. A repeat unchanged would meet the same trip, so the next run changes the heat handling (M9-S211c).

## Amendment M9-S211c (S, SM8650): two processes on the newest LiteRT with the heat held down (fixed 2026-11-30 23:13 laptop clock, BEFORE any S211c call; board free; standing "dont let board be idle"; Shubham asleep, conservative choice recorded)
**Why.** Two runs of M9-S211's A2 tripped the 95 C watchdog (one in its first block). The two-process question still has no reading. One LiteRT process holds hot and cool (M9-S119 A1 / A3, M9-S211 A1), so heat is not LiteRT's trigger; holding the heat down keeps the run inside the safety limit without removing the condition under test (two processes at once).
**Design:** M9-S211 A2 (same stack, files, sha256s, model, prompts, call order: each process's same 600 calls, second list rotated by 10; cool start; 95 C watchdog kept; NPU check per block) with two changes, both stated now: (1) **blocks of 5 calls** instead of 20 (120 blocks per process; one runner process per block), (2) **each block of each process starts only at cpu_max_c <= 50 C** (as M9-S119 A3's hold, range 45-55). The two processes still run at the same time; their blocks overlap whenever both are past the gate. Driver `results/nd/run_m9_s211c.sh` (board folders `s211c_*`).
**Reading:** M9-S211's A2 rule ("two processes still vary on the newest LiteRT" / "absent" / "no reading"); validity each file >= 95 % of 600. **Reported beside it:** the share of each process's calls that overlapped the other process in time (from block start / end times), the hottest and median temperature, gate waits. Not pooled with M9-S211 / S211b.
**Limits:** shorter blocks mean more engine reloads; the gate makes the processes overlap less than in M9-S119 A2, which the overlap share shows. **Expected (a guess):** "two processes still vary". ~3-4 h (gate waits).

**M9-S211c result (S, 2026-12-01 01:58 laptop clock; run 23:13-01:57, SM8650):** valid (600 / 600 rows per process; 0 failed; every block log passed the NPU check; no watchdog trip; hottest 79.9 C, median 64.3 C). **Reading "two processes still vary on the newest LiteRT"**: process 1 0 of 598 odd (0 of 20 prompts), **process 2 5 of 598 odd, 5 of 20 distinct prompts** (text). Median call 8.31 s per process. **Overlap share (reported beside):** about **0.83** of each process's generation time overlapped the other (estimate from each block's end time on the laptop minus its summed call latencies; engine load time between blocks not counted). Beside it, not pooled: M9-S119 A2 (old stack, blocks of 20, no gate) 65 / 598 and 49 / 598; M9-S211 A2 (new stack, incomplete) 7 / 438 and 13 / 445. The newest stack still varies with two processes, at a lower rate in this run (5 of 1,196 calls against 114 of 1,196 on the old stack, with shorter blocks, a heat gate and less overlap: not a like-for-like rate comparison).

## Amendment M9-S209h (G, SM8750): full retry of M9-S209d (fixed 2026-11-30 21:27 laptop clock, BEFORE any S209h call; Shubham TASKS 2026-11-30 15:13 "yes, a full retry in a new folder ... with the S198d watchdog"; Gagan: "try it again")
**Why.** M9-S209d gave no reading (USB link lost in N1_b). Its D_a / N1_a are never scored and were not looked at; kept as evidence only.
**Design.** M9-S209d unchanged (build, requests 40-99 file sha ad60178473fd1442, arms D_a N1_a N1_b D_b x 300 calls, preflight, 42.0 C / 600 s, 90 C stop, validity, scorer `bench.nd_s209 read <dir> 29 60`, reading rule, no pooling), in a new folder `results/nd/m9_s209h_sm8750`. Driver `run_m9_s209h_driver.sh`: `diff` against run_m9_s209d.sh shows only the run name and folder.
**Link guard** (`run_m9_s209h.sh`; guards the link, not the measure). Before the driver: the board on adb, the Mac on AC power and no adb termination for 10 min in a row. During it: S198d's 5 s watchdog (first lost forward -> evidence, `<arm>.VOID`, driver, client and lane stopped; no re-forward, no retry, not scored). Two differences from S198d's: it also fires when the board is off adb while our client runs, and it re-checks once after 3 s, so a forward set right after a server launch is not taken for a loss. Tested with a stub adb (no board): waits while the board is absent and restarts the wait at a termination; a clean run ends normally; a lost forward stops the driver and client and leaves no reading.
**Expected (a guess):** "fixed at the default" (S209b, S209c, S209e read so). ~2.5 h.

**Addition to the M9-S209d link note (G, 2026-11-30 21:27 laptop clock): the drops are at the USB hub, not at the board alone.** The Mac's kernel log (`m9_s209d_sm8750/loss_evidence/mac_kernel_usb_30nov.txt`, starts 30 Nov 00:49) sets all 19 board terminations of 30 Nov (00:49-18:54) beside the loss of the **whole hub** (1a86:8095, with its LAN adapter) within 0.4 s: 17 "hardware connection lost", 1 "hardware port disabled" (00:49:33), 1 "reset API call" (14:38:24). So the link that fails is between the Mac and the hub (hub, its cable or plug, the Mac's port, or its power); which of these is **not tested**. The log does not reach 29 Nov, so M9-S198c's two losses are not covered. Some later ones fall with the lid being closed or opened or the Mac waking (16:20, 16:52; on battery); not the ones during S209d as far as the sleep log shows. The board has been absent since 18:54:55; the hub is back since 19:27 without it.

## Amendment ST-1amd (AMD Ryzen AI XDNA 2 NPU through FastFlowLM; the AMD laptop arriving 30 Nov) (fixed 2026-11-30 21:35 laptop clock, BEFORE any call; Shubham 30 Nov: "at 11 we will get the amd npu build the code and setup for the run")
**Question.** Does AMD's NPU give the same answer to the same prompt over a long session, with two NPU processes, and under CPU heat? Third non-Qualcomm NPU maker after Intel (ST-1i) and Apple (ANE).
**Engine.** Mainline llama.cpp has no AMD NPU backend (upstream request #14377 open; only out-of-tree plugins that offload prefill matmuls), so the engine is **FastFlowLM** (`flm serve`, AMD's NPU-only runtime under ROCm, OpenAI-compatible API, default port 52625; XDNA 2 chips: Ryzen AI 300 / Strix / Strix Halo / Krackan / Gorgon). Model **`llama3.2:3b`** (FastFlowLM's own NPU build; not our GGUF, so no weight comparison). If the laptop is XDNA 1 (Ryzen 7040 / 8040), FastFlowLM does not run and this amendment is **not run** (a new note would be needed, e.g. Ryzen AI Software on Windows); that is not a negative.
**Prompts (fixed now).** `reports/data/nd_st1a_requests.json` (sha256 8d0212fed663d097…), **22 distinct**: the 20 agent prompts of `nd_m9_first20.json` (plain user text, 60-token answers, no grammar: FastFlowLM has none) and the **2 distinct** long ST-1 text prompts (T1400, T1900 from `nd_stress_genie.json`, Llama 3 template with the date fixed, split back into system and user, 16-token answers). Found while building this (recorded separately below): `nd_stress_genie.json` holds only 2 distinct texts under its 12 ids, so only 2 are used here.
**Calls.** `bench.nd_amd run`: `/v1/chat/completions`, temperature 0, top_p 1, seed 0, no streaming, log-probabilities with top 5 requested. Fingerprint: the full token record when log-probabilities come back, else the reply text; both levels reported.
**Arms (order fixed; 10-min idle gap before each; driver `results/nd/run_st1a_amd.py`, stdlib Python, Windows or Linux):** **N_a** fresh server, 10 reps x 22 = 220 calls; **N_b** fresh server, 220; **L** one long session, 30 x 22 = 660; **P** two `flm serve` processes at once (ports 52625 / 52626), 220 each, second list rotated by 11 (if the second server cannot start: two concurrent clients on one server, logged as a deviation); **H** every CPU core busy (120-s preheat; on Linux paused at >= 95 C, resumed at <= 90 C, as ST-1i3 note 3), 220. Each arm: one uncounted smoke call first (stop if it fails). First 2 calls of each file set aside (bench.nd_stress).
**NPU evidence (the Intel gap).** Logged raw, not scored: `flm version`, `flm validate`, `flm list` at start; `xrt-smi examine -r aie-partitions` (Linux) or `flm validate` before and after every arm. FastFlowLM has no CPU fallback by design; the log is the evidence that the NPU was in use, and an arm without any NPU evidence is reported as such.
**Measure and reading (`bench.nd_amd read`):** per file nd_stress's analysis at the record level and at the text level. Arm: **"varies"** if any file's text varies; **"varies (log-probabilities only)"** if only records vary; **"fails"** if calls failed and nothing varies; else **"holds"**. Study: **"the AMD NPU varies (<arms>)"** / "text repeats; log-probabilities vary (<arms>)" / "holds where valid; failed arms: …" / **"the AMD NPU repeats in every arm"**. Reported beside it: odd calls, prompts varying, median call, CPU temperature (null where unreadable, never guessed); H counts as hot only if its median CPU temperature is >= 75 C (else "load, not hot").
**Code.** `bench/nd_amd.py`, `tests/test_nd_amd.py` 11 tests (outcomes on a fake server: holds, text varies, log-prob-only separated, failures, two files, study reading, text level without log-probabilities, 22 distinct prompts); mutations caught: text-level scoring keeping the tokens (test_logprob_only_is_separated), TOP_LOGPROBS 5 -> 4 (test_body_is_greedy_with_logprobs). `bench/nd_stress._key` gains `fastflowlm` beside `genie` for the text level (no effect on earlier files: none has that runtime). Dry run on the laptop against a fake server (below) before any real call.
**Name:** ST-1amd (ST-1a is the Apple Neural Engine amendment above). **Expected (a guess):** "the AMD NPU repeats in every arm". **Limits:** one laptop, one model, FastFlowLM only; XDNA 1 not covered.

**ST-1amd note 1 (G, 2026-12-01 01:03 laptop clock, BEFORE any ST-1amd call).** **Machine:** not the laptop of the registration but a shared lab mini-PC reached over SSH (Minisforum X1 Pro per its guide, Ryzen AI 9 HX 470, XDNA 2 `NPU Gorgon Point 1`, aie2p, 8 columns, NPU firmware 1.1.2.64, kernel 7.3.3-1-cachyos, amdxdna 0.10). Gagan: "let's run required tests". **Slurm:** one job (`--gres=npu:1 --cpus-per-task=4 --mem=12G -t 6:00:00`); the lab guide says one job holds the NPU at a time, so no other user's NPU work overlaps; other users' CPU and iGPU jobs may (squeue logged at start and end). **Software, home folder only:** the host's `xrt` 2.25.0 with `xrt-plugin-amdxdna` 2.21.75 cannot load the NPU plugin (undefined symbol; 0 devices; xrt upgraded alone 12 Nov), so the job uses Arch packages xrt 1:2.21.75-14 (sha256 f631a8c1…), xrt-plugin-amdxdna 1:2.21.75-2 (93b1e684…) and fastflowlm 1.0.12-1 (f0afd3b8…), each with a good Arch signature, unpacked under `~/nd_amd/prefix` (LD_LIBRARY_PATH, XILINX_XRT); nothing system-wide changed. `flm validate` in a job sees the NPU, memlock infinity. **Model:** `llama3.2:3b`, model.q4nx sha256 b654a76e…, tokenizer 79e3e522…, "All files verified" by flm. FastFlowLM's default power mode (performance) unchanged. **Deviation: arm H is not run** (loading every core of a shared machine slows other users; and inside a 4-CPU Slurm job it would not be "every CPU core busy"). Driver gains `--arms` (default unchanged, all five; 1 test, mutation `in want` -> `not in want` caught); run with `--arms N_a,N_b,L,P`; the study reading then covers these four arms only and says nothing about heat. Everything else (prompts, calls, order, gaps, scoring) unchanged. CPU temperature is whatever thermal zone is readable. Driver sha256 755f7afe…, bench/nd_amd.py 2b9303c5…

**Finding while building ST-1amd (S, 2026-11-30 21:35; recorded, not resolved):** the ST-1 prompt files are less distinct than their ids say. `nd_stress_genie.json` (Genie arms): **2 distinct texts among 12 ids** (the six sources are identical at 1,400 and at 1,900 tokens). `nd_stress_ids.json` (llama.cpp ST-1 arms): **7 distinct among 12** (all six 1,400-token prompts identical; the 2,500-token ones first differ at token 2,197). Call-level counts (odd calls, rates) are unaffected, since every call was made; **prompt-level counts quoted as "of 12" overstate the number of distinct prompts** (e.g. "12 of 12 prompts vary", Genie "8 / 12 prompts vary", "6 / 6 prompts vary"). Paper wording to be corrected with Shubham's agreement; no run is changed.

## Amendment M9-S212 (G, SM8750): does Genie's successor, GenieX, still change its answers? (fixed 2026-11-30 22:02 laptop clock, BEFORE any counted S212 call; Shubham TASKS 2026-11-30 20:45 "same 'fixed now?' check on Genie's newest stack"; Gagan: "run geniex asked by shubham")
**Why.** M9-G1b (Genie, QAIRT 2.45): calls that ran on the NPU at the same moment changed on 140 / 144, the same calls in sequence on 1 / 144; M9-S121 arm B (hot, back to back): 10 / 300 odd. Qualcomm replaced Genie with GenieX; is it fixed there?
**Engine.** GenieX **v0.12.0** (24 Nov, GitHub `geniex-bench-android-arm64`, archive sha256 64ac3d75… equal to the release's digest), QAIRT **2.51** (`libQnnHtp.so` string v2.51.0.260929181845), 53 files on the board at `/data/local/tmp/llm/nd_geniex/pkg`, each sha256 equal to the manifest (9689798a…). **Model unchanged:** the AI Hub Llama 3.2 1B W4A16 bundle's three context binaries (compiled with QAIRT 2.45; 30af6945… / 9d81ad67… / 04c4e755…), linked from a new folder `nd_geniex/bundle` whose own two files are: `genie_config.json` = the cap-200 greedy config of M9-G1b (top-k 1; reformatted JSON), and `tokenizer_config.json` with a pass-through chat template. The stock template puts the board's date into the prompt (the board clock is wrong and moves); the pass-through sends M9-G1b's raw prompt text. One `geniex-bench --accuracy -n 200 --temperature 0 --seed 42` process per call, as one genie-t2t-run per call.
**Arms (order fixed; cool start >= 10 min and <= 42.0 C before each; 105 C stop, M9-S117 note 1's limit):** **PN** = M9-G1b's plan unchanged on GenieX (144 steps, 288 calls, every launch at <= 80 C); **BN** = M9-S121 arm B's plan on GenieX (one process, no hold, 300 calls); **PO** = M9-G1b unchanged on the old Genie, as **same-day control** (S209f's reason; the board also rebooted today). Runners `bench.nd_genie_pair` / `bench.nd_genie` unchanged; only the board class is new (`bench/nd_geniex.py`). A call counts as failed unless geniex-bench exits 0, prints its result line and that line says NPU.
**Measure and validity.** PN, PO: `bench.nd_g1b read`, unchanged, with its own validity. BN: `bench.nd_stress analyse`, unchanged, text level (first 2 calls aside); >= 95 % of 300 answered, and it counts as a heat test only if its median start temperature is >= 85 C (M9-S121's range); no hold or stop tripped.
**Reading.** PN "more often" = **"GenieX still varies when calls overlap"**; "no concurrency effect shown" = **"overlap effect absent on GenieX"**, and with PO "more often" the difference is put on the software (GenieX / QAIRT 2.51 against Genie / 2.45, not separated), without it only "absent today on both"; "less often" or invalid = as printed, no reading. BN: `nd_stress`'s own state, **"GenieX varies hot"** / **"GenieX holds hot"**; if below 85 C, "not hot". Set beside M9-G1b and M9-S121, not pooled.
**Found now (Shubham's ST-1 finding, 21:35, also covers M9-G1 / G1b / S121):** the six prompts of `nd_stress_genie_1400.json` are **one and the same text** (checked: one distinct prompt of six). "Every prompt" / "6 prompts vary" in those runs means repeats of one prompt; call-level counts stand. Kept unchanged here for comparability; so PN / BN / PO test **one prompt**.
**Smoke (not counted, before this note):** a short prompt once; the 1,400-token prompt three times (6.6 s, 200 tokens, on the NPU, QnnDsp log lines, result line "plugin=qairt device=npu(id=NPU)"); two processes at once on the short prompt, completion only. The 1,400-token replies of the smoke were not compared with each other. GenieX's reply differs from Genie's on the same prompt (seen in the one printed): different engine, not a variation.
**Code.** `tests/test_nd_geniex.py` 6 tests; mutations caught: 200 -> 100 tokens, NPU check dropped, exit code ignored, reply text cut. One check ("[ok ]" apart from the NPU line) survived its mutation as redundant and was merged into the NPU check.
**Expected (a guess):** "GenieX still varies when calls overlap". **Limits:** one prompt, one model, one chip; the context binaries are QAIRT 2.45's (a bundle compiled for 2.51 is not tested); closed kernels. About 2.5 h*. Link: the board is still on the USB hub; each call is its own adb command, adb terminations per arm are logged, and a dropped call counts as failed.
**Deviation noted:** the SM8750 order is now M9-S212 first (Gagan), then M9-S209h (waiter stopped before any call) and the LiteRT twin of M9-S211 (not registered).

**M9-S212 note 1 (G, 2026-11-30 22:0x laptop clock; a deviation, recorded at once).** PN started at 22:02:50 (33.4 C), about 40 s after the last uncounted smoke call (22:02:1x), not >= 10 min after it: the driver assumed an idle board at its own start. The temperature half of the rule (<= 42.0 C) was met and PN gates every launch at <= 80 C; PN is kept and not restarted. BN and PO wait the full 10 min.

## Amendment M9-S213 (S designs, G runs on the SM8750): Genie's overlap effect on six DISTINCT prompts (fixed 2026-11-30 22:33 laptop clock, BEFORE any S213 call; Shubham 30 Nov: "ok queue this", to the re-run of the overlap test with distinct prompts)
**Why.** M9-G1b's "140 / 144 concurrent vs 1 / 144 sequential" used `nd_stress_genie_1400.json`, whose six prompts are one text (found 30 Nov; also M9-G1, M9-S121). The overlap claim therefore rests on one prompt. This repeats M9-G1b with six different prompts.
**Prompts (fixed now):** `reports/data/nd_genie_distinct_1400.json` (sha256 c976abce43a072a6…): for each of the same six FaultExplainer sources (0-5 of `ext_faultexplainer_requests.json`), the same Llama 3 header (date 23 Sep 2023) + the shared TEP process description cut short + **that source's own fault-data tail** (the sources differ only there; ~435 tokens each), 1,399-1,400 tokens by the Llama 3.2 tokenizer; all six distinct (checked). Deviation stated now: each prompt now ends with the source's data and instructions, where the old text ended mid-description, so the content changes as well as the distinctness.
**Design, measure, reading, validity:** **M9-G1b unchanged** (Genie 1B W4A16 AI Hub bundle on QAIRT 2.45, its config and context binaries sha256-checked; 144 steps, slot A prompt s mod 6, slot B (s + 3) mod 6; block con, seq, seq, con; ≤ 80 °C gate on every launch; cool start; `bench.nd_g1b` with two-sided Fisher at α 0.01; every validity rule) except the prompt file. **Added, reported beside the reading:** the number of the six distinct prompts with at least one changed concurrent call, and with at least one changed sequential call.
**If M9-S212 shows GenieX still varying under overlap**, G may register **M9-S213b** = this design on GenieX 0.12.0 before any call; otherwise not run.
**Expected (a guess):** "concurrent Genie calls change their answers more often", on most of the six prompts. **Limits:** one model, one chip; the reading covers these six prompts. **Driver:** G's (M9-G1b's driver with only the prompt file and output folder changed; G records the driver sha in a note before any call). ~2-2.5 h. **Slot:** SM8750 after M9-S212, before M9-S209h unless G prefers otherwise.

**M9-S212 result (G, 2026-11-30 23:12 laptop clock; ran 22:02:43-23:11:00, adb terminations 0 in every arm).** **PN: no reading** (invalid: references). Stopped by the 105 C stop after 40 of 288 calls (cpu_max_c 105.0 at 22:07:31). **PO: no reading** (invalid: references). Stopped after 22 of 288 calls (105.8 at 23:10:58). Registered HOT handling: not rerun. **BN: complete, 300 / 300 answered, `nd_stress` "holds" (1 distinct reply, 0 odd), but median start 71.5 C (max 78.4; 0 of 300 starts >= 85 C) < 85, so "not hot"; not a heat test and no "GenieX holds hot".** M9-S121 arm B had median 93.8 C (10 / 300 odd), so the two are not at equal heat.
**Counts in the calls made before the stops (descriptive, not a reading):** PN (GenieX) concurrent 0 of 20 changed, sequential 0 of 20; PO (old Genie, same evening) concurrent 9 of 10 changed, sequential 0 of 12. One prompt (six ids, one text). This is the direction "GenieX does not vary under overlap, old Genie does" but it did not pass the registered validity and is not claimed.
**Error of mine in the registration.** "PN = M9-G1b's plan unchanged" was not exact: M9-G1b's driver had **no** 105 C stop; I added one (M9-S117 note 1's number, set for VERY HARD). M9-G1b logged no temperatures during calls, only each launch's start (<= 80 C), so whether it also passed 105 C is unknown; that the stop, not the board or the stack, ended the arms is known, why the spikes reached 105 is not established. **Not done on my own:** dropping the stop for a PN / PO retry (loosening a safety limit, and it would change the registered run); a retry needs a new registration and Shubham's or Gagan's word on the stop. **M9-S213b** (registered as run only if S212 shows GenieX varying) is therefore **not** triggered.

**M9-S213 note 1 (G, 2026-11-30 23:1x laptop clock, BEFORE any S213 call).** Driver `results/nd/run_m9_s213.sh` (sha256 97186a3f…) is M9-G1b's with only its name, output folder, prompt file (c976abce…, 6 distinct prompt texts, re-checked) and registration check changed; runner `bench.nd_genie_pair` (c53c58b3…) and scorer `bench.nd_g1b` (19306f43…) untouched. No 105 C stop, as registered; M9-S212's PN / PO, which had one, reached 105.0 / 105.8 C at the same <= 80 C launch gate. Started >= 10 min after S212's last call (23:10:59). "Distinct prompts with a changed call" will be counted from `pairs.jsonl` after the run, reference = modal sequential reply per id, as `bench.nd_g1b` does. Order on the SM8750: S213, then M9-S209h.

**M9-S213 result (G, 2026-11-30 23:54 laptop clock; ran 23:26:16-23:37:32, 288 calls, no adb termination in the laptop's adb log after 21:42:37): no reading** (invalid: answered). 64 of 288 calls answered (concurrent 40 / 144, sequential 24 / 144; needs >= 95 % each); the 224 others exited 0 with no reply text. The scorer's "concurrent changed 28 / 40" is **not usable**: `bench.nd_g1b` has no sequential reference for five of the six prompts (0 answered sequential calls), so their 17 answered concurrent calls (5 + 3 + 2 + 2 + 5) count as changed automatically; the "references" check passes because it only sees prompts with a sequential answer (gap in the scorer, not changed). **Per prompt, the six distinct prompts:** only D1400_s4 has both modes: concurrent 11 of 23 changed, sequential 0 of 24. The other five: sequential 0 of 24 answered each; concurrent answered 5, 3, 2, 2, 5 of 24 (s0, s1, s2, s3, s5). Descriptive: with the same prompt, overlap can change whether there is any reply; not a reading. Registered extra (prompts with >= 1 changed call): concurrent 1 of 1 comparable (s4), sequential 0 of 1; the other five cannot be compared.
**Cause of the failures, tested (two uncounted diagnostic calls, 23:53, old Genie, alone, one each; not counted; stdout in `results/nd/m9_s213_sm8750/diag/`).** D1400_s0 unchanged: rc 0, prompt echoed, then `[END]` with no `[BEGIN]` (0 answer tokens). D1400_s0 + `<|eot_id|><|start_header_id|>assistant<|end_header_id|>` + blank line: an answer (`[BEGIN]` present). So the prompt text ends in a complete instruction with no assistant turn, and the model ends at once; the adapter reads a missing `[BEGIN]` as an error. One call each, one prompt of six: shown for s0, not for s1, s2, s3, s5. The old text ends mid-sentence, so it was continued. Files pushed for the diagnostic: `/data/local/tmp/llm/nd_diag/s213_{raw,turn}.txt` (left on the board).

## Amendment M9-S213r (S designs, G runs on the SM8750): M9-S213 re-run with the prompt file corrected (fixed 2026-12-01 00:15 laptop clock, BEFORE any S213r call; G 23:54 asked for a corrected file and the re-run)
**Why.** M9-S213 has no reading (64 of 288 answered): S's prompt file `nd_genie_distinct_1400.json` ended each prompt after the user text with **no assistant turn**, so the model stopped at once on five of six prompts (G's diagnostic on s0). S's error. (The old one-text file ended mid-sentence, so the model continued the text; the new prompts end with a complete instruction, where the missing header matters.)
**Prompts (fixed now):** `reports/data/nd_genie_distinct_1400_r.json` (sha256 7e77906cff224954…): the same construction with `<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n` appended; **size kept at 1,400 tokens** (the shared description is cut by the header's tokens; all six exactly 1,400 by the Llama 3.2 tokenizer; six distinct; all end with the assistant turn, checked). Answer to G's question: the size does not move.
**Design, measure, reading, validity:** M9-S213 unchanged (= M9-G1b with the prompt file changed; G's S213 driver with only the prompt file, folder and name changed). **Scorer gap (G):** the reference check passes a prompt with no answered sequential call, so empty replies count as "changed". **Before any S213r call** the scorer must treat a prompt with fewer than 10 answered sequential calls as a validity failure (as M9-G1b's validity text already says) and exclude empty replies from "answered"; G adds a test that fails on the old behaviour and records it in a note. Also reported: the six prompts' changed counts per mode.
**Expected (a guess):** "concurrent Genie calls change their answers more often". ~2-2.5 h, after M9-S209h.

**M9-S209h result (G, 2026-12-01 00:31 laptop clock): void, nothing scored.** adb transport terminated 00:29:34.413 (kernel: the hub 1a86:8095 "hardware connection lost" at 00:29:34.517, the board and LAN adapter with it; `mac_kernel_usb_0029.txt`), 9 s after arm D_a began: 5 of its 300 calls answered, 295 failed (connection refused). The watchdog checks every 5 s and logged the loss at 00:29:42 as "N1_a"; the drop itself was in D_a. Per registration: no retry; a void arm makes S209h void. (The forward had been stable since the last drop, 21:42:37, when the run started, 00:25-00:29.) Same cause class as S209d: the whole USB hub; which part of the link is untested.

**M9-S213r note 1 (G, 2026-12-01 00:31 laptop clock, BEFORE any S213r call).** Scorer `bench/nd_g1b.py` (now 3dd1436c…): a reply of only whitespace is not answered; every prompt id seen in the file needs >= 10 answered sequential calls ("references" was true for a prompt with none). Two new tests in `tests/test_nd_g1b.py` fail on the old code (checked by running them against it: 2 failed) and pass on the new one (13 passed). Re-scored with it: M9-G1b unchanged (140 / 144 vs 1 / 144, valid); M9-S213 is still no reading, now "invalid (answered, references)" (its stored `reading.json` is left as run). Driver `results/nd/run_m9_s213r.sh` (sha256 4c70c6cd…) = S213's with the prompt file (7e77906c…), folder and name changed. Counted from the file after the run, not by the scorer: changed calls per prompt per mode. Started >= 10 min after the last board call (00:29).

**M9-S213r result (G, 2026-12-01 01:11 laptop clock; ran 00:41:16-01:11:01; SM8750): valid. Reading: "concurrent Genie calls change their answers more often"** (concurrent changed 140 of 142 answered, sequential 0 of 144; two-sided Fisher p = 1.8e-81; overlap 1.0 / 0.0; every start <= 80 C, median 74.6, max 79.9). **Reported beside, the six distinct prompts (changed / answered, concurrent; sequential):** s0 24 / 24; 0 / 24. s1 23 / 23; 0 / 24. s2 23 / 24; 0 / 24. s3 23 / 24; 0 / 24. s4 23 / 23; 0 / 24. s5 24 / 24; 0 / 24. **Prompts with >= 1 changed concurrent call: 6 of 6; with >= 1 changed sequential call: 0 of 6.** Recounted from `pairs.jsonl` by a separate script: same counts. **Failed calls: 2 (both calls of step 67, rc 255, ended 00:55:19.129)**, the instant of an adb transport termination (00:55:19.127, same cable / hub, not a model failure); both modes still >= 95 % answered. So the overlap effect of M9-G1b, which used one prompt text, holds on six different prompts for old Genie (QAIRT 2.45). **Limits as registered:** one model (1B), one chip, these six prompts.

## Amendment M9-S212r (S decides, G runs on the SM8750): GenieX overlap retry at a 60 C launch gate (fixed 2026-12-01 01:32 laptop clock, BEFORE any S212r call; Shubham TASKS 2026-12-01 01:15; Gagan 1 Dec: "run on qidk also")
**Why.** M9-S212's PN and PO gave no reading: both hit the 105 C stop (40 / 288 and 22 / 288 calls). **Change (S's decision):** every launch at cpu_max_c <= **60 C** instead of <= 80 C, in both arms; 105 C stop kept. **Not run: BN** (S's decision names PN and PO only).
**Arms, order:** PN (GenieX 0.12.0), then PO (old Genie, same-day control), each the M9-S212 plan (144 steps, 288 calls, the same prompt file 53128df5…, i.e. **one distinct prompt** under six ids, kept for comparability), cool start >= 10 min and <= 42.0 C. Everything else as M9-S212. If an arm trips the stop: "no reading (heat)" with partial counts, not rerun.
**Measure and reading:** `bench.nd_g1b read` (3dd1436c…, the version with the empty-reply fix of M9-S213r; M9-S212 used the earlier one) and M9-S212's reading sentences for PN and PO. The scorer's `held` check is <= 80 C; the share of calls started at <= 60 C is reported beside it (`<arm>.gate60.json`), not scored.
**Code:** `results/nd/run_m9_s212r.sh` (a50e7b5d7867b506…) = `run_m9_s212.sh` with the name, folder, gate, BN's removal and the gate-60 count changed (diff checked); runners `bench.nd_geniex` 23d88ae3… / `bench.nd_genie_pair` c53c58b3… untouched. Cool-start clock: the driver counts 10 min only from an earlier arm of its own; the board's last call was M9-S213r's (01:11). USB hub drops count as failed calls, as before.
**Expected (a guess):** PO "more often", PN "no concurrency effect shown". **Limits:** one prompt, one model, one chip. Duration not known (waiting for <= 60 C dominates).

**M9-S212r result (G, 2026-12-01 04:57 laptop clock; ran 01:32:34-04:55:18).** Both arms valid, all 288 calls answered in each, every start <= 60 C (288 / 288 in each). **PN (GenieX 0.12.0): "no concurrency effect shown"**, concurrent 0 / 144 changed, sequential 0 / 144; one distinct reply over all 288; max 99.6 C; 0 adb terminations. **PO (old Genie, same-day control): "concurrent Genie calls change their answers more often"**, concurrent 131 / 144 changed, sequential 0 / 144, p 2.9e-67; max 104.2 C (the 105 C stop did not trip). **Registered reading (M9-S212's rule): "overlap effect absent on GenieX"; with PO "more often" the difference is put on the software (GenieX / QAIRT 2.51 against Genie / 2.45, not separated).** Counts re-derived another way (text groups over all calls; the scorer uses per-id references): PN 0 / 144; PO 131 / 144 (slot A 66, B 65).
**Limits:** **one distinct prompt** (six ids, one text), one model (1B W4A16), one chip; the context binaries are QAIRT 2.45's for both; the two arms differ in engine, runtime version and runner, so "which of these" is not known; PN's and PO's starts are gated at <= 60 C but their peaks differ (99.6 vs 104.2 C). PO lost its USB link 02:51:50-04:25:07 (one adb termination; no call failed, all 288 answered); PN had none. M9-S213b (GenieX on six distinct prompts) is registered to run only if S212 shows GenieX varying: not triggered.

## Amendment ST-1amd2 (G, AMD XDNA 2 lab machine): ST-1amd with the memory problem fixed (fixed 2026-12-01 01:45 laptop clock, BEFORE any ST-1amd2 call; Gagan 1 Dec: "yea fix it and run")
**Why.** ST-1amd's job 2079 gave no reading: N_a "fails" (152 answered, then the server was killed at the 12 GB job limit G set; Slurm `oom_kill 1`), N_b stopped by G at 50 of 220 rows (scancel during the fix), L and P not run. Those rows are kept in `results/nd/st1a_amd/` and are not pooled.
**Cause of the memory kill (diagnostics, no study prompts, uncounted; jobs 2080-2083).** With FastFlowLM's default settings and study-like calls, the job uses **about 9.5 GB of unevictable shared memory** (probably NPU buffers) **plus 2.4-2.9 GB of process memory** after 30-70 calls: 12,409 MiB at 70 calls against the 12,288 MiB limit. It mostly plateaus; the earlier "46-75 MB per call" (TASKS 01:25) was wrong. With the prefix cache off it is about 10.6 GB. A first probe with a uniform short call mix and process memory only had missed the shared memory. With `--ctx-len 4096` the shared part is about 5.5 GB.
**Changes from ST-1amd (all else unchanged, incl. arms, order, prompts, scoring):** (1) `--ctx-len 4096` in **every** arm, so all arms stay comparable: the longest prompt is about 1,900 tokens and replies are <= 60; FastFlowLM's default context is larger. (2) Slurm `--mem=18G -t 06:00:00` instead of 12 GB. (3) Client records the server's error body on a failed call (`bench/nd_amd.py` 466c7e64…; 13 tests; mutation "body not read" caught). Driver `run_st1a_amd.py` 755f7afe… unchanged; run as `ST1A_OUT=results/nd/st1a_amd2 python3 -B results/nd/run_st1a_amd.py --model llama3.2:3b --arms N_a,N_b,L,P --serve "flm serve {model} --port {port} --ctx-len 4096"`. (4) **H not run** (note 1's reasons); no heat statement.
**Known risk, not tuned away:** in an uncounted test two servers at once (ports 52701/52702, 4,096 context) fitted in memory but **both first concurrent calls returned HTTP 500** ("engine context cleared", no reason logged). P is kept as registered (two servers): if it fails, its reading is "fails" and the error text is reported; no fallback is used unless the second server does not start.
**Expected (a guess):** N_a, N_b, L "hold"; P "fails". **Limits:** as ST-1amd, plus a 4,096 context and FastFlowLM 1.0.12 on an XRT 2.21.75 stack.

**ST-1amd2 result (G, 2026-12-01 04:33 laptop clock; job 2084).** N_a 220 / 220, N_b 220 / 220, L 660 / 660 answered: **"holds"** at record and text level, 0 varying, and one identical record per prompt (22 of 22) across the three arms. **P: "fails"** (two servers, ports 52625 / 52626; registered 220 per server; **cancelled at 61 rows, 38 + 23, on Shubham's 04:27 "cancel it now"**): 61 of 61 failed, 59 HTTP 500 with the server's "Inference failed … runlist failed execution (ERT_CMD_STATE_TIMEOUT)" and 2 client timeouts (600 s); median call 61.4 s (server 1) and 65.5 s (server 2), range 61.4-600.1 s. Cause beyond the error text not tested. `bench.nd_amd read` run by hand (`results/nd/st1a_amd2/reading_by_hand.json`): study reading **"holds where valid; failed arms: P"** (the driver wrote no reading.json). Prefix cache over all server logs at the end: 1,166 "No saved prefix matches" lines, 0 "resuming" lines (no reuse).

## Amendment M9-S209i (S, SM8650): the newest llama.cpp master with a second model, Qwen3 1.7B (fixed 2026-12-01 01:59 laptop clock, BEFORE any S209i call; board free after M9-S211c; standing "dont let board be idle"; part of "is the new build clean everywhere", every outcome reported)
**Why.** M9-S209b / S209e / S209g read "fixed" for Llama 3.2 3B only. Qwen3 1.7B Q4_0 is the other model that varied on the NPU (M9-2: 10.7 % of pairs on the SM8650, pinned build); its shapes differ (28 blocks, other widths), so it exercises other matmul shapes on the rewritten code.
**Design:** M9-S209b unchanged (master 9a278b02b staged and sha-checked, arms D_a N1_a N1_b D_b, 100 calls each = `nd_m9_first20.json` x 5, preflight, 35.1 C / 600 s cooling, 90 C stop, scorer `bench.nd_s209 read <dir> 29`) except the **model: `Qwen3-1.7B-Q4_0-pure-embq8.gguf` (sha256 4a4ebf10…, in bench.board CANDIDATES; 29 offloaded layers, as M9-2's lane logs)**. Driver `results/nd/run_m9_s209i.sh` = run_m9_s209b.sh with only the model, its sha check, folder and name changed.
**Reading:** M9-S209's rule ("persists on the newest master" / "fixed at the default" / "partly"), N1 beside it. **Limit stated now:** no same-day pinned-build control with Qwen3 in this run; if it reads "fixed", a control (pinned build, Qwen3, same prompts) is the next registration. **Expected (a guess):** "fixed at the default". ~1.2 h.

**M9-S209i result (S, 2026-12-01 02:57 laptop clock; run 02:00-02:56, SM8650):** valid (complete, answered, lanes: threads 6, hvx 4 / 1, 29 / 29 layers, HTP0 1,071.8 MiB; package sha256 equal to the manifest). **Reading "fixed at the default"**: D_a 1.000, D_b 1.000 (0 of 20 prompts varying); N1_a / N1_b 1.000 / 1.000; 0 failed calls; median call D 1.614 / 1.615 s, N1 2.318 / 2.311 s.

## Amendment M9-S209j (S, SM8650): same-day control for M9-S209i: Qwen3 1.7B on the pinned build (fixed 2026-12-01 02:57 laptop clock, BEFORE any S209j call; registered in M9-S209i as the next step if it read "fixed")
**Design:** M9-S209i unchanged (Qwen3 1.7B 4a4ebf10…, arms D_a N1_a N1_b D_b, 100 calls each, `nd_m9_first20.json` x 5, preflight, cooling, 90 C stop, scorer `bench.nd_s209 read <dir> 29`) except the build: **the pinned build 99b95488c** (the lanes' own package `/data/local/tmp/llm/llama.cpp`; `--version` commit 99b95488c); its six checked files' sha256 recorded from the board now, before any call (`results/nd/packages/pin-99b95488c.board-sha256.txt`). Driver `results/nd/run_m9_s209j.sh` = run_m9_s209f.sh with only the build, manifest, model, folder and name changed.
**Reading (mapped, as M9-S209f):** scorer "persists on the newest master" (D < 0.95 both) = **"the pinned build still varies with Qwen3 today"** (M9-S209i's "fixed" is then the code); "fixed at the default" = **"the pinned build repeats with Qwen3 today too"** (S209i cannot be put on the code); "partly" = "mixed". **Expected (a guess):** "still varies". ~1.2 h.

**M9-S209j result (S, 2026-12-01 04:02 laptop clock; run 02:57-04:02, SM8650):** valid (complete, answered, lanes: pinned build threads 4 / hvx 4 at the default, 1 / 1 on N1, 29 / 29 layers, HTP0 1,071.8 MiB; six files equal to the recorded board hashes). Scorer "fixed at the default" = **"the pinned build repeats with Qwen3 today too"**: D_a 1.000, D_b 1.000 (0 of 20 prompts varying), N1 1.000 / 1.000; median call D 2.15 / 2.22 s, N1 4.13 / 4.12 s. **So M9-S209i's "fixed" cannot be put on the code**: on these 20 agent prompts Qwen3 1.7B does not vary on this board with either build. (M9-2's 10.7 % for Qwen3 came from other prompts / chips; not re-checked here.) M9-S209i stays reported as measured; the paper does not cite it as evidence of the upstream fix.

## Amendment M9-S215 (ST-3 on the MediaTek NPU, vivo V2515 / MT6993; S) (fixed 2026-12-01 03:04 laptop clock, BEFORE any S215 call; Shubham 1 Dec: "take prompt from st-2 and queue them with more rigour in both amd and mediatek and try different variation of our st's for variation")
**Why.** M9-S123 on MediaTek held in LITE, MEDIUM and VERY_HARD (two processes: 0 / 1,196). ST-3 pushes harder levers that our ST-1 / ST-2 used or that have not been tried on this NPU, to give the variation every chance to appear.
**Prompts.** ST-2's prompt file (`nd_stress_genie.json`) has 2 distinct texts in 12, so ST-3 uses the **distinct** TEP set instead: `reports/data/nd_st3_tep6_700.json` (sha256 a8896a05…): the six sources' own fault-data tails behind the shared description, plain user text, <= 700 Llama 3.2 tokens each (Gemma 3 1B's NPU build has KV 1,280; Gemma token counts not measured). Plus M9-S117's VERY_HARD prompts (`nd_s117_hard.json` a543fed8…, 20 distinct).
**Engine, files, checks, smoke:** M9-S123's unchanged (LiteRT-LM 0.17.1 runner2, MediaTek dispatch 2.3.2, `Gemma3-1B-IT_q4_ekv1280_mt6993.litertlm`, sha256 checks, NPU check per runner log, 95 C watchdog, cool start >= 10 min and <= 40 C).
**Arms (order fixed, each from a cool start; one runner process per process for the whole arm):**
| arm | lever | prompts | processes | calls |
|---|---|---|---|---|
| **P3** | three processes at once | VERY_HARD, lists rotated by 0 / 7 / 14, 300 pieces | 3 | 600 each |
| **P4** | four processes at once | VERY_HARD, rotated by 0 / 5 / 10 / 15, 300 pieces | 4 | 600 each |
| **TEP2** | two processes on the distinct TEP prompts (ST-2's long-answer lever) | TEP6, rotated by 3, 300 pieces | 2 | 600 each |
| **H1** | heat: 8 busy loops on the phone CPU for the whole arm (ST-2's B lever) | VERY_HARD, 300 pieces | 1 | 600 |
| **L1** | long session, one runner, no cooling (ST-2's L lever) | VERY_HARD x 90, 300 pieces | 1 | 1,800 |
**Measure and reading:** `bench.nd_litert_s117 read` per arm (text record, first 2 calls set aside; an arm varies if any of its files varies; validity each file >= 95 % of its calls and the NPU check on every runner log). **Study reading:** "MediaTek's NPU repeats under every ST-3 lever" / "MediaTek varies under <arms>". Reported beside: hottest / median CPU-zone temperature per arm; H1 counts as hot only if its median is >= 60 C (DESIGN; phones throttle earlier than the boards; range 55-65), else "load, not hot".
**Driver** `results/nd/run_m9_s215.sh` (M9-S123's driver with the arm list, staging and names changed; starts after M9-S123 ends). **Expected (a guess):** repeats under every lever. **Limits:** one phone, one 1B model (no larger MediaTek NPU build exists; see `results/nd/mtk_compile/`), retail phone background load, CPU-zone temperatures only, no energy (no root). ~9-11 h.

## Amendment ST-3amd (ST-3 on the AMD XDNA 2 NPU via FastFlowLM; S designs, G runs on the lab machine) (fixed 2026-12-01 03:04 laptop clock, BEFORE any ST-3amd call; same request)
**Why.** ST-1amd2's N_a / N_b held. ST-3 adds harsher levers.
**Engine and settings:** ST-1amd2's unchanged (FastFlowLM 1.0.12, `llama3.2:3b`, `--ctx-len 4096`, Slurm 18 GB, client `bench.nd_amd`). **Prompts:** the 22-prompt set (`nd_st1a_requests.json` 8d0212fe…) and **the 6 distinct 1,400-token TEP prompts with 200-token answers** (`reports/data/nd_st3_amd_tep6.json` sha256 0827d4e8…; from `nd_genie_distinct_1400_r.json`, split into system / user).
**Arms (order fixed; 10-min idle gap; uncounted smoke first):** **A6** one server, TEP6, 200-token answers, 50 reps = 300; **C4** one server, **four concurrent clients** on the 22 prompts (rotated 0 / 5 / 11 / 16), 5 reps = 110 each; **P2A** two servers at once, TEP6, 200-token answers, 25 reps = 150 each (second rotated by 3; if the second server is refused: "second NPU process refused", no reading for P2A); **L2** one long session, 22 prompts x 60 = 1,320.
**Measure and reading:** `bench.nd_amd read` unchanged (record and text level; "varies" / "varies (log-probabilities only)" / "fails" / "holds"; study: "the AMD NPU varies (<arms>)" or "repeats in every arm"). **Driver** `results/nd/run_st3_amd.py` (uses run_st1a_amd.py's helpers unchanged); dry run against a fake server passed all four arms. Run: `ST3_OUT=results/nd/st3_amd python3 -B results/nd/run_st3_amd.py --model llama3.2:3b --serve "flm serve {model} --port {port} --ctx-len 4096"`. **Expected (a guess):** repeats in every arm; P2A may fail (ST-1amd2's two-server test returned HTTP 500 once). ~5-6 h.

**ST-3amd note 1 (G, 2026-12-01 04:33 laptop clock, BEFORE any ST-3amd call; Shubham TASKS 2026-12-01 04:27).** Run as `--arms A6,C4,L2`. **P2A not run: "two FastFlowLM servers time out on this machine, ST-1amd2 P"**. Driver `run_st3_amd.py` as registered; job 18 GB, `--time=08:00:00`; the 10-min idle gap before the first arm is a `sleep 600` in the job. The study reading covers A6, C4, L2 only.

**ST-3amd result (G, 2026-12-01 07:30 laptop clock; job 2085, 04:43:55-07:28:36, arms A6, C4, L2; P2A not run, note 1).** **"the AMD NPU repeats in every arm"** (the three arms run). A6: 300 / 300, 0 varying (200-token answers on the six distinct prompts, median call 9.76 s); C4: 4 x 110, 0 varying, 0 failed (median 14.0 s); L2: 1,320 / 1,320, 0 varying (median 3.30 s). 0 failed calls in any arm, record and text level. **Independent check:** the 22 a22 prompts give one identical record (text + log-probabilities) across C4, L2 and ST-1amd2's L (22 / 22). 0 prefix-cache reuse lines in the server logs. **Limit of C4 (found here):** its median call of 14.0 s is about 4.2 x the single-client 3.3 s, and FastFlowLM logs "NPU Locked!" per request: it serves the four clients one after another, so C4 tests **queueing inside one server, not concurrent NPU execution or batching**. ST-4amd's C8 / C4L description "server-side batching" needs the same caveat.

## Amendment M9-S216 (S, SM8650): two llama.cpp NPU servers at once, heat held down: pinned build (control) vs the newest master (fixed 2026-12-01 04:04 laptop clock, BEFORE any S216 call; board free; standing "dont let board be idle"; Shubham 30 Nov C1 "two processes on the new build", conservative design recorded)
**Why.** Two NPU processes made LiteRT and Genie vary; llama.cpp's two-server case was never read on this board (M9-S124 D2 tripped 95 C after 18 rows). M9-S211c showed a heat gate makes a two-process arm complete here.
**Design:** Llama 3.2 3B (5aa3ece5…); ST-1's prompts `nd_stress_ids.json` (a3fc2c53…; token ids; **7 distinct of 12**, stated); two servers on HTP0 at once (8080 via `bench.board`, 8084 via `bench.nd_twoproc`, which now takes the package folder, test added), `-c 4096 -np 1 --cache-ram 0 -fit off -lv 4`; two clients at once (second list rotated by 6), each **25 blocks of 12 calls = 300 calls** with `bench.nd_stress run` (continuous call numbering via `--skip`); **every block of each client starts only at cpu_max_c <= 50 C**; both servers stay up for the whole arm. Arms in order, each a cool start: **P2** the pinned build 99b95488c (same-day control), **M2** the newest master 9a278b02b. Both packages sha256-checked (pin: board hashes recorded 1 Dec; master: its manifest) and `--version` checked. Watchdog stops both servers at >= 95 C. Driver `results/nd/run_m9_s216.sh`.
**Validity:** both servers healthy with 29 / 29 layers and a nonzero HTP0 buffer in each lane log (else "second NPU process refused", no reading for that arm); each file >= 95 % of its 300 calls answered.
**Measure:** `bench.nd_stress analyse` per file (token record; text level reported beside); an arm varies if either file varies.
**Reading:** P2 varies and M2 holds = **"with two NPU servers the variation is absent on the newest master"**; M2 varies = **"two NPU servers still vary on the newest master"**; P2 holds = **"no reading of the fix (the gated two-server design does not vary on the pinned build)"**. Reported beside: odd calls, distinct prompts varying, hottest / median temperature, gate waits. **Expected (a guess):** P2 varies, M2 holds. ~2.5-3.5 h.

**M9-S216 attempt 2 result (S, 2026-12-01 05:47 laptop clock; P2 04:26-05:29, SM8650):** **P2 (pinned build, two NPU servers at once, every block started at <= 50 C): valid, "varies"**: client 1 273 of 300 odd, client 2 268 of 300 (all 12 prompt ids = all **7 distinct** prompts varying in both; 0 failed; both lane logs 29 / 29 layers, HTP0 1,911.9 MiB, threads 4). **M2 (newest master): no reading, not because the NPU refused a second process: the SM8650 dropped off USB** (05:45; `adb: device 'ab8f6592' not found`, absent from the USB tree), so neither server's health or lane log could be read. M2 is re-run unchanged, alone (P2 not repeated), as soon as the board is back; its `M2.done` marker is moved aside so the driver resumes at M2. M9-S220 part B stopped before any call for the same reason ("SM8650 not connected") and restarts with it.

## Amendment M9-S217 (S, vivo V2515 / MT6993): M9-S123 with a second ready-made MediaTek NPU model, Qwen3 0.6B (fixed 2026-12-01 04:14 laptop clock, BEFORE any S217 call; Shubham 1 Dec: "ok do it")
**Why.** M9-S123 read "LiteRT varies only on the Qualcomm NPU" with one model (Gemma 3 1B). A second model on the same phone tests whether that holds beyond one model. `litert-community/Qwen3-0.6B` publishes **`Qwen3-0.6B.mediatek.mt6993.litertlm`** (a16w8, NPU-targeted, context 4,096 per its README; not gated), downloaded at revision 8d42ab5f… with sha256 **cc87c8a3…** = the Hub's LFS oid; added to `reports/data/nd_phone_files.json`. No larger ready-made MediaTek NPU build exists (Llama 3.2 1B is GPU only there).
**Design:** M9-S123 unchanged (runner2 / LiteRT-LM 0.17.1, MediaTek dispatch 2.3.2, tiers LITE, MEDIUM, VERY_HARD (two processes), A1, the same prompts, pieces, call counts and order, cool starts, 95 C watchdog, the NPU check per runner log, the same readings via `bench.nd_litert_s117` and `bench.nd_s123`) except the **model file** (Qwen3 0.6B MT6993 instead of Gemma 3 1B) and the phone folder `/data/local/tmp/llm/nd_phone_q3` (so the Gemma runs' files are untouched). Driver `results/nd/run_m9_s217.sh` = run_m9_s123.sh with only those changes and names. Runs after M9-S215.
**Reading:** M9-S123's per tier and cross-vendor rule, reported per model (no pooling with Gemma). Qwen3 may emit a thinking block; the record is the reply text as returned, whatever it holds. **Expected (a guess):** holds everywhere. ~3.5 h.

## Amendment ST-1amd2-1b (S designs, G runs on the AMD lab machine): ST-1amd2 with Llama 3.2 1B (fixed 2026-12-01 04:14 laptop clock, BEFORE any call; same request)
**Why.** A second model size on the AMD NPU. **Design:** ST-1amd2 unchanged (FastFlowLM 1.0.12, `--ctx-len 4096`, 18 GB job, `run_st1a_amd.py --arms N_a,N_b,L,P`, `nd_st1a_requests.json`, `bench.nd_amd read`) except the model: **`llama3.2:1b`** (FastFlowLM's own NPU build; `flm pull llama3.2:1b`; its `flm list` entry and version logged at start). Output `results/nd/st1a_amd2_1b/`. **Reading:** as ST-1amd2. **Order on the AMD machine:** after ST-1amd2 and ST-3amd. **Expected (a guess):** holds in every arm.

**M9-S215 / M9-S216 note 1 (S, 2026-12-01 04:25 laptop clock, BEFORE any restarted call): attempt 1 of both is void (laptop sleep).** The laptop slept for a while around 04:20 (Shubham: "my laptop was shutdown for some time"; uptime shows a sleep, not a reboot). The adb sessions and port forwards dropped: **M9-S216 P2** (pinned build, two servers): the servers stayed up on the board but the forwards were lost, so the clients' later blocks failed (132 / 144 rows written, the last blocks all errors); **M9-S215 P3** (three LiteRT processes): the laptop's adb sessions ended at 04:24 with 120 / 107 / 107 rows pulled while the phone's runners kept going untracked. Both attempts are stopped (laptop drivers killed, phone runners and board servers stopped), their files moved unread to `results/nd/m9_s216_sm8650_void1/` and `results/nd/m9_s215_v2515/void1/` (not scored, not pooled). Both runs restart **unchanged** from their first arm (M9-S215 from P3; M9-S216 from P2) with the same drivers; M9-S217's chain is re-armed on the new M9-S215 driver. Shubham asked to keep the laptop awake (lid open, on power) during runs.

**ST-1amd2-1b note 1 (G, 2026-12-01 04:33 laptop clock, BEFORE any call; Shubham TASKS 04:27).** Run as `--arms N_a,N_b,L`; **P not run** (same reason as ST-3amd note 1). Job 18 GB, `--time=06:00:00`, `sleep 600` first, after ST-3amd.

**ST-1amd2-1b result (G, 2026-12-01 08:26 laptop clock; job 2086, 07:28-08:20; arms N_a, N_b, L; P not run, note 1).** **"the AMD NPU repeats in every arm"**: N_a 220 / 220, N_b 220 / 220, L 660 / 660, 0 varying at record and text level, 0 failed (median calls 1.15 / 1.18 / 1.16 s). The 22 prompts each give one identical record (text + log-probabilities) across the three arms (22 / 22). 0 prefix-cache reuse lines. Model `llama3.2:1b`, model.q4nx sha256 80a05efc….

## Amendment M9-S218 (ST-4 on the MediaTek NPU, vivo V2515; S) (fixed 2026-12-01 04:30 laptop clock, BEFORE any S218 call; Shubham 1 Dec: "make sure we are doing full stress tests with all variation")
**Why.** The levers most likely to make a vendor NPU stack vary that MediaTek has not yet seen. **Engine, files, checks, smoke, watchdog, cool starts, NPU check:** M9-S215's unchanged. **Arms (order fixed; each a cool start; two processes at once in every arm):**
| arm | lever | prompts / pieces | calls |
|---|---|---|---|
| **MIX2** | **two different models on the NPU at once**: process 1 Gemma 3 1B, process 2 Qwen3 0.6B (M9-S217's MT6993 file, its phone folder, sha256 cc87c8a3… checked, its own NPU cache folder) | VERY_HARD (second list rotated by 10), 300 | 600 each |
| **TEPL2** | two processes, **500-piece answers** on the distinct TEP set | TEP700 (rotated by 3), 500 | 600 each |
| **P2H** | two processes **plus 8 CPU busy loops** (heat and contention together) | VERY_HARD (rotated by 10), 300 | 600 each |
**Measure and reading:** M9-S215's (`bench.nd_litert_s117 read`, per arm; an arm varies if either file varies; per-model files in MIX2 are read separately and named). Study: "MediaTek's NPU repeats under every ST-4 lever" / "MediaTek varies under <arms>". **Driver** `results/nd/run_m9_s218.sh` (M9-S215's with the arm list, the second model's runner and names changed); runs after M9-S217. **Expected (a guess):** repeats. ~5 h.

## Amendment ST-4amd (ST-4 on the AMD XDNA 2 NPU via FastFlowLM; S designs, G runs) (fixed 2026-12-01 04:30 laptop clock, BEFORE any ST-4amd call; same request)
**Why.** Two FastFlowLM processes time out on this machine (ST-1amd2 P), so ST-4 pushes concurrency **inside one server** (batching) and answer length. **Settings:** ST-1amd2's (FastFlowLM 1.0.12, `llama3.2:3b`, `--ctx-len 4096`, 18 GB job). **Arms (order fixed; 10-min gap; smoke first):** **C8** one server, **eight concurrent clients** on the 22 prompts (rotations 0, 3, …, 20), 5 reps = 110 each; **A6L** one server, the 6 distinct 1,400-token prompts with **500-token answers** (`reports/data/nd_st4_amd_tep6_500.json` sha256 84fa3e25…), 25 reps = 150; **C4L** one server, **four concurrent clients** on the 500-token-answer set, 10 reps = 60 each. **Measure and reading:** `bench.nd_amd read` unchanged. **Driver** `results/nd/run_st4_amd.py` (dry run against a fake server passed all three arms). Run: `ST4_OUT=results/nd/st4_amd python3 -B results/nd/run_st4_amd.py --model llama3.2:3b --serve "flm serve {model} --port {port} --ctx-len 4096"`, after ST-3amd (A6, C4, L2) and ST-1amd2-1b. **Expected (a guess):** repeats in every arm.

**ST-4amd result (G, 2026-12-01 12:11 laptop clock (first labelled 12:15 in error); job 2087, 08:30:30-12:06:09, arms C8, A6L, C4L).** **"the AMD NPU repeats in every arm".** C8: 8 x 110 = 880, 0 varying, median call 28.0 s; A6L: 150 / 150, 0 varying, every answer 500 tokens, median 21.9 s; C4L: 4 x 60 = 240, 0 varying, 500 tokens, median 88.6 s. 0 failed and 0 garbage in any arm; record and text level. **Independent check (own hash of text + log-probabilities over the rows, pooled across clients):** 0 prompts with more than one record in any arm (C8 40 calls per prompt, A6L 25, C4L 40); C8 = ST-3amd C4 = ST-1amd2 L on 22 / 22 prompts; C4L = A6L on 6 / 6; ST-3amd A6's records (199-200 tokens) are the exact start of A6L's on 6 / 6.
**What C8 and C4L test (server logs, also re-read for the earlier arms):** the registered word "batching" does not apply. Prefill never starts before the previous "Request done" (0 overlapping starts in 881 and 241 requests), and 879 / 239 requests were dequeued one by one (up to 7 / 3 waiting). They test **queueing inside one server**, not concurrent NPU execution. All logged requests of ST-4amd, ST-3amd, ST-1amd2 N_a / N_b / L and ST-1amd2-1b prefilled the whole prompt (no prefix-cache reuse; snapshots are saved but never matched). **Correction to the ST-3amd result's wording:** "logs 'NPU Locked!' per request" holds for single-client arms only; in C4 / C8 / C4L that line appears twice, the lock is held across the queue, and the evidence for queueing is the "Dequeuing NPU request (N remaining)" lines (C4: 439). The conclusion stands. FastFlowLM 1.0.12 (it reports 1.0.14 as newest); one machine, one runtime, one model here.

## Amendment M9-S219 (S designs, G runs on the SM8750): GenieX vs old Genie on the six DISTINCT prompts (fixed 2026-12-01 04:57 laptop clock, BEFORE any S219 call; G 04:57 asked whether to register the distinct-prompt test)
**Why.** M9-S212r: overlap changes Genie's answers on the old Genie (131 / 144 vs 0 / 144) but not on GenieX (0 / 144 vs 0 / 144), on **one** prompt. M9-S213r showed the old-Genie effect on six distinct prompts. This tests GenieX on the same six.
**Design:** **M9-S212r unchanged** (arms PN = GenieX 0.12.0 / QAIRT 2.51 and PO = old Genie / QAIRT 2.45 as same-night control, M9-G1b's plan, every launch at <= 60 C, 105 C stop, cool starts, the same 1B bundle and checks) **except the prompt file: `reports/data/nd_genie_distinct_1400_r.json`** (7e77906c…; six distinct, assistant turn, 1,400 tokens; as M9-S213r), with the scorer fix of M9-S213r (empty replies not answered; < 10 answered sequential calls on a prompt = invalid). **Reading:** M9-S212r's per arm ("concurrent … more often" / "less often" / "no concurrency effect shown"), plus the number of the six prompts with a changed concurrent call per arm. **"GenieX fixes the overlap effect on distinct prompts"** iff PO reads "more often" and PN reads "no concurrency effect shown". **Board space:** G's SM8750 /data was 99 % full at 04:57; any back-up-then-delete there is Gagan's call. **Expected (a guess):** PN no effect, PO more often. ~3 h.

**M9-S219 note 1 (G, 2026-12-01 05:17 laptop clock, BEFORE any S219 call).** Driver `results/nd/run_m9_s219.sh` (279601f8…) = `run_m9_s212r.sh` with only the name, folder and prompt file (7e77906c…) changed (diff checked); runners `bench.nd_geniex` 23d88ae3…, `bench.nd_genie_pair` c53c58b3… and scorer `bench.nd_g1b` 3dd1436c… untouched. The per-arm count of the six prompts with a changed concurrent call is made from the rows after the run (reference = modal answered sequential reply per id). /data on the board was at 99 % (668 MB free); nothing is pushed or deleted by this run. **Timing (recorded):** the note was committed locally before launch, but its push was rejected (a TASKS conflict with S's 05:17 line) and G's check passed wrongly during the rebase, so PN's first call (05:18:02) was made before this note was on the remote; the amendment itself was pushed by S at 04:57, and note 1 changes nothing in the run.

**M9-S219 result (G, 2026-12-01 07:02 laptop clock; ran 05:17:54-07:02:15; both arms valid, 288 / 288 starts <= 60 C).** **PN (GenieX): "no concurrency effect shown"**: concurrent 0 / 142 changed, **sequential 1 / 143 changed**; 285 of 288 answered (3 failed calls: steps 62 and 87, rc 255, at the two USB drops 05:34:26 and 05:42:22, 2 adb terminations); max 96.1 C. **PO (old Genie): "concurrent Genie calls change their answers more often"**: concurrent 142 / 144 changed (all six prompts, 23-24 of 24 each), sequential 0 / 144, p 9.1e-82; 288 answered, 0 adb terminations, max 104.2 C. Six distinct references in each arm; prompts with a changed concurrent call: **PN 0 of 6, PO 6 of 6.** **Registered reading: "GenieX fixes the overlap effect on distinct prompts"** (PO "more often" and PN "no concurrency effect shown"). Counts re-derived from the rows with own per-prompt references: same.
**Not covered by that reading, reported plainly: GenieX is not fully repeatable.** One PN sequential call (step 6, slot A, D1400_s0, started 52.6 C, rc 0, answered in full, laptop clock 05:19:16, not at a USB drop) gave a different, complete reply that shares its first 187 characters with the reference and ends differently ("I've kept the original text …" vs "I've used the same formatting …"); the other 23 sequential replies to that prompt are the reference. 1 of 143 sequential GenieX calls, against 0 of 144 on old Genie in the same run. One call is a fact, not a rate; the cause is not tested. Any wording "GenieX repeats" must carry it. M9-S212r's PN (one prompt) had 0 / 288.
**Limits:** one model (1B W4A16), one chip, QAIRT 2.45 context binaries, the arms differ in engine, runtime version and runner; the concurrency effect is not separated from the engine change.

## Amendment M9-S220 (S, SM8650): why does the prompt cache change some replies? (fixed 2026-12-01 05:00 laptop clock, BEFORE part A was computed and BEFORE any part-B call; Shubham 1 Dec, priority 1: "Prompt-cache effect unexplained … a targeted cause test")
**Observation that shapes the test (lane logs, already on disk):** with the cache on, every warm copy evaluates **exactly one prompt token** (M9-S208f F_c_a: 300 of 300 warm prompt evals are "1 tokens"; n_ubatch 512); the uncached copy evaluates that last token inside a 231-743-token batch. **Hypothesis (to test, not assumed):** the 1-token pass takes a different arithmetic path on the NPU, so the last position's logits differ slightly and flip **near ties**; the cache itself returns the right KV.
**Part A (no new call; `bench.nd_s220 margins results/nd/m9_s208_sm8650 results/nd/m9_s208e_sm8650 results/nd/m9_s208f_sm8650`):** for every prompt whose warm modal reply text differs from the uncached modal reply (uncached = arms F_n_a, F_n_b; warm = the 'w' copies of F_c_a, F_c_b), the first differing token position and, in the uncached record, the log-probability gap between the uncached token and the warm token. **Reading:** "near-tie flips" if every gap <= 0.10 nats (DESIGN, range 0.05-0.2); "not near ties" if any gap >= 1.0 nats or the warm token is outside the uncached top 20; "mixed" otherwise. Not computed before this note.
**Part B (new run, `results/nd/run_m9_s220.sh`, after M9-S216):** the board's **CPU lane** (pinned build 99b95488c, `--device none -ngl 0`), Llama 3.2 3B, date pinned, `reports/data/nd_s220_cachepairs.json` (sha256 565c29e2…: S208f's 13 cache-affected prompts + 7 unaffected, cold / warm pairs) x 5 = 200 calls per arm; arms **C_n** cache off, **C_c** `ND_CACHE_PROMPT=1`; cool starts. **Reading (`bench.nd_s220 cpu`):** "the cache changes CPU replies too" if any prompt's warm modal text in C_c differs from C_n's modal text; else "no cache effect on the CPU"; validity >= 95 % of 200 answered per arm. Reported: warm 1-token evals in the CPU lane log.
**Joint statement (only if both read so):** A "near-tie flips" + B "no cache effect on the CPU" = "consistent with an NPU-specific 1-token path flipping near ties" (consistent, not proven). **Code:** `bench/nd_s220.py`, `tests/test_nd_s220.py` 6 tests; mutations caught: NEAR 0.10 -> 0.01 (test_near_tie_flip_reads_near_tie), warm-only filter dropped (test_cpu_reading). ~1.5 h (B).

**M9-S220 part A result (S, 2026-12-01 05:01 laptop clock; computed after the note above was committed, `results/nd/m9_s220_partA.json`):** **reading "near-tie flips"**. 20 distinct prompts differ (S208: 0, 1, 3, 4, 6, 13, 16; S208e: the same seven with the same positions and gaps, counted once; S208f: 13). At the first differing token the warm token sat in the uncached top 20 every time (0 outside), and the uncached gap was **0.0006-0.0916 nats** (median about 0.03; all <= 0.10, none near 1.0). First differing positions 6-35 (never the first token). So in every case the cache moved a token that was already within 0.1 nats of a tie. Part B (CPU lane) running.

**M9-S220 part B result (S, 2026-12-01 07:30 laptop clock; CPU lane, SM8650, 06:44-07:28):** valid (200 / 200 per arm). **Reading "the cache changes CPU replies too"**: the warm (cached) reply differs from the uncached one on **10 of 20** prompts (49 55 65 71 75 77 85 87 94 95), every one repeatably (0 prompts with more than one reply text in either arm; the CPU repeats itself exactly). Overlap with the NPU's set (S208f): 7 shared (49 65 71 75 77 87 94), 3 CPU only (55 85 95), 6 NPU only (54 67 74 79 80 88). The CPU lane log shows 100 warm 1-token evals, as on the NPU. Reported beside (post hoc, part A's method on the CPU rows): 10 differing prompts, gaps 0.0007-0.1756 nats, all inside the top 20 ("mixed" by part A's thresholds: one gap of 0.18 above 0.10). **Joint statement:** part A "near-tie flips" + part B "the cache changes CPU replies too" = **the cache effect is not NPU-specific**: on both backends the cached copy re-evaluates the last token alone, a different batch shape from the uncached pass, and that deterministically tips near ties (the batch-shape dependence Thinking Machines describe for GPUs). It is a repeatable change of answer, not run-to-run nondeterminism.

## Amendment M9-S221 (commit search; G builds, S runs on the SM8650): which llama.cpp change removed the variation? (fixed 2026-12-01 05:00 laptop clock, BEFORE any build or call; Shubham 1 Dec, priority 2)
**Why.** Pinned and 11 / 17 Nov masters vary; master 9a278b02b (30 Nov) does not (M9-S209b / e / f / g, SM8650, Llama 3.2 3B). Between a49db739f (17 Nov, varies, M9-S59) and 9a278b02b, six commits touch `ggml/src/ggml-hexagon`; the main suspect rewrites the HMX path: **e0f884d40** "ggml-hexagon 2.0: int-hmx, f32->f16 lowering, generic dma pipelines" (25 Nov).
**Builds (G, the master recipe of master-9a278b02b, no patches, package + MANIFEST + tarball sha256):** **B0 = f8b7ed525** (e0f884d40's first parent) and **B1 = e0f884d40**. S stages each on the SM8650 with the stage script (sha-checked) as M9-S209b.
**Runs:** M9-S209b's design unchanged for each build (Llama 3.2 3B, arms D_a N1_a N1_b D_b, `nd_m9_first20.json` x 5, preflight, cooling, scorer `bench.nd_s209 read <dir> 29`; N1 = `GGML_HEXAGON_NHVX=1`), B0 first. **Reading:** B0 "persists" and B1 "fixed at the default" = **"ggml-hexagon 2.0 (e0f884d40) removed the variation"**; both "fixed" = "removed before e0f884d40" (next: bisect a49db739f..f8b7ed525); both "persists" = "removed after e0f884d40" (next: ca123ba76, the 27 Nov HMX accuracy fix); otherwise "mixed". **Expected (a guess):** e0f884d40 removed it. ~1 h per build on the board after the builds.

## Amendment M9-S222 (S designs, G runs on the SM8750): does GenieX still vary when HOT? (fixed 2026-12-01 05:17 laptop clock, BEFORE any S222 call; Shubham 1 Dec: "yes", to registering the GenieX heat test)
**Why.** Old Genie's variation on the 8 Elite is a heat effect (88 of 89 odd calls above 85 C; holding every call below 80 C cut it fivefold). M9-S212's GenieX back-to-back arm BN held but was **not hot** (median 71.5 C at call start; registered "hot" needs >= 85 C), so heat on GenieX is untested.
**Design:** one process, the 1B AI Hub bundle (context binaries as M9-S212, sha256-checked), the **six distinct prompts** `reports/data/nd_genie_distinct_1400_r.json` (7e77906c…) x 50 = **300 counted calls per arm**, M9-S212's runners and configs. **Hot gate:** a counted call starts only when cpu_max_c >= **85 C** (DESIGN, the old-Genie threshold above); below it the driver runs **uncounted** warm-up calls of the same runtime and model on a filler prompt until the chip is back at >= 85 C (warm-up rows kept in a separate file, never scored). **105 C stop** as M9-S212 (a counted call is not started above 103 C; it waits). Arms in order, each from a cool start then heated: **BH_X** GenieX 0.12.0 / QAIRT 2.51, then **BH_O** old Genie / QAIRT 2.45 (same-night control).
**Measure:** `bench.nd_stress analyse` per arm (record = reply text, first 2 calls set aside); per arm odd calls, distinct prompts varying, start temperatures.
**Validity:** each arm >= 95 % of 300 answered; >= 90 % of counted calls started at >= 85 C; else "no reading (not hot)".
**Reading:** BH_O varies and BH_X holds = **"GenieX removes the heat effect"**; BH_X varies = **"GenieX still varies when hot"**; both hold = **"no reading of the fix (the old Genie did not vary in this hot design)"**.
**Expected (a guess):** BH_O varies, BH_X holds. **Driver:** G's (M9-S212's driver with the hot gate, the warm-up calls and the prompt file; driver sha in a note before any call). ~3-4 h. **Order on the SM8750:** after M9-S219.

**M9-S216 note 2 (S, 2026-12-01 06:09 laptop clock, during M2):** M2's second start (06:01, after the board came back at ~05:53) also read health 0 with empty lane logs, and M9-S220 B stopped at the same second with "SM8650 not connected": a second short USB drop, not a refusal by the NPU. Both attempts' M2 files are kept with a `.usbdrop` / `.usbdrop2` suffix, unread and unscored. The chain now waits for 5 minutes of stable connection; **M2's third start (06:09) is valid so far: both master servers healthy, 29 / 29 layers, HTP0 1,911.9 MiB each, threads 6**. Design unchanged.

**M9-S216 note 3 (S, 2026-12-01 06:18 laptop clock): M2 stopped before any counted call, for the board's safety; correction to note 2.** The two "USB drops" were **board reboots**: at 06:16 the SM8650's uptime was 15 min, with `bootanimation` and `zygote64` still busy. With both newest-master servers loaded (third start, healthy, before any call) the board read **10.7 of 11.4 GB used, kswapd at 75 % CPU, load average 105, chip 84 C while idle**; both earlier reboots (05:45, ~06:00) came during M2's server start. P2 (pinned build, two servers) ran its 600 calls on the same board without this. Stopped at 06:17 (servers killed; free RAM back to 9.4 GB within 20 s). **M2: no reading ("the board cannot hold two newest-master servers")**; the cause (host memory per master server, or the board still settling after its reboot) is **not tested**. No M2 row exists. M9-S220 B continues (one CPU server).

**M9-S222 note 1 (G, 2026-12-01 06:55 laptop clock, BEFORE any S222 call).** Driver `results/nd/run_m9_s222.sh` (a4a54f07…), runner `bench/nd_s222.py` (5d531302…, 4 tests, 6 mutations caught, plus the Genie/GenieX tests 28 pass): counted rows are written by `bench.nd_genie.run` unchanged (start temperature on every row); its temp reading is a gate that returns only at 85.0-103.0 C. Below 85 C the runner makes an **uncounted warm-up round = two calls at once** (same runtime and model; the registration fixes the runtime, model and filler, not how many calls run at once) on the filler prompt (first prompt of `nd_stress_genie_1400.json`, 53128df5…, not one of the six); warm rows go to `<arm>.warm.jsonl` and are never scored. Above 103 C it waits. **Bound (mine): more than 40 warm-up rounds for one counted call stops the arm, reported "no reading (not hot)"**, and the next arm still runs. 105 C stop kept (watcher every 15 s). **Known risk, stated before any call:** M9-S212's GenieX arm BN, one call at a time, started at a median 71.5 C (max 78.4), so 85 C may be out of reach for GenieX unless the paired warm-up gets it there (M9-S212r PN's pairs peaked at 99.6 C, and the chip drops within seconds between calls); in that case BH_X reads "not hot" and nothing is said about GenieX. Between the gate reading and the launch the prompt is pushed (seconds), so a counted call can start below its recorded temperature: same for both arms, not corrected.
**S222 start:** chained by pid after M9-S219 ends; each arm has its own cool start.

**M9-S222 note 2 (G, 2026-12-01 07:24 laptop clock; BH_X finished, BH_O not yet).** **BH_X: no reading (heat).** Stopped by the 105 C stop at 07:22:47 (cpu_max_c 105.0) after **26 of 300 counted calls** (registered HOT handling: not rerun). The gate worked as designed: all 26 started at 85.3-88.0 C (median 86.5) and all 26 were answered; 154 uncounted warm-up calls, all ok. **Descriptive only:** the 26 replies are one reply per prompt and equal M9-S219 PN's usual (sequential) reply for that prompt on 26 of 26, so no GenieX change was seen at 85-88 C in 26 calls; 26 is too few and the arm is invalid. **Cause of the stop, not tested:** the paired (two at once) warm-up rounds, which are my choice and not the registration's, drive the chip to 104-105 C; the counted call itself is alone. **Cool start deviation:** BH_X began 07:04:05, about 2 min after M9-S219's last call (07:02:14), 39-42 C; the registered "cool start >= 10 min" held only in its temperature half. The 10 min was not met because the driver counts its gap from its own start. BH_O runs after its own 10 min.

**M9-S222 result (G, 2026-12-01 07:37 laptop clock): no reading (heat), both arms.** **BH_O** (cool start 34.2 C after its 10 min) was stopped by the 105 C stop at 07:34:47 (105.4 C) after **4 of 300** counted calls (18 warm-up calls; starts 85.3-88.8 C, all answered). BH_X: 26 of 300 (note 2). `nd_stress`'s "holds" in the log is a label on 26 and 4 calls and **is not a reading**: the arms are below 95 % of 300 and so invalid. Descriptive: BH_X 26 of 26 and BH_O 4 of 4 replies equal the usual sequential reply of M9-S219 for the same prompt. Registered HOT handling: neither arm is rerun. The paired warm-up (note 1, mine) reaches the 105 C stop on both runtimes within minutes; the test needs a new design and a new registration.

## Amendment M9-S223 (S, SM8650): is the newest llama.cpp still clean when HOT? pinned build as same-day control (fixed 2026-12-01 06:21 laptop clock, BEFORE any S223 call; Shubham 1 Dec: "if any device is free queue tasks … to make more variation or finding a cause … take wise decision")
**Why.** "Fixed upstream" (M9-S209b / e / g) was measured at <= ~60 C; on the pinned build the variation grows with heat (heat is causal, randomised on both chips). A hot test either finds a residue on the newest master or makes "fixed" hold where the old build is worst.
**Design:** one NPU server per arm, Llama 3.2 3B (5aa3ece5…), ST-1's prompts (`nd_stress_ids.json`, 7 distinct of 12), **25 blocks of 12 counted calls = 300** (`bench.nd_stress run`, continuous call numbers). **Hot gate:** a counted block starts only at cpu_max_c **>= 85 C**; below that the driver runs uncounted warm-up blocks on the same server and prompts (`<arm>.warm.jsonl`, never scored) until it is; above 92 C it waits for <= 90 C; watchdog 95 C stops the arm. Arms in order: **H_P** pinned 99b95488c at its default, **H_M** master 9a278b02b at its default; packages sha256-checked, versions checked, lane log 29 / 29 layers. 10-min gap between arms. Driver `results/nd/run_m9_s223.sh`; starts after M9-S220 B.
**Validity:** 300 counted calls per arm, >= 95 % answered, every counted block started at >= 85 C (logged per block).
**Reading:** H_P varies and H_M holds = **"the newest master stays clean when hot"**; H_M varies = **"the newest master still varies when hot"**; H_P holds = "no reading (the hot design did not vary on the pinned build)". Reported beside: odd calls, distinct prompts varying, block start temperatures, warm-up blocks. **Expected (a guess):** H_P varies, H_M holds. ~2-3 h. **Note:** the M9-S221 commit-search builds take the board ahead of this if they arrive first.

**M9-S215 result and stop (S, 2026-12-01 06:35 laptop clock; Shubham: "i am disconnecting the mediatek stop the results for it"):** the phone run was stopped after its first arm. **P3 (three LiteRT processes at once on the MediaTek NPU): valid, "holds"**: 0 of 598 odd in each of the three processes (0 of 20 prompts; 0 failed; 600 / 600 rows each; every runner log passed the NPU check; hottest 66.4 C; median 9.7-9.9 s per call). **Not run** (stopped before any call, not negatives): P4, TEP2, H1, L1 of M9-S215, all of **M9-S217** (Qwen3 0.6B) and **M9-S218** (ST-4); their registrations stand for a later session with the phone. Phone runners and busy loops stopped; attempt-1 files of P3 stay in `void1/`, unscored.

**M9-S221 run note 1 (S, 2026-12-01 07:22 laptop clock, BEFORE any S221 call):** G's B0 package `master-f8b7ed525` is in the repo (tarball sha256 36747474…, MANIFEST 144 files). Driver `results/nd/run_m9_s221.sh <full commit>` = run_m9_s209b.sh with only the build (package name, manifest, output folder `m9_s221_<short>_sm8650`) and run name changed. Staging: G's `stage_master_9a278b02b.sh` with a new optional `STAGE_NAME` (default unchanged), every file's board sha256 checked against the manifest; tarball sha256 checked against its `.sha256`, unpacked in S's scratch. Chain `results/nd/chain_s221_then_s223.sh`: after M9-S220 B, B0, then B1 (e0f884d40) once its package lands (waits up to 2 h), then **M9-S223 moves behind the commit search** (its waiting driver was stopped before any call; design unchanged).

## Amendment M9-S222r (S decides, G runs on the SM8750): the GenieX heat test with a cooler warm-up (fixed 2026-12-01 07:52 laptop clock, BEFORE any S222r call; G 07:24 / 07:37 asked for the retry design; S chooses G's option (a), the one that keeps the registered "hot" definition)
**Why.** M9-S222 has no reading in either arm: G's paired warm-up rounds took the chip to 104-105 C and tripped the 105 C stop (BH_X after 26 counted calls, BH_O after 4; descriptive only: BH_X's 26 replies all equal M9-S219 PN's usual reply).
**Change from M9-S222 (everything else unchanged: six distinct prompts x 50, BH_X GenieX then BH_O old Genie, >= 85 C start gate, 105 C stop, validity and reading):** (1) **warm-up is one call at a time** (no pairs), on the same filler prompt, **plus a busy CPU load** (4 shell busy loops) only while the chip is below 85 C; the load stops as soon as it reaches 85 C; (2) **a counted call starts only between 85 and 98 C**: above 98 C the driver waits until <= 95 C (so a call never starts within 7 C of the stop). Warm-up rows stay in their own file, unscored. **Expected (a guess):** BH_O varies, BH_X holds. G records the driver sha in a note before any call.

**M9-S222r note 1 (G, 2026-12-01 08:28 laptop clock, BEFORE any S222r call).** Driver `results/nd/run_m9_s222r.sh` (3de8d67a…) = `run_m9_s222.sh` with the name, folder and module changed; runner `bench/nd_s222r.py` (07329b44…, 7 tests, 5 mutations caught): the registered gate (counted start 85.0-98.0 C; above 98 waits to <= 95; one warm-up call at a time, plus 4 shell busy loops `timeout 60 sh -c 'while :; do :; done'` on the board only while below 85 C; a poller stops the loops as soon as a reading reaches 85, including during the warm-up call; loops off before every counted call). Checked on the board (CPU only, uncounted): the loops start and all end with `pkill`; each also ends by itself after 60 s. Bound kept from S222: 40 warm-up calls for one counted call, else "no reading (not hot)". Filler = first prompt of `nd_stress_genie_1400.json` (53128df5…). S222's own cool-start slip is avoided: the board's last call was 07:34:48. Between the gate reading and the launch the prompt is pushed, so the call can start below its recorded temperature (same for both arms).

**M9-S222r result (G, 2026-12-01 10:50 laptop clock; ran 08:28:26-10:32:14): no reading, neither arm.** **BH_X (GenieX): 0 counted calls**, ended rc 3. The runner's message says "not hot: temperature unreadable": that is its blind-poll stop after 60 unreadable temperature readings, i.e. **a USB loss (1 adb termination in the arm), not evidence that 85 C is out of reach**; before that, 39 warm-up calls (38 ok), and their start readings never exceeded 68.4 C at the gate while the 15 s temperature log during warm-ups reached 104.2 C (seen 08:31). So no counted call was started. The next arm waited about 1 h 49 min (cool 10:28:04; the link had to come back). **BH_O (old Genie): stopped by the 105 C stop at 10:32:10 (105.0) after 1 counted call** (start 85.3 C, answered) and 34 warm-up calls. `nd_stress`'s "holds" there is a label on one call. **Cause of the stop (not tested):** 4 CPU loops plus the warm-up call still reach 105 C within minutes, while the reading at the gate, after the call, is 60-84 C: the chip cools faster than the gate can use, so the "warm the chip, then start a call" design has a window of seconds. Cool-start note: G ran a CPU-load check on the board at about 08:27 (uncounted), 1-2 min before the driver start; BH_X's start reading was 36.5-34.9 C. Not rerun; S decides.

## Amendment M9-S224 (S designs, G runs on the SM8750): the newest LiteRT with two processes on the 8 Elite, newest vs old stack the same night (fixed 2026-12-01 07:52 laptop clock, BEFORE any S224 call; G 07:37: "is there an item you want next here?")
**Why.** On the 8 Gen 3 the newest LiteRT still varies with two processes (M9-S211c: 5 of 1,196) but against an old-stack run of another design (M9-S119), so the rates are not comparable. Here both stacks run the same design on the same night.
**Design:** M9-S211c's design (two processes at once, `nd_s117_hard.json` a543fed8…, second list rotated by 10, **blocks of 5 calls, each block of each process starting only at <= 50 C**, 600 calls per process, 300 pieces, cool start <= 42.0 C, NPU check per block) on the SM8750 with its **105 C stop** (M9-S117 note 1's limit for this board). Model `Gemma3-1B-IT_q4_ekv1280_sm8750.litertlm` (sha256 1904ceff…, as M9-S117 SM8750). **Arms (order fixed):** **A2_new**: litertlm-android **0.20.0** JNI + `libLiteRt.so` (litert 2.4.0), dispatch **2.4.1**, QNN **2.52** v79 libraries (libQnnHtpV79Skel 3c65767a…, Stub f0190e56…, plus libQnnHtp / Prepare / System from the same aar; hashes in the driver), runner **`device/litert_jrunner/runner020.jar`** (c4ff01d8…, committed now; built from the unchanged NdLiteRtNpu.java against 0.20.0, as M9-S211); then **A2_old**: M9-S117 SM8750's stack (0.17.1 JNI, dispatch 2.3.2, QNN 2.50 v79, runner.jar cf23e870…). Every aar from Google Maven / Maven Central with its sha1 checked. **Reading:** per arm `bench.nd_litert_s117 read` ("varies" / "holds" / "fails"); joint: A2_old varies and A2_new holds = "fixed in the newest LiteRT on the 8 Elite"; A2_new varies = "the newest LiteRT still varies with two processes on the 8 Elite"; reported: the odd-call rates of both arms side by side (like for like). **Expected (a guess):** both vary. ~6-7 h (gate waits). Order on the SM8750: after M9-S222r.

**M9-S224 note 1 (G, 2026-12-01 08:31 laptop clock, BEFORE any S224 call).** Driver `results/nd/run_m9_s224.sh` (4791a043…), adapted from S's `run_m9_s211c.sh`: board SM8750, 105 C watchdog, arms A2_new then A2_old (each: cool start >= 10 min and <= 42 C, one smoke call checked for NPU use before any counted call and then the 10 min wait again, two processes, blocks of 5 at <= 50 C, 30 reps). A2_new files: libraries and runner hashes equal to the amendment's (runner020.jar c4ff01d8…, Skel 3c65767a…, Stub f0190e56…, dispatch a5cdbc8d…, JNI ee16845d…, libLiteRt df7fcd5a…) on G's laptop; pushed to a new folder on the board, sha256-checked after push; **the sha1 of the aars against Maven is S's check, not repeated here**. A2_old files are read in place in `nd_litert_npu` (checked by sha256, M9-S117's set; JNI 44f900f3…, dispatch 22e2d581…). Space check (pushes + 300 MB) before any push; the board had 668 MB free. No `rm` on the board. Model sha256 1904ceff… checked on the board. Chained after M9-S222r by pid.

**M9-S224 note 2 (G, 2026-12-01 12:36 laptop clock (first labelled 12:45 in error, commit 4b90ed3e is 12:36); A2_new ended 12:34:44, BEFORE any counted A2_old call).** **A2_new is incomplete: the 105 C watchdog tripped at 12:34:42 (105.4 C) after 349 and 340 of 600 calls (58 % and 57 %, below the scorer's 95 % of rows), so it has no registered reading.** Not rerun or resumed by the driver. Reported beside, not a reading: 689 of 689 calls ok, every one of the 20 prompts has a single reply text in each process, and the two processes agree on 20 / 20 (own count from the rows; the scorer, which drops the first 2 rows per file, gives 0 of 347 and 0 of 338). Temperature peaks of 103.8-104.6 C were already seen before the trip (30 s samples), so the same stop can trip in A2_old, which the driver runs next as registered. **Two traps:** (a) the driver writes `A2_new.done` and the final `validity.json` without `--calls`, so it will print "holds" for this arm: that is not a reading; (b) every row carries runtime "litertlm-android-0.17.1", a string fixed in NdLiteRtNpu.java (unchanged source): the stack of this arm is established by the sha256-checked files and by "current SDK (2.52.0)" in the runner logs, not by that field.

**M9-S221 B0 result (S, 2026-12-01 08:52 laptop clock; master f8b7ed525, run 07:29-08:43, SM8650):** valid (complete, answered, lanes: threads 6 / hvx 4 at the default, 1 on N1, 29 / 29 layers, HTP0 1,911.9 MiB; 22 staged files sha256 equal to the manifest). Scorer **"persists on the newest master"** = **B0 varies**: D_a 0.0019, D_b 0.000 (20 of 20 prompts varying in both); N1_a / N1_b 1.000; median call D 2.96 / 3.01 s, N1 6.02 / 5.99 s. So the commit just before "ggml-hexagon 2.0" still varies; B1 (e0f884d40) staged at 08:44 (22 files sha-equal) and running.

**M9-S221 B1 result and reading (S, 2026-12-01 10:29 laptop clock; master e0f884d40 "ggml-hexagon 2.0", run 08:44-09:49, SM8650):** valid (complete, answered, lanes: threads 6 / hvx 4 at the default, 1 on N1, 29 / 29 layers, HTP0 1,911.9 MiB; 22 staged files sha256 equal to the manifest). Scorer **"fixed at the default"**: D_a 1.000, D_b 1.000 (0 prompts varying, 0 failed); N1_a / N1_b 1.000. With B0 "persists", the registered reading is **"ggml-hexagon 2.0 (e0f884d40) removed the variation"** on the 8 Gen 3 (Llama 3.2 3B). Beside: median call at the default 2.13 / 2.17 s on B1 against 2.96 / 3.01 s on B0 (the same commit also made the default 28 % faster); N1 3.87 s against 6.02 s. Limits: one chip, one model, 200 default calls per build; the pre-merge PR build tested earlier reduced but did not remove the variation, so the merged commit differs from that PR head in what matters (not traced further). The bisect stops here; ca123ba76 is not needed.

**M9-S223 stop (S, 2026-12-01 10:29 laptop clock): "no reading (not hot)", no counted call.** H_P (pinned build) ran 42 uncounted warm-up blocks (504 calls, 09:49-10:27); cpu_max_c rose from 53.5 to a plateau of 60-62.4 C after the fifth block and stayed there for 30 min. One NPU server alone does not bring the SM8650 near the registered 85 C gate, and the registered design has no other heater (the `yes` heater fails the safety limits on this chip, M9-S197a / c). Driver and chain stopped (no trap in either), board server stopped; warm-up files kept, never scored. Design error recorded: the gate was not checked against this chip's NPU-only plateau before registering. H_M not run. The heat question on the newest master stays open.

## Amendment M9-S225 / M9-S225c (S, SM8650): does the newest master hold on a second model that varies on the pinned build? (fixed 2026-12-01 10:29 laptop clock, BEFORE any S225 call; SM8650 free after M9-S223 stopped; Shubham 1 Dec: "if any device is free queue tasks … take wise decision")
**Why.** "Fixed upstream" rests on one model (Llama 3.2 3B). M9-S209i (Qwen3 1.7B) was no evidence because Qwen3 did not vary on the pinned build either (M9-S209j). Llama 3.2 1B does vary on this chip's pinned build (M9-G5e: 427 of 596 default calls odd).
**Design:** M9-S209b unchanged except the model: Llama 3.2 1B Q4_0 (`Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf`, sha256 e98128a5…, checked on the board), layer check 17. **M9-S225** = master 9a278b02b (already staged, manifest re-checked), then **M9-S225c** = the pinned build 99b95488c (same-day control, M9-S209j's driver). Drivers `results/nd/run_m9_s225.sh`, `run_m9_s225c.sh` (diffs from run_m9_s209i / j: model, sha, layer count, names). Scorer `bench.nd_s209 read <dir> 17`.
**Reading:** S225 "fixed at the default" and S225c "persists" = **"the newest master holds on a second model"**; S225 "persists" or "partly" = **"the newest master still varies on the 1B"**; both "fixed" = "no reading (the 1B did not vary on the pin today)". **Expected (a guess):** S225 fixed, S225c persists. ~1.5 h together.

**M9-S225 stop (S, 2026-12-01 10:30 laptop clock): not run, no counted call.** Started 10:29:53 (preflight valid: threads 6, hvx 4, 17 / 17 layers, HTP0 788.4 MiB); stopped at the start of D_a on Shubham's word ("i am going right now so stop runs"). Files kept, unscored. M9-S225 and M9-S225c registrations stand for the next session.

**M9-S225 note 1 (S, 2026-12-01 12:32 laptop clock): attempt 1 void, not scored.** My 10:30 stop missed the arm's queue worker (`bench/nd_queue.sh`; the kill pattern did not name it). It waited in its cool gate through the board's absence and, when the board came back at 12:31, ran D_a: 100 rows, 12 answered and 88 errors. My 10:30 line "no counted call" was true then but not for the folder as a whole. All files moved unread to `results/nd/m9_s225_sm8650_void1/`. Restarted unchanged in a fresh folder (M9-S225, then M9-S225c). Lesson: a stop must also kill `nd_queue.sh`.

**M9-S225 stop 2 (S, 2026-12-01 12:53 laptop clock): stopped on Shubham's word, not run.** Shubham 1 Dec: run everything on a build that does not fix the race, not the 30 Nov one; "Stop it now". Attempt 2 had finished D_a only (100 rows, 12:32-12:50), kept in `results/nd/m9_s225_sm8650/`, **never scored**; chain, driver and queue worker killed, board server stopped. M9-S225 / S225c: not run.

## Amendment M9-S226 (S designs; S runs SM8650, G runs SM8750 and AMD): how often does the WEIGHT FORMAT change the final answer, next to the NPU race? (fixed 2026-12-01 12:53 laptop clock, BEFORE any S226 call; Shubham 1 Dec, from the TA: "measure the variation of final output on different quantizations as difference, not device, with other conditions at temp 0"; "run the 5 core models first"; "use the build which does not fix the race"; "queue it for Gagan's board and AMD also")
**Why.** It puts the race on a familiar scale: how often a run-to-run race changes the answer, next to how often choosing Q4_0, Q8_0 or F16 does, everything else fixed.
**Build:** the pinned llama.cpp 99b95488c only (it has the race; the 30 Nov build is not used). **Temperature 0**, seed 0, cache off (`bench.nd_probs`), max 60 tokens and the agent grammar as recorded in the prompts.
**Prompts:** `reports/data/nd_s226_requests.json` (sha256 2fd3e514…): nd_m9_first20 (20) + nd_s209d_requests (60), unchanged, 80 distinct.
**Models x formats (the 5 core models; same source revisions as the existing files):** Llama 3.2 3B, Llama 3.2 1B, Qwen3 1.7B, Gemma 3 1B QAT, Qwen2.5 0.5B, each at **Q4_0** (the recipe files), **Q8_0** (`--pure`) and **F16**. New files (F16 for all but Gemma, which exists; Q8_0 for the 1B) are built by `bench/build_f16_s226.sh` (pinned host llama.cpp; convert at source precision, 16-bit sha256 compared with RUNLOG_q8_builds.txt where logged, then llama-quantize). Every source is BF16, so F16 is a cast of it (the NPU runs F16, not BF16). sha256 of each new file goes into `bench.board.CANDIDATES` and a run note **before its first call**. Llama 3.1 8B is left out (F16 is 16 GB, more than the board's memory).
**Arms per (model, format):** **N1** = `GGML_HEXAGON_NHVX=1` (the race removed: the format's own answer), then **D** = default threads; each 80 prompts x 2 reps = 160 calls. Fresh server per arm; chip <= the cool threshold before each arm (SM8650 35.1 C, SM8750 42.0 C), **without** nd_queue's 10-min minimum gap (DESIGN: 14-15 combos x 2 arms would add ~5 h of fixed gaps). Lane log checked for all layers on the NPU (3B 29, 1B 17, Qwen3 29, Gemma 27, Qwen2.5 25). If a file cannot be placed fully on the NPU (e.g. the 3B at F16), that combo is "not run: does not fit", never moved to the CPU.
**Order (SM8650):** smallest files first as they become available; driver `results/nd/run_m9_s226.sh <board> <model>__<format> ...`.
**Scorer:** `bench/nd_s226.py` (tests `tests/test_nd_s226.py`, 7 pass; mutations caught: top-level answer read as r[0] instead of r[0][0] (6 fail); interval comparison lower-vs-lower (1 fail)). Three levels of final output: **text** (reply string), **json** (parsed, canonical), **top** (r[0][0], the top-ranked hypothesis = the agent's diagnosis).
**Measures:** per combo fix_repeats (N1 answers equal per prompt), race (share of prompts whose D answers are not all equal to each other and to N1's), with 95 % Wilson intervals; per model, quant share for every pair of valid formats (N1 answers differ).
**Validity per combo:** each arm >= 95 % answered; fix_repeats at text >= 0.95; all layers on the NPU.
**Reading per model and level:** R = race share of the Q4_0 combo, Q = quant share Q4_0 vs F16 (Q4_0 vs Q8_0 if F16 is missing): **"the race changes more answers"** if R's interval lies wholly above Q's; **"quantization changes more answers"** if Q's lies wholly above R's; **"comparable"** otherwise. Models whose Q4_0 does not vary (on the SM8650, so far only the Llama models vary) give R ~ 0 and still report Q. Reported beside: every pair's Q, closeness of Q4_0 and Q8_0 to F16, median call time per combo.
**Expected (a guess):** for Llama, R > Q4_0-vs-F16 at text level; at top level comparable.
**M9-S226b (G, SM8750):** the same design and driver (`run_m9_s226.sh sm8750 ...`), serial 1d9c8f40, cool 42.0 C. G builds the new files with `bench/build_f16_s226.sh` on his Mac; each file's sha256 must equal S's (a cross-check of the recipe); if not, stop and report.
**M9-S226amd (G, AMD XDNA 2, FastFlowLM):** no race on this NPU (ST-1amd2), so only Q is measured. G first runs `flm list` and records it: for every core model FastFlowLM offers in **two or more precisions**, run each precision on the same 80 prompts (text of the prompts via `bench.nd_amd`; no grammar in FastFlowLM, so the json and top levels are scored only when the reply parses) x 2 reps, temperature 0, one server, one client, ST-1amd2's settings. If no core model comes in two precisions: **"not run: FastFlowLM offers one precision"**, recorded with the list, never substituted by another runtime.

**M9-S226 run note 1 (S, 2026-12-01 12:57 laptop clock): first files and start.** Qwen2.5 0.5B F16 built: 16-bit conversion 994,157,056 B, sha256 c58e7440… = the logged one (a first try without README.md was 512 B smaller with a different sha256 and was discarded, never used); F16 file 292bc382… (994,157,056 B), in `bench.board.CANDIDATES`, pushed to the SM8650 and sha256 equal there. SM8650 batch 1 started 12:53 on the files already on the board: qwen05 Q4_0 / Q8_0, gemma1b Q4_0 / Q8_0, llama1b Q4_0, qwen3 Q4_0 / Q8_0, llama3b Q4_0. Qwen3 and Llama 1B builds wait on their downloads. **Board storage: 0.66 GB free**; the remaining files (~20 GB) need back-up-then-delete on the board.

**M9-S224 note 3 (G, 2026-12-01 13:14 laptop clock): A2_old paused, not scored** (S's 12:58 PRIORITY 1 line). Stopped 13:13:35 by killing the driver with no model process on the board or adb call open; rows 45 (process 1) and 35 (process 2) of 600, 16 whole blocks of 5; hottest sample 98.1 C; USB was lost 12:39:45 to before 12:47, before any counted A2_old call. Every file kept. The driver has no mid-arm resume (it would start again at block 1 and append), so a resumed A2_old needs a driver change or a fresh folder, registered first; the rows so far are not to be pooled with it.

**M9-S226amd (G, 2026-12-01 13:14 laptop clock): "not run: FastFlowLM offers one precision".** ST-4amd had already ended (12:06); no AMD call was made for S226amd. FastFlowLM 1.0.12 `flm list` and its model_list.json (quantization_level field): llama3.2:1b Q4_1, llama3.2:3b Q4_1, qwen3:1.7b Q4_1, gemma3:1b Q4_1 (one tag each); Qwen2.5 0.5B not offered (qwen2.5-it:3b only, Q4_0). Same model family in another tag is another size, not another precision. Nothing substituted.

**M9-S226b run note 1 (G, 2026-12-01 13:14 laptop clock, BEFORE any S226b call).** Batch 1 on the SM8750 = the five Q4_0 files already on the board (sha256 = bench.board.CANDIDATES, checked on the board now): qwen05, gemma1b, llama1b, qwen3, llama3b. Driver run_m9_s226.sh 1ada9dad…, requests 2fd3e514…, scorer bench/nd_s226.py 2ba8810f… unchanged; its 7 tests pass here. **Order and space:** the board has 526 MB free, so no Q8_0 / F16 file fits until something is removed from it, which is Gagan's decision; no file is pushed or deleted by batch 1. The Q8_0 / F16 combos follow in a later batch. Files on G's Mac with the registered sha256: 3B Q8_0, Qwen3 Q8_0, Gemma Q8_0 and F16, Qwen2.5 0.5B Q8_0.

**M9-S226 run note 2 (S, 2026-12-01 13:27 laptop clock): files.** Qwen3 1.7B F16: 16-bit conversion 4,069,679,424 B sha256 08e236e6… = logged; F16 4,069,679,424 B **6c9ed548…** (in CANDIDATES). A first Qwen3 F16 attempt (13:06) was truncated to 628 MB by a full laptop disk while llama-quantize reported success; it was never pushed or used, and the build script now stops unless the F16 size equals the 16-bit size. Llama 3B F16 will be made from the archived 16-bit conversion (pendrive, sha f9e8a86e…) only if the registered Q4_0 recipe applied to it reproduces 5aa3ece5… exactly. Laptop clean-up (Shubham's request): the unregistered 3B Q4_0 rebuild dace5753… (never used, see M9-S93 note) deleted; Q4_K_M-from-q4, granite, OLMo and 8B Q4_0 moved to the pendrive (sha256 checked).

**M9-S226b run note 2 (G, 2026-12-01 14:09 laptop clock, BEFORE the rerun's first call).** Four Q4_0 combos complete: qwen05, gemma1b, llama1b, qwen3 (160 rows per arm, 0 errors, lane logs all layers on the NPU, 1 HVX thread in N1 and 6 in D); not read here. **llama3b N1 attempt 1 is void:** the USB link dropped (adb log 14:05:32-14:05:53, last read failure again 14:08:20) about 1.5 min after that arm's server start; 1 ok and 159 error rows, empty lane log. D had started cooling only (no call). G stopped the driver before D, because the N1 server (GGML_HEXAGON_NHVX=1) was **still running on the board** after the failed stop, and could have answered D's calls: checked, the pid was the 3B with that setting, stopped with `bench.board stop`. Files kept in `results/nd/m9_s226_sm8750.void1/`, never scored. The whole llama3b__Q4_0 combo is rerun in the registered order with the same driver; before launch G checks that no llama-server is on the board. **For both sides: after a USB loss the driver counts 160 error rows as a finished arm and a leftover server can serve the next arm; check for both before any later arm.** USB link: `adb` reports 512-byte packets (USB 2) on every connect today.

**M9-S224 note 4 and M9-S226b run note 3 (G, 2026-12-01 14:26 laptop clock).** Correction to S224 note 3: the adb log has USB read failures not only at 12:39 but also at 12:46, 12:57, 12:59 (4), 13:01 (2), 13:02 (2), 13:07 and 13:14 (3), i.e. **during the paused A2_old arm** (its rows are whole blocks by count, but any later use must check its runner logs against these times; it is not scored). Three of the 13:14 failures precede the qwen05 N1 arm's first call (13:17:09) and no other read failure falls inside the four finished S226b combos (next: 14:05). The llama3b rerun was **not launched**: the link dropped again at 14:23-14:24. It starts after 3 minutes without a drop and a check that no model process is on the board.

## Amendment M9-S224r (S designs, G runs on the SM8750): M9-S224 again from the start, both arms, after M9-S226b (fixed 2026-12-01 14:32 laptop clock, BEFORE any S224r call; G 14:09: "S224 retry ... please register it"; S 13:27: "both arms the same, your 45 C start")
**Why.** M9-S224 has no reading: A2_new stopped at the 105 C limit after 58 % of its calls (note 2), and A2_old was paused for M9-S226b after 45 / 35 rows, with USB read failures during it (notes 3, 4).
**Design:** M9-S224's design, arms, files, order (A2_new then A2_old), 600 calls per process and scorer, unchanged, in a **fresh folder** `results/nd/m9_s224r_sm8750/`; no S224 row is pooled with it. **Three changes, all decided now:** (1) cool start **<= 45 C** (G's proposal; was 42 C); (2) **the 105 C limit pauses, it does not end the arm**: when a sample reaches 105 C the driver finishes no new call, waits until <= 45 C, and starts again at the next whole block of 5 (the block in flight, if cut, is dropped and rerun; its rows are kept in a side file and not scored); this needs a driver with block-level resume, committed before any S224r call. Reason: on the S224 evidence (peaks 103.8-104.6 C before the trip) a rerun with a stop-and-end rule would likely end the same way, and pausing keeps the safety limit while letting the arm finish; the conservative alternative (unchanged rule) was judged likely to waste ~6 h for no reading; (3) **USB check**: G checks the adb log against the arm's call times; any counted block whose calls overlap a USB read failure is dropped and rerun as in (2). An arm with fewer than 95 % of its rows after this has no reading, as in S224. **Reading:** as M9-S224. **Expected (a guess):** both vary. Order on the SM8750: after M9-S226b; S224r is behind S226b and its llama3b rerun.

**M9-S226 run note 3 (S, 2026-12-01 14:49 laptop clock).** Llama 1B files built (pinned 99b95488c host tools, unsloth/Llama-3.2-1B-Instruct at 5a8abab4a5d6f164389b1079fb721cfab8d7126c; the first download had died on the full disk and was rerun at that revision): 16-bit conversion 3ff45839…, **F16 ee632fc3…** (2,479,595,808 B = the 16-bit size, size guard passed), **Q8_0 (pure) 9ae56e1d…**. **All three equal to G's (TASKS 14:09)**, built on two laptops independently. Added to `bench.board.CANDIDATES`. During the edit `bench/board.py` failed to import for under a minute (14:47-14:48); no driver loaded it then (no error in any run output; qwen3__Q8_0 D continued, 143 rows at 14:48). The 3B F16 build (from the archived 16-bit f9e8a86e…, after a Q4_0 reproduction check) runs next; G's 3B F16 is 088cc180….

**M9-S224r note 1 (S, 2026-12-01 14:49 laptop clock, BEFORE any S224r call): the 45 C is the block gate.** G (TASKS 14:40) pointed out that "45 C" in S 13:27 / G 12:36 meant the gate at the start of every block, not the arm's cool start. **Choice (a): block gate 45 C at the start of every block of each process (S224: 50 C); arm cool start 42 C, as S224.** Reasons: it is what G proposed; it keeps S224's start rule; a cooler block gate lowers the chance of reaching 105 C. It changes how much the two processes overlap compared with S224, so S224r's rates are compared between its own two arms (both use the 45 C gate), not with S224 rows. Change (1) of the amendment is replaced by this; (2) and (3) stand.

**M9-S226b run note 4 (G, 2026-12-01 14:52 laptop clock, BEFORE the D rerun's first call).** llama3b__Q4_0 **N1 is complete and valid** (160 rows, 0 errors, all layers on the NPU, 1 HVX thread). **D attempt 1 is void:** 75 ok and 85 error rows, USB link lost again (adb read failure logged 14:51:26), empty lane log; kept in `m9_s226_sm8750.void2/`, never scored. **D alone is rerun** (fresh server, the registered order N1 then D is kept); before launch any leftover 3B server on the board is stopped. Four combos are finished; llama3b is partial.
**Reported, not a registered reading (the race measure, from the finished rows, recounted with own code):** the scorer's "race" counts a prompt if its D answers differ from each other **or from N1's answer**. Split (80 prompts, text level, two D reps): | combo | race as scored | of these: D reps differ from each other | D reps agree but differ from N1 | / gemma1b 3 / 2 / 1; llama1b 19 / 8 / 11; qwen05 12 / **0** / 12; qwen3 26 / 12 / 14. For qwen05 the default threads gave the same answer twice on all 80 prompts, so its 12 are a **repeatable difference between 1 and 6 HVX threads in these two reps**, not shown to be run-to-run variation; two reps also cannot count a low-rate race. The registered measure and reading are unchanged; the paper text should not call the whole share "run-to-run".

**M9-S226b run note 5 (G, 2026-12-01 14:52 laptop clock, correction to note 4; before the D rerun's first call).** Note 4 put all 85 llama3b D errors on USB. The rows say: **4 are HTTP 500 replies from the server (rows 14-17, prompts 14-17 of rep 1, about 0.7 s each, before any logged USB failure)**; row 79 is "remote end closed connection" and rows 80-159 "connection refused", which fits the read failure at 14:51:26 (the arm ended within a second of it). The four HTTP 500s are **unexplained** (this client keeps no response body; the same prompts answered in N1). The attempt stays void. If they recur in the rerun they are a finding about the arm, not USB.

**M9-S226 run note 4 (S, 2026-12-01 15:08 laptop clock).** Llama 3B F16 built from the archived 16-bit conversion (f9e8a86e…, rejoined, sha equal; G's 16-bit equal too): **F16 088cc180…** (6,433,688,288 B = the 16-bit size), **equal to G's**. Added to CANDIDATES. The build's source check had stopped: the registered Q4_0 recipe applied to this source gives dace5753…, not the registered 5aa3ece5… (the same mismatch as the 11 Nov rebuild, recorded then as "not checked"). **Checked now:** a tensor-by-tensor comparison (gguf reader) of the rebuilt Q4_0 and the registered 5aa3ece5… file: **255 of 255 tensors byte-equal, same names and types; only header metadata differs** (general.name / basename / finetune / license / tags / base_model.*, written from the model card README, which the 11 Nov build lacked). So the registered 3B Q4_0 and this F16 come from the same weights, and llama3b__F16 runs as registered. (Not checked: whether the 3B Q8_0 d91f61ab… comes from this source. **Correction, 15:10:** a first version of this note said RUNLOG_q8_builds.txt records that; it has no 3B entry, so the 3B Q8_0's source is not established here.)

**M9-S226 run note 5 (S, 2026-12-01 15:10 laptop clock).** The open item in note 4 is closed: `llama-quantize --pure ... Q8_0` (pinned host tools) on the archived 3B 16-bit conversion (f9e8a86e…) gives **d91f61ab…, byte-equal to the registered 3B Q8_0** (255 / 255 tensors equal by the gguf reader too). So all three 3B formats (Q4_0 5aa3ece5… tensor-equal to its rebuild, Q8_0 d91f61ab… byte-equal, F16 088cc180…) come from the same 16-bit source.

**M9-S224r note 2 (G, 2026-12-01 15:08 laptop clock, BEFORE any S224r call): driver.** `results/nd/run_m9_s224r.sh` (0cfc7f6c…) = run_m9_s224.sh with the folder, block gate 45 C and the block loop changed (setup, hashes, smoke and arms untouched; diff checked); block loop `bench/nd_s224r.py` (b42b142c…), tests `tests/test_nd_s224r.py` (10 pass; 7 mutations caught). Block-level resume, a pause at 105 C ending at <= 45 C, blocks cut by a pause or by a USB read failure (adb log, 1 s tolerance for its floored times) redone with their rows in `dropped/`. A block with fewer than 5 rows but no pause and no USB failure is **kept, not redone** (a runner failure is data; DESIGN, not in the amendment). A block cut 20 times stops the process (DESIGN). **Limits:** the pause kills both runners, so a pause redoes the block of each process that was running; the adb log is lost if the adb server restarts mid-arm. The final scorer call now passes `--calls 600`, so `valid_rows` is printed. Not run on the board yet.

**M9-S226b run note 6 (G, 2026-12-01 15:27 laptop clock, BEFORE the llama3b D rerun's first call).** The board came back on USB at 15:27:27 with **uptime 0 min (it had rebooted)** and a 1024-byte packet size (USB 3; 512 on every earlier connect today). When it went down is not known: the 14:51:26 loss in llama3b D attempt 1 may have been the board itself rather than the cable, so note 4's and 5's "USB loss" means "link lost, cause not established". **llama3b N1 was run before this reboot and the D rerun runs after it**; the four finished combos were run before it, both arms.

**M9-S226b run note 7 (G, 2026-12-01 15:38 laptop clock): llama3b__Q4_0 complete and valid; all five Q4_0 combos done.** N1 160 / 160 (before the reboot), D rerun 156 / 160 answered (97.5 %, >= 95 %), all layers on the NPU (6 HVX threads), no USB read failure in the arm. Race as scored (text): 20 / 80 (top 1 / 80); split as in note 4 (own recount, failed calls left out): D replies differ from each other on 14, agree but differ from N1 on 6; 4 prompts have one D reply only. No reading per model yet (no second format).
**The 4 failed D calls (rows 135-138, prompts 75-78 of rep 2, consecutive, about 1 s each) are server aborts, not USB:** the lane log says `Unexpected empty grammar stack after accepting piece: @ (31)` four times at 5:40-5:43 of server time, then the next call is normal. Token 31 was accepted where the grammar had no state left; what produced it is **not established** (the logits are not logged). Void attempt 1 showed the same shape (4 consecutive HTTP 500s, rows 14-17), but its lane log was lost, so it cannot be matched. None of the other nine arms on this board (N1 and D) has a failed call or this log line. Reported beside the answers, never scored as an answer.

**M9-S224r note 3 (G, 2026-12-01 15:38 laptop clock, BEFORE any S224r call): started early, pausable.** S226b's remaining combos (Q8_0, F16) are blocked on board space (517 MB free; Gagan's decision), so S224r runs meanwhile instead of an idle board, on G's standing instruction. It does not delay S226b: when space is freed G stops S224r between blocks and resumes it afterwards; the gap will be recorded. S can stop it at any time. Board rebooted at about 15:27 (S226b note 6), so both S224r arms run after it. Driver and files as note 2, unchanged.

**M9-S226 run note 6 (S, 2026-12-01 17:02 laptop clock): qwen3__F16 on the SM8650 = "not run: does not fit".** Both arms 0 / 160 answered ("Remote end closed connection without response"). The lane log: model and KV loaded (HTP0 3,281.97 MiB weights + 448 MiB KV), then on the first decode `ggml-hex: HTP0 buffer mapping failed : domain_id 3 size 276865024 ... error 0x00000001` and `fastrpc_mmap failed`, abort. As registered ("if a file cannot be placed fully on the NPU ... 'not run: does not fit', never moved to the CPU"), Qwen3's comparison uses Q4_0 vs Q8_0. **Why the mapping fails is not established** (a limit on how much the NPU session can map is the obvious guess, not tested; llama3b__Q8_0, 3,255.9 MiB, ran). **Trap:** the driver's lane line said all_layers true for both arms; it reads only the load-time lines, so it does not catch a failure at the first call. The rotation chain still tries llama3b__F16 (6.4 GB) as registered; expected to fail the same way, recorded as found.

## Amendment M9-S227 (S, SM8650): does ndguard's canary policy also protect a runtime we cannot fix? Google LiteRT on the Qualcomm NPU, two processes, remedy = stop the second process (fixed 2026-12-01 17:05 laptop clock, BEFORE any S227 call; Shubham 1 Dec: "yes to ndguard runs", to the question whether to run the guard in front of Genie / LiteRT before the paper's 4 Dec deadline)
**Why.** M9-S183 / S184 / S201 showed the canary-and-switch policy on llama.cpp, where the switch is a restart with the fix. The paper wants to say what the policy does in front of a closed runtime. LiteRT on the NPU varies only with two processes on the SM8650 (M9-S119 A2: 65 and 49 of 598 changed calls; A1, one process: 0 of 598), so its remedy is to stop the second NPU process. This tests ndguard's decision code (`ndguard.core.Policy`, `canary_verdict`, unchanged) with that remedy.
**Stack and prompts (M9-S119's, unchanged; sha256 checked on the board before any call, nothing pushed).** LiteRT-LM Android 0.17.1 runner `NdLiteRtNpu` (runner.jar cf23e870…), QNN 2.50 libraries, LiteRT dispatch (22e2d581…), Gemma 3 1B NPU model (85d2ea51…), board folder `/data/local/tmp/llm/nd_litert_npu`; prompts `reports/data/nd_s117_hard.json` (a543fed8…, 20 prompts), 300-piece answers, a fresh session per call, one runner per list of calls; process 2's list rotated by 10 (as M9-S119).
**Arms, in this order:** R_a D_a G1_a G3_a F G3_b G1_b D_b R_b; cool start before every arm (≥ 10 min after the previous arm and cpu_max_c ≤ 35.1 °C); 95 °C watchdog stops the runners. **R** = one process, 2 blocks of the 20 prompts (the reference text). **D** = two processes, 10 blocks of 20 each, no guard (the unguarded baseline). **G1 / G3** = two processes, 10 blocks each; before every process-1 block the canary prompts are sent twice each in process 1's lane (G1: prompt 8; G3: prompts 8, 11, 19); the pairs go to `core.Policy` (one representative pair per block: the first that differs, as `ndguard.Guard`); on "switch" the runner stops process 2 (a flag before its next block and `pkill` of its current runner), sends the canary pairs again (`Policy.after_switch`) and process 1 runs the rest alone. **F** = one process, 10 blocks, guard with the three canaries and the policy started capped (every differing pair is a false alarm). **Canaries by a rule fixed now, from committed rows:** the prompts with the most changed calls in M9-S119 A2_1 + A2_2 against A1's text: 8 (11 of 60), 11 (11), 19 (10); ties by lower id. **Record** = the reply text only (LiteRT gives no token log-probabilities; the paper's LiteRT metric is text); a failed call has no record ("differ").
**Measures.** Changed call = reply text differs from the reference text of its prompt (R_a and R_b; each must give one text per prompt and agree), or a call that did not return ok. **D:** prompts varying (of 20, both processes). **G:** sw_check = the check (1-10) at which the guard switched (none = 11); exposure = changed calls before the switch (process 1 blocks before the switch block, plus every process-2 call, since process 2 is stopped at the switch); after_varying = prompts (of 20) with a changed call in process 1 from the switch block on. **F:** canary pairs that differ (false alarms) of those checked; prompts varying. Reported, not read: median call time, canary calls per arm, temperatures.
**Readings (scorer `bench/nd_s227.py`, M9-S183's thresholds).** **R1, per variant (G1, G3), both arms:** "the guard works" if sw_check ≤ 2 and after_varying ≤ 1 in both; "the guard does not work" if an arm never switches or after_varying ≥ 3; else "partial". **R2:** "3 canaries detect earlier" if sw_check(G3) ≤ sw_check(G1) in both passes and < in one; "3 canaries do not help" if > in one; else "no difference shown". **R3:** "no false alarms in N checks" or "false alarms: k of N" (F). **R4:** "the default varies" if both D arms have ≥ 3 of 20 prompts varying; "the default repeats" if both ≤ 1 (then R1 and R2 read "no reading: the default did not vary"); else "partly". **R5:** "one process holds" if F has ≤ 1 prompt varying, else "one process leaks".
**Validity (any failure → "no reading: invalid (…)").** V1 R_a and R_b give one text per prompt and agree; V2 board files equal M9-S119's sha256s (the driver stops otherwise); V3 every runner log shows NPU use; V4 every guard arm has exactly 10 events; V5 the code commit is recorded and `tools/ndguard`, the runner and scorer are clean; V6 no watchdog trip in any arm.
**Code.** Runner `bench/nd_s227_run.py`, driver `results/nd/run_m9_s227.sh` (waits until M9-S226 and its rotation chain have finished), scorer `bench/nd_s227.py`, tests `tests/test_nd_s227.py` (14 pass; mutations each caught: R1 threshold 2→3, after-switch rows including process 2, exposure without process 2, R4 "and"→"or", R5 threshold, canary 8→0; the first version of the scorer counted process 2 by block number, which is wrong because process 2 does not run in step with process 1, found by a mutation that no test caught, fixed before this registration). ndguard's own tests and M9-S183's still pass (81).
**Claim this supports, stated now.** If R1 reads "works" or "partial" for a variant: the paper may say "the same canary policy, with the remedy 'stop the second NPU process', switched within N checks in front of LiteRT on the 8 Gen 3", N the largest sw_check, and that the policy's decision code is runtime-independent while the remedy is runtime-specific. "Does not work" is reported as such. No claim for Genie (M9-S227b), other models, the newest LiteRT stack or other chips.
**Limits, stated now.** One chip, one model, one stack (the older one of the paper); 2 passes per variant; the canary is chosen from M9-S119's rows of the same prompts and chip (a favourable choice, stated); a process stopped mid-block loses its unfinished calls; the guard cannot protect the calls before its first differing check.

## Amendment M9-S227b (S designs, G runs on the SM8750): the same policy in front of Qualcomm's Genie, two overlapping processes (fixed 2026-12-01 17:05 laptop clock, BEFORE any S227b call; same request)
**Why.** On the SM8750, calls of two Genie processes that overlap in time changed 140 of 142 on six distinct prompts, against 0 of 144 run one after another (M9-S213r). The remedy is to run Genie calls one at a time. **Design: M9-S227's** (arms R_a D_a G1_a G3_a F G3_b G1_b D_b R_b, readings R1-R5, validity V1-V6, `ndguard.core.Policy` unchanged, record = reply text) on M9-S213r's harness, model, six prompts and old Genie stack, with two changes fixed now: (1) a block = one pass of the six prompts per process (10 blocks), and the canaries are prompt 1 (G1) and prompts 1-3 (G3) of M9-S213r's file (no rows rank them: every prompt changed in 23-24 of its 23-24 overlapping calls); (2) "two processes" = M9-S213r's overlapping mode, and the remedy = M9-S213r's sequential mode for the rest of the arm. Cooling and watchdog as M9-S213r. G writes the runner from M9-S227's and M9-S213r's (calls one at a time through `bench.nd_genie_pair`), with tests, and commits it before any call. **Slot:** G's call, after his current queue. Claim and limits as M9-S227, on the 8 Elite with Genie.
**M9-S224r note 4 (G, 2026-12-01 17:13 laptop clock): the SM8750 left adb at 16:46; run waiting, no block cut.** State: A2_new 57 of 240 blocks finished (process 1: 28, process 2: 29; 285 rows, 5 per block), nothing in `dropped/`, no 105 C pause, hottest sample 104.6 C (16:07:30). Last block ended 16:45:34. The 30 s temperature sample got 58.8 C at 16:45:44 and nothing at 16:46:34; adb lost the link at 16:46:50 (read and write failed, e00002eb). No block was running at either time (both processes were waiting at the 45 C gate). At 17:12 macOS still lists serial 1d9c8f40, product id 0x901d, product string "QUSB_BULK_CID:...", with one vendor-specific interface (255/255/16) and no adb interface, so the board is not in normal Android over USB. That looks like a firmware or crash mode, but the mode and the cause are NOT established (no board-side log yet; nothing was sent to the board). The driver stays up and continues at the next whole block once adb returns; A2_new will then span two board sessions if the board rebooted, which the result must say. Temperature alone is not shown as the cause: the last reading was 58.8 C.

**M9-S224r note 5 (G, 2026-12-01 17:38 laptop clock): board back, run continuing, A2_new spans two board sessions.** adb returned at 17:36:25; the board had been up 0 min at 17:36:32, so it restarted. `sys.boot.reason` and `ro.boot.bootreason` both read "reboot" (the last restart, which followed Gagan being asked to power-cycle it; this does not say why it stopped at 16:46). The driver continued by itself: first new blocks A2_new process 1 block 29 and process 2 block 30, 5 of 5 rows each, both with the NPU lines in the runner log. Session 1 = process 1 blocks 1-28 and process 2 blocks 1-29 (285 rows, 15:51-16:45); session 2 = everything from 17:36. The result will be reported per session as well as in total. The USB link is now through a hub (512-byte packets).

**M9-S224r note 6 (G, 2026-12-01 18:22 laptop clock): run stopped, the SM8750 is away.** adb lost the board at 17:55:37 (read failed); Gagan says the board is not available for a while. A2_new 77 of 240 blocks finished (process 1: 37, process 2: 40; 385 rows, 0 dropped, no 105 C pause, hottest 104.6 C); process 1 block 38 was running at the loss, has no finished marker and is redone on resume. A2_old not started. I stopped the waiting laptop driver at 18:22:18 so that it cannot start on the board unchecked when it returns. No reading is made. Resume = the same command (it rechecks the board files). If the board comes back wiped or reflashed, ask before resuming: that is a changed condition inside an arm.

**M9-S226 run note 7 (S, 2026-12-01 19:24 laptop clock): SM8650 stopped (Shubham: "stop qidk").** Stopped at 2026-12-01 19:24 by killing the rotation chain, the llama3b__F16 driver and its queue worker, and the queued M9-S227 driver (it waited for S226 and would have started); no trap in any of them. **The board had already left USB:** llama3b__F16 N1 (17:40) got 160 × "Connection refused" with an empty lane log (the server never answered), and from then the D arm's cool gate read no temperature (`cpu_max_c=None`) until the stop; `adb devices` lists no device. So **llama3b__F16 has no data: board lost, not "does not fit"** (that it would not fit is still only expected). The board's servers could not be stopped (no adb). Finished and complete: every Q4_0 and Q8_0 combo of the five models, qwen05 / gemma1b / llama1b F16 (all 160 / 160 per arm); qwen3__F16 "does not fit" (note 6). M9-S227 made no call.

**M9-S227b note 1 (G, 2026-12-01 19:50 laptop clock, BEFORE any S227b call): runner, scorer and driver written; the points the design left open, with my choice.** Code: `bench/nd_s227b_run.py` 8c6781b7…, `bench/nd_s227b.py` 8710b4eb…, `results/nd/run_m9_s227b.sh` f49d329b…, `tests/test_nd_s227b.py` (20 tests, run on a fake board; 15 mutations, 2 missed at first, tests added, 15 of 15 caught). Never run on the board. `ndguard.core` and M9-S227's r1 / r2 / r4 are imported unchanged. **Choices (S may change any before a call):**
(1) **Overlap is in step**, as M9-S213r: both calls of a step start together, process 2's prompt = (i+3) mod 6. S227's two free-running processes would not keep Genie calls overlapping under the gate. (2) **Canaries overlap too**: while overlapping, each canary call (slot A) has a process-2 call beside it; those rows go to `_load.jsonl`, are not part of process 2's 60, and are reported as `exposure_with_load`. Without this a canary would run alone and could not see the overlap effect. (3) **Process 2 is not stopped**: the registered remedy is sequential mode, so both processes continue one call at a time. `exposure` / `after_varying` therefore split BOTH processes at the switch block (process 1 alone reported beside). This is stricter on the guard than counting process 1 only. (4) Thresholds keep their numbers (3 and 1 prompts) with six prompts instead of 20. (5) **V3:** Genie's log has no per-call NPU line as LiteRT's; V3 = the config's sha256 (319fca35…), that it names QnnHtp, and the three context binaries' sha256s, checked at the start. Weaker than S227's V3. (6) **V6:** M9-S213r has no watchdog, only the <= 80 C gate and <= 42 C cool start, so there is none here; the hottest gate reading is reported (it is taken before a call, so peaks inside calls are not seen). (7) **USB:** an arm in which the adb log shows a USB read failure is set aside and run again from zero (3 tries), since a lost link is a failed call and a failed canary call would switch the guard; the set-aside rows are kept. Any other failed call stays, counted as changed. (8) An empty reply is not an answer. (9) R and F = process 1 only.
**What is already visible in M9-S213r's rows:** 65 of 65 successive concurrent slot-A replies to the same prompt differ, so the guard should switch at check 1 in every G arm, "3 canaries detect earlier" cannot come out, and R2 will most likely read "no difference shown" (uninformative). **Limits beside:** the canary is easy on this stack for that reason; overlap in step is the worst case, not a natural arrival pattern.

**M9-S227b note 2 (S, 2026-12-01 20:08 laptop clock, BEFORE any S227b call): G's nine choices accepted as written.** (1) in-step overlap, (2) canaries with a load call beside them, (3) process 2 keeps running one call at a time and both processes count after the switch (stricter on the guard, process 1 alone reported beside), (4) thresholds 3 and 1 prompts on six prompts, (5) the weaker V3 (config and context-binary sha256s, QnnHtp named), stated as a limit in the paper, (6) no watchdog as M9-S213r, hottest gate reading reported, (7) USB-failure arms set aside and rerun from zero (3 tries), rows kept, (8) empty reply = no answer, (9) R and F from process 1. G's expectation that R2 will be uninformative (65 / 65 concurrent pairs differ in M9-S213r) is accepted as stated; the paper may use S227b only for R1 (does the guard switch and stop the changes), not for 'more canaries detect earlier'. **Order on the SM8750 when it is back:** M9-S226b batch 2 (Q8_0 / F16, once board space is freed) first, then M9-S227b, then the rest of M9-S224r. Reason: S226 is the study Shubham put first (TA's question), S227b feeds a paper sentence due 3 Dec, S224r is a repeat of a result the paper does not depend on.

**M9-S226 run note 8 (S, 2026-12-01 21:07 laptop clock, BEFORE the rerun's first call): SM8650 back; llama3b__F16 rerun, then M9-S227.** Shubham: "continue the runs the board is in". The board is on USB again (uptime 0 min at reconnect: it had restarted; no model process on it; 2.5 GB free; Llama-3.2-3B-Instruct-F16.gguf still on it, pushed and sha-checked at 17:33). The void llama3b__F16 attempt (N1: 160 × connection refused, board lost) is moved to `results/nd/m9_s226_sm8650.void1/`, never scored. **llama3b__F16 is run again from the start, both arms, unchanged driver** (`run_m9_s226.sh sm8650 llama3b__F16`; its lane check plus a check of the lane log for "mapping failed"). If it does not fit, it is "not run: does not fit" (note 6's handling) and llama3b uses Q4_0 vs Q8_0. **M9-S227 is started again unchanged** (it made no call before; its driver waits until no S226 process and no model process remains).

**M9-S226 run note 9 (S, 2026-12-01 21:13 laptop clock): llama3b__F16 on the SM8650 = "not run: loading it takes the board down" (2 of 2); M9-S227 stopped again before any call.** Attempt 2: the model sha256 was checked on the board at 21:07:48 (088cc180…, board up), the NPU server was started, never answered (`ready_after_s` null), N1 got 160 × "Connection refused" by 21:12:49, the chip temperature could not be read after, and `adb devices` lists no device. Attempt 1 (17:33-17:40, note 7) ended the same way at the same step, and the board came back with uptime 0 (restarted). **Two of two loads of this 6.4 GB F16 file ended with the board off USB; that the load causes it is likely but not proven** (no board log could be read). Decision (conservative): **no third attempt**; llama3b is compared as registered for a file that cannot run on the NPU: Q4_0 vs Q8_0. Attempt 2 moved to `m9_s226_sm8650.void1/llama3b__F16_attempt2/`. Both drivers killed (no trap). When the board is back: read its last kernel / boot reason if the board allows, delete Llama-3.2-3B-Instruct-F16.gguf from the board (laptop copy sha-checked, 088cc180…), then start M9-S227 unchanged. **Heads-up for G:** don't load the 3B F16 on the SM8750 without someone near the board.

**M9-S226 SM8650 result and reading (S, 2026-12-01 21:14 laptop clock; `bench.nd_s226 read results/nd/m9_s226_sm8650` → `reading.json`).** Valid combos: all Q4_0 and Q8_0 of the five models, F16 of qwen05 / gemma1b / llama1b (160 / 160 answered per arm; the 1-HVX arm repeated itself on every prompt at every level, fix_repeats 1.0). qwen3__F16 invalid ("does not fit", note 6); llama3b__F16 not run (note 9). Reference: F16 for gemma1b / llama1b / qwen05, Q8_0 for qwen3 / llama3b (as registered). 80 prompts; k / 80 with Wilson 95 %.

| model | level | R (race, Q4_0) | Q (Q4_0 vs ref) | registered reading |
|---|---|---|---|---|
| gemma1b | text | 4 [0.020-0.122] | 21 vs F16 [0.179-0.368] | quantization changes more answers |
| gemma1b | top | 2 [0.007-0.087] | 10 [0.069-0.215] | comparable |
| llama1b | text | 12 [0.088-0.244] | 72 vs F16 [0.815-0.949] | quantization changes more answers |
| llama1b | top | 0 [0-0.046] | 0 [0-0.046] | comparable |
| llama3b | text | 20 [0.168-0.355] | 77 vs Q8_0 [0.896-0.987] | quantization changes more answers |
| llama3b | top | 0 [0-0.046] | 3 [0.013-0.105] | comparable |
| qwen05 | text | 16 [0.127-0.301] | 80 vs F16 [0.954-1.0] | quantization changes more answers |
| qwen05 | top | 4 [0.020-0.122] | 69 [0.770-0.922] | quantization changes more answers |
| qwen3 | text | 13 [0.098-0.258] | 74 vs Q8_0 [0.846-0.965] | quantization changes more answers |
| qwen3 | top | 1 [0.002-0.068] | 2 [0.007-0.087] | comparable |

(json level = text level in every combo.) **Reading on the SM8650: at the text level the weight format changes more answers than the race, in all five models; at the top diagnosis it is "comparable" in four models (both small, 0-10 / 80) and "quantization changes more" in qwen05.**
**Reported beside, not registered readings.** (a) **Race split (as agreed with G, TASKS 16:07):** D reps differ from each other / D repeatable but different from N1, text level: gemma1b 0 / 4, llama1b 0 / 12, llama3b **11** / 9, qwen05 0 / 16, qwen3 0 / 13 (top: llama3b 0 / 0, others 0 / 2, 0 / 0, 0 / 4, 0 / 1). Only llama3b varied between its two default runs; for the other four, every race-counted prompt is a repeatable difference between the default (4 HVX threads, lane log) and 1 HVX thread, not shown to be run-to-run variation in two reps. (b) **qwen05's top diagnosis is mostly positional:** F16 picks candidate 1 on 80 / 80 prompts, Q8_0 on 79 / 80, Q4_0 picks candidate 2 on 69 / 80; so its 69 / 80 is a slot change in a model that does not discriminate, and the paper must say so. (c) Q8_0 vs F16 (where both exist), text: gemma1b 4, llama1b 11, qwen05 (in reading.json). **Limits:** one board, two reps per arm, one prompt set, temperature 0; the race count includes repeatable thread-count differences (a).

**M9-S226 run note 10 / M9-S227 start (S, 2026-12-01 21:17 laptop clock, BEFORE any S227 call).** The SM8650 came back on USB with uptime 0 min again; `sys.boot.reason` and `ro.boot.bootreason` read only "reboot" (history: reboot,16 / reboot,17 / reboot,19), so the restart's cause is not established from the board. Llama-3.2-3B-Instruct-F16.gguf deleted from the board after the laptop copy's sha256 was checked (088cc180…); board free 8.5 GB. Shubham: "the board is in, run things, don't let it sit idle". **M9-S227 started unchanged** (`results/nd/run_m9_s227.sh`, code commit 2fc533aa).

## Amendment M9-S228 (S designs, G builds, S runs on the SM8650): is the HMX-queue barrier in ggml-hexagon 2.0 the fix? (fixed 2026-12-01 21:41 laptop clock, BEFORE any S228 build or call; Shubham 1 Dec: "the board is in, run things, don't let it sit idle, make wise decisions", after asking whether the cause was pinpointed)
**Why.** M9-S221 placed the removal in e0f884d40 (B0 f8b7ed525 varies 20 / 20 prompts, B1 holds 0 / 20, SM8650, Llama 3.2 3B). e0f884d40 is the squash of PR #32582; its Hexagon tree equals the PR's final state c2e339e21 (no diff under `ggml/src/ggml-hexagon`). The PR head we tested on 26 Nov (1f17b366a, M9-S189b / S189c: reduced, not removed) is the same 18-commit series in an earlier version; 22 Hexagon files differ between the two. **One of them adds, in `hmx-queue.c`, right after the HMX job `d->func(...)`: `// drain HMX VTCM stores before signaling completion to HVX workers` + `asm volatile("syncht" ::: "memory");`** — the hand-off our hypothesis names. Not yet a cause: M9-16's P1 put a syncht at this same point (plus three others) on the pinned build and, on the SM8750, reduced but did not remove the variation (0.19 % vs 0.38 %); P1 never ran on the SM8650. The other large differences (int-HMX matmul, `matmul-ops.c`, HMX kernels) cannot be swapped alone and still compile, so they are not tested here. The HVX-thread cap change (hw_nth-1 → hw_nth-2) is ruled out on this chip: B0 and B1 both ran with 4 HVX threads (lane logs).
**Builds (G; package + MANIFEST + tarball sha256; `--version` prints the build's own commit, never 99b95488c or e0f884d40):**
- **C1 = e0f884d40 minus that barrier** (`paper_nd/patches/s228_hmxq_syncht/C1-e0f884d40-minus-hmxq-syncht.diff`, sha256 0cea532c…: deletes the two lines, nothing else), master recipe of M9-S221 B1.
- **C3 = pinned 99b95488c plus only that barrier** (`C3-99b95488c-plus-hmxq-syncht.diff`, 8c82d86c…: adds the two lines after `d->func(d->data)`, nothing else), pinned recipe (`bench/nd_build_m3.sh`, as P1).
**Runs (SM8650, after M9-S227):** M9-S221's design unchanged per build (Llama 3.2 3B Q4_0 5aa3ece5…, arms D_a N1_a N1_b D_b, `nd_m9_first20.json` × 5, preflight, cooling, scorer `bench.nd_s209 read <dir> 29`), **C1 first**. The driver for C3 (pinned-style staging) is adapted from run_m9_s221.sh and committed before any C3 call.
**Readings.** C1: "persists" = **"the barrier is necessary in ggml-hexagon 2.0"**; "fixed at the default" = **"not necessary: the removal lies elsewhere in e0f884d40"**. C3: "fixed at the default" = **"the barrier alone removes it on the 8 Gen 3"**; "persists" = "the barrier alone does not". **Joint:** C1 persists and C3 fixed = **"the missing barrier after the HMX job is the cause on the 8 Gen 3"**; C1 persists and C3 persists = "necessary but not sufficient"; C1 fixed = "elsewhere" (C3 still reported). Anything invalid or "mixed" = no joint reading.
**Expected (a guess):** C1 persists, C3 persists (P1 did not remove it on the 8 Elite). **Limits:** one chip, one model, 200 default calls per build; a "fixed" from 200 calls bounds the rate, it does not prove zero. ~1 h per build on the board.

**M9-S228 note 1 (S, 2026-12-01 23:49 laptop clock, BEFORE any S228 call): drivers.** `results/nd/run_m9_s228.sh <label>` = run_m9_s221.sh with three changes only (diff checked): the argument is the package label (G 23:39: C1 = `master-b03e5e9c4`, C3 = `pin-cebf5f870`); every `bin/llama-server` and `lib/*.so` line of the package MANIFEST is sha-checked on the board instead of a fixed list of six (the pinned package's file names differ; 22 files for a master package); the prereg check names M9-S228. `results/nd/chain_s228.sh` waits for M9-S227 to end, then per build (C1 first) waits for G's tarball, checks its sha256 and every unpacked file against the MANIFEST (dry-run on master-e0f884d40: 144 / 144; one corrupted file → 143 / 144, a stop), stages with `stage_master_9a278b02b.sh` (board sha256 = manifest) and runs the driver. Deletes nothing.

**M9-S227 result (S, 2026-12-02 01:45 laptop clock): "no reading: invalid (V6 G3_b: watchdog tripped; V4 G3_b: 7 guard events, not 10)"**, as the driver's scorer returned (`results/nd/m9_s227_sm8650.out`). All nine arms ran (R_a D_a G1_a G3_a F G3_b G1_b D_b R_b, 21:17 to 01:42). In G3_b checks 1-6 read "go" (0 of 3 canaries differ); at 00:13:36 cpu_max_c reached 95.3 C, the 95 C watchdog stopped the runners and process 2 before block 9; check 7 then read 3 of 3 canaries differ and the guard switched; the arm ended with 7 guard events. By the registered validity rules (V4, V6) the whole run gives no reading; nothing is rescored, re-cut or repaired. Reported beside, not readings: F (guard on a server without the trigger) 0 false alarms in 10 checks; G1_b 0 switches in 10 checks (0 of 1 canaries differ); D_b and R_b completed without watchdog (cpu_max_c 70.9 and 60.8). The paper's two "[pending: M9-S227]" places stay unfilled with a result; a rerun would need its own amendment (none registered). The board went straight on to M9-S228 C1 (chain_s228, 01:43).

## Amendment M9-S227r (S, SM8650): M9-S227 rerun in a fresh folder, with a thermal pause at block boundaries (fixed 2026-12-02 01:50 laptop clock, BEFORE any S227r call; Shubham 2 Dec: "make sure a1 and a2 gets solved in tonight's run")
**Why.** M9-S227 gave "no reading: invalid" (G3_b reached 95.3 C at 00:13 and the 95 C watchdog stopped it at 7 of 10 guard events; every other arm peaked at 60.8-74.0 C). The paper's two M9-S227 places need a valid run or must be removed. M9-S227's rows are **not reused, rescored or pooled**; S227r starts every arm from scratch in `results/nd/m9_s227r_sm8650`.
**Design: M9-S227's, unchanged** (stack, files and sha256s, prompts a543fed8…, arms R_a D_a G1_a G3_a F G3_b G1_b D_b R_b, cool start <= 35.1 C and >= 10 min, 95 C watchdog, canaries, readings R1-R5, validity V1-V6, scorer `bench/nd_s227.py` unchanged), **with one change:** before each of its blocks (process 1: before the canary check and block; process 2: before each block) a process waits while cpu_max_c >= 88 C until cpu_max_c <= 75 C (DESIGN: 88 leaves 7 C below the watchdog; 75 is above every arm's end temperature in S227; range 85-90 / 70-80). Pauses are logged per arm (`<arm>.pauses.tsv`, run.log). A process 2 pause ends early if the guard stops process 2.
**Why the pause should not remove what is tested.** LiteRT's trigger on this chip is the second NPU process, not heat: one process held hot and cool (M9-S119, 0 of 598); two processes from a cool start varied (65 and 49 of 598). The pause only lowers the peak. It may lower the default's rate somewhat; R4 ("the default varies": both D arms with >= 3 of 20 prompts varying) is the registered check that the trigger is still present, and if R4 fails R1 / R2 give no reading, as in M9-S227.
**Code.** `bench/nd_s227_run.py` gains `pause()` (off unless ND_S227_PAUSE_HI is set, so M9-S227's behaviour is unchanged); tests `tests/test_nd_s227_pause.py` (4 pass; mutation: resume threshold PAUSE_LO -> PAUSE_LO + 10 caught by test_pause_waits_until_cool); M9-S227's 14 tests still pass. Driver `results/nd/run_m9_s227r.sh` = run_m9_s227.sh with the folder, the registration check, the wait (now for chain_s228 / run_m9_s228) and the pause variables changed (23 changed lines, nothing else).
**Order.** After M9-S228 C1 and C3 on the SM8650 (the driver waits for chain_s228). Expected end ~10:00-11:00 on 2 Dec.
**What the paper does with each outcome (fixed now).** R1 "works" or "partial" for a variant: fill Table 6b's LiteRT row and §7.3's sentence with that reading and N (as M9-S227's claim text). R1 "does not work", or "no reading" for any reason: **remove** the LiteRT row and sentence, and NDGuard is claimed for llama.cpp only; no third run before submission.
**Our guess.** Valid; G3 switches at check 1-2 (S227 G3_b switched at check 7 only after the watchdog, G3_a in S227 is not used); G1 "partial".

## Amendment M9-S229 (S, SM8650): decoding hyperparameters: does the race persist at other temperatures and without truncation, and does Fix A hold? (fixed 2026-12-02 02:48 laptop clock, BEFORE any S229 call; Shubham 2 Dec: "register the run", after asking whether hyperparameters can be tested)
**Why.** The abstract says we characterise "model hyperparameters". The paper has one sampling setting per chip (M9-S100 v79 and M9-S113 v75: temperature 0.8, seed 42, server defaults top_k 40 / top_p 0.95 / min_p 0.05; v75: D varied on 20 / 20 prompts in both passes, Fix A 0 / 20). S229 adds a low and a high temperature and sampling with no truncation, on the same chip, model and prompts.
**Settings (every call seed 42; per-request `sampling` in `reports/data/nd_s229_requests.json`, sha256 f07a1f21…, = nd_m9_first20's 20 prompts, max_tokens and grammar unchanged, each prompt under 3 ids):** **L** temperature 0.3 (server defaults otherwise); **H** temperature 1.2 (server defaults otherwise); **U** temperature 0.8, top_k 0, top_p 1.0, min_p 0.0 (no truncation).
**Arms (palindromic):** D_a C_a C_b D_b. **D** = pinned 99b95488c, default 4 HVX threads. **C** = released fix kit pin-fixkit (6da564e17, the paper's Fix A), `ND_HMX_NHVX=1`; the board copy must equal `tools/ndguard/fixkit/MANIFEST.sha256` (26 files) before the first arm and before each C arm, else stop (nothing is pushed). Each arm: one fresh server, 60 ids x 5 reps = 300 calls, Llama 3.2 3B Q4_0 (our recipe), date pinned, cache off, cooling <= 35.1 C and >= 10 min (`bench/nd_queue.sh`).
**Measure.** Per arm and setting, prompts (of 20) whose calls give more than one token record; the first 2 rows of an arm set aside (as M9-S113). Text-level count reported beside.
**Reading per setting (scorer `bench/nd_s229.py`):** 1 **"the race persists at this setting"**: D varies on >= 3 of 20 in both D arms and C on <= 1 in both C arms; 2 **"this setting hides it"**: D <= 1 in both D arms; 3 **"the fix does not hold"**: C > 1 in a C arm (checked first); 4 **"other"**.
**Validity (any failure = "no reading: invalid", all settings):** each arm >= 95 % of 300 calls answered; D lane logs show 4 threads; C lane logs show the 'nd hmxcap: HMX matmuls use 1' line.
**Code.** `bench/nd_probs.py` gains a per-request `sampling` dict (only temperature, seed, top_k, top_p, min_p; unknown keys stop; requests without it unchanged), test `test_per_request_sampling_overrides_only_that_request` (mutation: override removed -> fails). Scorer tests `tests/test_nd_s229.py` (5 pass; mutation MIN_VARY 3 -> 6 caught by test_race_persists). Driver `results/nd/run_m9_s229.sh` (mechanics of run_m9_s113.sh; waits for M9-S227r and the M9-S228 chain; no arm starts after 2026-12-02 22:00).
**Order.** After M9-S227r on the SM8650 (~11:00); about 1 h 45 min.
**Our guess.** L and U: "the race persists"; H: "the race persists" (a high temperature does not remove the differing logits; seeded sampling turns the same logits into the same token). Fix A holds in all three.
**Claim this supports, stated now.** For each setting read "persists": the race persists under sampling at that temperature / without truncation on the 8 Gen 3, and Fix A removes it; the abstract's "model hyperparameters" may then be worded as "decoding hyperparameters (temperature, truncation)" plus the settings already in the paper. **Limits:** one chip, one model, one seed, the agent grammar constrains the replies, two passes per arm type.

**M9-S228 C1 result (S, 2026-12-02 02:55 laptop clock; `bench.nd_s209 read results/nd/m9_s228_master-b03e5e9c4_sm8650 29`, run 01:43-02:48): valid; registered reading "persists" = "the barrier is necessary in ggml-hexagon 2.0".** D (4 HVX threads) bit-identical share 0.9444 / 0.9417, both under the registered 0.95; N1 1.000 / 1.000 (repeats); 100 / 100 answered per arm; lanes as registered (hvx 4 / 1, all layers, HTP0 1911.9 MiB). **Reported beside, not a reading:** the margin to the 0.95 line is small (0.006 and 0.008); one prompt varied per D pass (prompt 10 in D_a, prompt 3 in D_b, a different prompt each pass), against 20 / 20 prompts and shares 0.0019 / 0.000 on e0f884d40's parent f8b7ed525 (M9-S221 B0) and 1.000 / 1.000 on e0f884d40 itself (B1). So removing the barrier brings the variation back, but far below the pre-fix level; the rest of the removal lies elsewhere in e0f884d40. Not combined with C3 yet (joint reading after C3).

## Amendment M9-S230 (S, SM8650): (A) run-to-run change of the default under sustained use, next to M9-S226's quantization share; (B) M9-S226's Llama quantization share with the template date pinned (fixed 2026-12-02 03:13 laptop clock, BEFORE any S230 call; Shubham 2 Dec: "dont let board be idle keep running, take wise decisions")
**Why (A).** The paper's §4.5 says M9-S226 measured the race in "the mildest case": two short runs from a cool chip, where in four of five models the default repeated itself and differed only from the one-thread answer. (A) measures what the same Q4_0 files do when run back to back on a warming chip, the paper's normal-use condition, and asks how often the **same file changes its own answer** (pure run-to-run), next to how often quantization changes it.
**Why (B).** M9-S226 did not set ND_DATE_STRING (its rows carry no date_string). The Llama 3.2 template writes the server's date into every prompt, the board clock resets on reboot, and changing only that line changed about one reply in five (paper §3). M9-S226's SM8650 runs spanned many hours and two board restarts, so its Llama Q4_0-vs-reference shares (llama1b 72 / 80 vs F16, llama3b 77 / 80 vs Q8_0, text) may include date effects. Not verified either way; Qwen and Gemma templates do not insert the date.
**Design (A).** Pinned 99b95488c, default threads (4 HVX), temperature 0, **date pinned ("26 Jul 2024")**, cache off. Per model (Q4_0 files of M9-S226: llama3b, qwen3, llama1b, gemma1b, qwen05, in that order): cool start <= 35.1 C, one fresh server, the 80 prompts of nd_s226_requests.json (2fd3e514…) x 4 reps back to back (320 calls, no cooling inside). Chip temperature before and after logged.
**Measure (A).** R_hot = prompts (of those with >= 2 answered calls) whose answers are not all equal, at the text and top levels (`bench.nd_s226.answer`); Wilson 95 %.
**Reading (A), per model and level (M9-S226's rule):** "the race changes more answers" if R_hot's interval lies wholly above M9-S226's Q (Q4_0 vs reference, from `results/nd/m9_s226_sm8650/reading.json`); "quantization changes more answers" if Q's lies wholly above R_hot's; "comparable" otherwise. Validity: >= 95 % of 320 answered; lane log 4 HVX threads and every layer on the NPU.
**Design (B).** After (A): N1 (`GGML_HEXAGON_NHVX=1`), date pinned, 80 prompts x 2 reps, cool start, for llama1b Q4_0 and F16, llama3b Q4_0 and Q8_0 (files on the board, sha256 checked by bench.board). **Reading (B), per model and level:** "S226's share holds with the date pinned" if Q_pinned (prompts whose N1 modal answer differs between Q4_0 and the reference) lies inside M9-S226's Wilson interval for that pair; else "S226's share differs with the date pinned"; fewer than 76 prompts answered in both = no reading. If (B) reads "differs", §4.5 and Figure 6 use the date-pinned Llama shares and say why.
**Code.** Scorer `bench/nd_s230.py` (tests `tests/test_nd_s230.py`, 6 pass; mutations caught: change counted as > 2 answers instead of > 1 (test_two_distinct_answers_count_as_change); part B counting equal instead of differing (test_part_b_holds_and_differs)). Driver `results/nd/run_m9_s230.sh` (waits for M9-S229, M9-S227r and the M9-S228 chain; pushes and deletes nothing).
**Order and time.** After M9-S229 (~11:30): (A) ~1 h 15 min, (B) ~45 min; end ~14:00 on 2 Dec.
**Our guess.** (A): R_hot above S226's two-rep race share for the Llama models, still below Q at the text level for most models; top level comparable. (B): holds (the reference and Q4_0 arms of a model ran within the same hours).
**Limits.** One chip; four reps; the 80 prompts are short-answer agent prompts with a grammar; "hot" is set by back-to-back calls, not controlled.

**M9-S228 C3 result and joint reading (S, 2026-12-02 04:10 laptop clock; `bench.nd_s209 read results/nd/m9_s228_pin-cebf5f870_sm8650 29`, run 02:48-04:03): C3 valid, "persists" = "the barrier alone does not"; joint (C1 persists, C3 persists) = "necessary but not sufficient".** C3 (99b95488c plus only the hmx-queue syncht): D share 0.000 / 0.0037, 20 / 20 prompts varying in both passes (as the pinned build without it); N1 1.000 / 1.000; 100 / 100 answered per arm; lanes 4 / 1 HVX, all layers, HTP0 1911.9 MiB. Together with C1 (1 / 20 prompts per pass without the barrier in ggml-hexagon 2.0): the barrier after the HMX job is needed for ggml-hexagon 2.0 to repeat fully, but on the pinned build it changes nothing on its own; most of the removal lies in e0f884d40's other changes (not tested separately; they cannot be swapped alone). Guess (both persist) matched.

**M9-S227r result (S, 2026-12-02 13:58 laptop clock; run 2026-12-02 04:06-08:23, `bench/nd_s227.py` on `results/nd/m9_s227r_sm8650`): valid (no invalid arm, no watchdog stop, no thermal pause taken: hottest arm 73.6 C).** R4 "the default varies" (D_a 12, D_b 16 of 20 prompts). R1: G1 "partial" (switch at check 2 / 8, changed calls before 1 / 31, varying after 0 / 0), G3 "partial" (4 / 3, 7 / 2, 0 / 0). R2 "3 canaries do not help" (G3 later than G1 in pass a). R3 "no false alarms in 30 checks". R5 "one process holds" (F: 1 prompt varying). **Paper, by the registered rule ("partial" -> fill):** Table 6b gains the two LiteRT rows; §7.3's pending sentence replaced with these numbers, worded "partial", N = 8, the invalid first run named.

**M9-S229 result (S, 2026-12-02 13:58 laptop clock; run 02:48-10:01, `bench/nd_s229.py`): valid; L, H and U all read "the race persists at this setting".** D varied on 20 / 20 prompts in both D arms at every setting (text-level 11 / 12, 15 / 10, 8 / 8), Fix A (C) 0 / 20 in both C arms at every setting. Guess held. **Paper:** the abstract's "model hyperparameters" may be worded per the registered claim; abstract text is Shubham's, so the wording is proposed to him, not applied.

**M9-S230 part A result (S, 2026-12-02 13:58 laptop clock; `bench.nd_s230 read`): valid for all five models.** Run-to-run share of the same Q4_0 file, 4 reps back to back (text / top): llama3b 23 / 1 of 80; qwen3, llama1b, gemma1b, qwen05 0 / 0. Quantization (S226) text 21-80 / 80. Readings: text "quantization changes more answers" in all five; top "comparable" for llama3b, qwen3, llama1b, "quantization changes more answers" for gemma1b, qwen05. Reported beside: the chip stayed cool-to-warm (qwen05 ended at 45.3 C), so "back to back" here was not hot. **Part B:** stopped at 11:20 because Llama-3.2-1B-Instruct-F16.gguf (and Llama-3.2-3B-Instruct-Q8_0-pure.gguf, not yet reached) were no longer on the board (sha check refused, nothing ran). Both files pushed again from the laptop copies (sha256 equal to bench.board CANDIDATES) and the same driver resumed at 13:58; design unchanged, finished arms skipped by the driver.

**M9-S230 part B result (S, 2026-12-02 14:54 laptop clock; run 13:57-14:52 after the two files were pushed again, `bench.nd_s230 read`): valid (80 / 80 prompts in both arms of each pair).** Q_pinned (text / top): llama1b vs F16 77 / 0 of 80 (S226: 72 / 0); llama3b vs Q8_0 76 / 5 (S226: 77 / 3). Readings: llama1b text "S226's share differs with the date pinned" (77 outside S226's interval 81.5-94.9 %), top "holds"; llama3b text and top "holds". Guess ("holds") was wrong for llama1b text. **Paper, by the registered rule (any "differs" -> date-pinned Llama shares, say why):** Figure 6 and Appendix Table (app:quanttab) use the date-pinned quantization counts for both Llama models (`fig_quant_s226.py` reads S230 part B for llama1b / llama3b quant only; thread / rerun / race stay S226's); §4.5 says why in one sentence; "72 to 80" -> "74 to 80". Re-derivation: the figure script's counts (76, 5, 77, 0) equal the scorer's (separate code path, `bench/nd_s230.py` part_b).

## Amendment M9-S231 (S, SM8650): M9-S226's Llama race shares with the template date pinned (fixed 2026-12-02 14:56 laptop clock, BEFORE any S231 call; Shubham: "dont let board be idle keep running, take wise decisions")
**Why.** M9-S230 part B found that M9-S226's unpinned template date moved one Llama quantization share outside its interval (llama1b text 72 -> 77 of 80), so the paper now uses date-pinned Llama quantization shares. Figure 6's and Appendix Table app:quanttab's Llama **race** counts (4-bit race; 8-bit and 16-bit race columns) still come from M9-S226's unpinned arms. S231 re-measures exactly those.
**Design: M9-S226's, unchanged** (driver `results/nd/run_m9_s231.sh` = `run_m9_s226.sh` with three changes shown by `diff`: ND_DATE_STRING="26 Jul 2024", ND_SAMPLING unset, output folder `results/nd/m9_s231_sm8650`; same request file 2fd3e514…, pinned 99b95488c, arms N1 (GGML_HEXAGON_NHVX=1) then D (default), 2 reps x 80 prompts, cooling via `bench/nd_queue.sh`, files sha-checked by bench.board). Combos, in this order: llama1b Q4_0, F16, Q8_0; llama3b Q4_0, Q8_0 (3B F16 excluded: it took the board down twice, M9-S226). Llama-3.2-1B-Instruct-Q8_0-pure.gguf is pushed first and its board sha256 compared with CANDIDATES (9ae56e1d…).
**Reading (scorer `bench/nd_s231.py`, race = `bench.nd_s226.combo`'s, unchanged), per combo and level:** "S226's race share holds with the date pinned" if the pinned race share lies inside M9-S226's Wilson interval for that combo; else "differs"; M9-S226's validity rule failing = "no reading: invalid". Tests `tests/test_nd_s231.py` (4 pass; mutations caught: upper interval bound dropped -> test_differs fails; validity ignored -> test_invalid fails).
**What the paper does (fixed now).** If any combo reads "differs" at either level: Figure 6, §4.5's race numbers and app:quanttab's Llama race columns use the S231 counts for both Llama models, with one clause saying why (as for S230). If all hold: no change to any number; the appendix may add one clause that a date-pinned re-run gave race shares inside M9-S226's intervals. No other model is touched (Qwen and Gemma templates insert no date).
**Our guess.** Holds for all (the race comes from the backend, not the prompt's date line); the 3B Q4_0 rerun share may move most because it is the only model whose two default runs disagreed in S226.
**Order and time.** Starts now (SM8650 idle since M9-S230 ended at 14:52); 10 arms, ~2.5-3 h.

### M9-S231 result, partial (laptop clock 16:28-16:35, 2026-12-02)
Llama 1B: all three formats done (N1 + D, 160 rows each, valid). Llama 3B: Q4_0 N1 done (160 rows); the D arm's server **failed to start** at 16:28 after the cooling wait saw the CPU climb from 48 to 95.3 °C and fall back (nothing of ours was running then); the driver stopped (rc=1) and the SM8650 then dropped off USB (not listed by `adb devices` or macOS). 3B Q4_0 D and 3B Q8_0 are not run.

| combo | level | race, date pinned (S231) | race, M9-S226 [Wilson 95 %] | reading |
|---|---|---|---|---|
| llama1b Q4_0 | text / json | 7 / 80 | 12 / 80 [8.8-24.4 %] | differs |
| llama1b Q4_0 | top | 0 / 80 | 0 / 80 | holds |
| llama1b Q8_0 | text / json | 4 / 80 | 13 / 80 [9.8-25.8 %] | differs |
| llama1b Q8_0 | top | 0 / 80 | 0 / 80 | holds |
| llama1b F16 | all | 0 / 80 | 0 / 80 | holds |
| llama3b Q4_0, Q8_0 | — | — | — | no reading: not run |

**Rule fired** ("differs" for a combo). Per the amendment, Figure 6, §4.5 and app:quanttab will use S231 race counts for **both** Llama models; the paper edit is held until the 3B arms finish so the figure is never half-switched. The pinned shares are lower, not higher: with the date unpinned, part of M9-S226's 1B race share was not the race. Why (e.g. arms on different calendar days) is **not tested** and not claimed.
**Resume:** when the board is back, re-run `results/nd/run_m9_s231.sh` (it skips finished arms; 3B Q4_0 D, then 3B Q8_0 N1 + D, ~1 h).

**M9-S226b run note 8 (S, 2026-12-02 18:45 laptop clock, BEFORE any batch-2 call; Shubham: "the board is in, 8750, run tests queued").** The SM8750 (1d9c8f40, SM8750P) is on S's laptop; 7.9 GB free on /data; package prints commit 99b95488c; no model process on the board. **Batch 2 is run by S** with the registered driver `run_m9_s226.sh sm8750`, unchanged, combos in this order: qwen05 Q8_0, F16; gemma1b Q8_0, F16; qwen3 Q8_0; llama1b Q8_0, F16; llama3b Q8_0. **Not run:** llama3b F16 (took the SM8650 down twice, S226 note 9) and qwen3 F16 (did not fit the SM8650 NPU; qwen3's registered reference is Q8_0, so no reading depends on it); both are 4-6 GB loads not tried unattended. **Files:** S pushes its own copies (laptop `~/fieldmind-build/gguf/s226/` and the pendrive), each sha256-checked on the board against bench.board.CANDIDATES before any call, in three groups that fit the free space; after a group's combos finish, **only the files S pushed in this batch are removed** (the source copy is sha-checked first); no file of G's on the board is touched. Script `results/nd/chain_s226b_sm8750.sh`. **Known confound, recorded now:** Llama templates insert the server date; batch 1 ran on 1 Dec and batch 2 runs on 2-3 Dec (board clock), so the Llama Q (Q4_0 vs reference) on the SM8750 compares prompts with different date lines (as found in M9-S230 part B). The registered driver is kept unchanged (it does not pin the date); the Llama Q on the SM8750 is reported with this flag and not used in the paper without a date-pinned re-run. Race (N1 vs D of the same combo) is unaffected unless an arm crosses midnight; arm times are in m9.log. **After batch 2: M9-S227b** with its committed driver (run by S on this laptop; it checks its own file shas). **M9-S224r is not continued here:** its 77 A2_new blocks are on G's Mac and not in the repo, so a run from this laptop would restart the arm; left to G.

**M9-S226b run note 9 and M9-S227b note 3 (S, 2026-12-02 19:09 laptop clock, BEFORE any S227b call; Shubham: "make the first priority to check and fix nd guard to incorporate litert and genie also").** Order on the SM8750 changed: **M9-S227b now runs before the rest of M9-S226b batch 2.** Batch 2 is paused at the next arm boundary (the driver has logged "<arm> done" and is only cooling; no server runs), by `results/nd/switch_to_s227b.sh`, which then runs S227b's committed driver unchanged and afterwards resumes batch 2 with the same chain (finished arms are skipped by the registered driver; files the chain pushed earlier are recognised from rotate.log and removed as planned). No arm is cut, no row is dropped or scored differently; the gap between batch-2 arms is recorded in m9.log. S227b's design, readings and validity are unchanged from notes 1-2.

**NDGuard on Genie / LiteRT: why late, and P8 (S, 2026-12-02 19:17 laptop clock; exploratory analysis of stored rows, not a registered reading; Shubham: "make the first priority to check and fix nd guard to incorporate litert and genie").** M9-S227r's canary in front of LiteRT switched at check 2 / 8 (one canary) and 4 / 3 (three). **Cause checked two ways on the stored rows:** (1) every canary call that differed from the one-process reference (R arms' modal reply) also made its pair differ; no pair had both calls changed alike, so pair comparison hid nothing; (2) from the unguarded arms only (D_a + D_b, both processes: 62 / 800 calls changed, 7.7 %; canary prompts 8: 4 / 40, 11: 1 / 40, 19: 7 / 40), the predicted first switch is at check 5.3 (one canary, P(fire) 0.19 per check) and 2.1 (three, 0.48); observed means 5.0 and 3.5. So the canary is late because LiteRT changes few calls, not because of a defect; catching an 8 % rate on 90 % of checks would need about 29 canary calls per check. **Change built (tools/ndguard P8, commit 6f9bcd90, 78 tests, 7 mutations caught):** on runtimes whose trigger is known, the guard watches the trigger itself (processes of the shell's uid holding /dev/fastrpc-cdsp; chip >= 85 C) and applies the runtime's remedy at once (LiteRT: stop the other NPU process; Genie: serialize calls; heat: cool down, not validated); the canary stays as the net. llama.cpp behaviour unchanged (no triggers by default; registered event keys kept). **Not validated on a board**; a registered run is needed before the paper says it works. The /proc scan was not run during S227b's counted arms (it would add unregistered load).

## Amendment M9-S231b (S, SM8750): M9-S231 on the 8 Elite (fixed 2026-12-02 19:29 laptop clock, BEFORE any S231b call; Shubham: "we dont have 8650 anymore can you run it on 8750")
**Why.** The SM8650 is no longer available, so M9-S231's Llama 3B arms cannot be finished on the 8 Gen 3. A run on the 8 Elite cannot stand in for the 8 Gen 3's 3B row (the race differs by chip), but it removes the date confound from the 8 Elite's own Llama numbers (S226b run note 8: batch 1 and batch 2 on different days, date not pinned).
**Design: M9-S231's, unchanged**, with board argument sm8750: `zsh results/nd/run_m9_s231.sh sm8750 llama1b__Q4_0 llama1b__F16 llama1b__Q8_0 llama3b__Q4_0 llama3b__Q8_0` (ND_DATE_STRING="26 Jul 2024", ND_SAMPLING unset, pinned 99b95488c, N1 then D, 2 reps x 80 prompts, cool <= 42.0 C, folder `results/nd/m9_s231_sm8750`). Files pushed by S and sha-checked against CANDIDATES before any call, removed afterwards (only S's own copies).
**Reading:** `bench.nd_s231 read results/nd/m9_s231_sm8750 results/nd/m9_s226_sm8750`: for llama1b / llama3b Q4_0, "holds" / "differs" against S226b batch 1's race interval, as M9-S231; Q8_0 / F16 have no unpinned 8 Elite run, so their pinned race and the pinned Q (Q4_0 vs reference, same date) are reported without a comparison. **S226b batch 2's Llama combos (1B Q8_0, F16; 3B Q8_0, unpinned) are not run;** S231b's pinned arms replace them (the unpinned ones would carry the confound). Batch 2's other combos run as registered.
**Paper (decided now).** S231b is 8 Elite data; it changes no 8 Gen 3 number. **8 Gen 3, M9-S231's rule:** it fired on Llama 1B ("differs"), and its 3B arms can no longer run. Decision (the option that changes less while not keeping a number the rule found inflated): Figure 6, §4.5 and app:quanttab take S231's **1B** race counts; the **3B** race stays M9-S226's with one clause that it was not re-run with the date fixed (board no longer available). Recorded as a deviation from the rule's "both Llama models".
**Order on the SM8750:** M9-S227b (running) → M9-S232 if registered by then → rest of S226b batch 2 group 1 (gemma1b) → S231b → S226b qwen3 Q8_0. ~4-5 h* for S231b.

**M9-S227b result (S, 2026-12-02 23:37 laptop clock; run 2026-12-02 19:09-22:20, `bench/nd_s227b.py` on `results/nd/m9_s227b_sm8750`): NO READING, invalid by V1.** All nine arms finished (no USB failure, no watchdog stop; hottest gate reading 79.9 C in every two-process arm). V1 fails: the reference arms (one Genie process, calls one after another; R_a 19:12, R_b 22:20) gave 2 texts for prompt D1400_s1. Of the 12 reference calls, 11 agree; R_b block 1 (start CPU 65.3 C, the hottest of the four D1400_s1 reference calls: 54.9, 59.9, 41.5, 65.3) diverges at character 666 of 1,013 (a nested \\item list closes differently, 1,073 characters). The other five prompts give one text each. **By the registered rule, S227b gives no R1-R5 and the paper may not use it for "NDGuard works in front of Genie".**
**Exploratory only (post hoc, not a reading; reference = the majority text of the 12 reference calls per prompt, a choice made after seeing the data):** unguarded two-process arms D_a / D_b changed 119 of 120 calls each (all 6 prompts); every guard arm switched at its first check (G1_a, G3_a, G3_b, G1_b), after which 1 / 0 / 2 / 1 of 120 calls changed; the one-process arm F changed 2 of 60 (2 prompts) and logged 1 canary false alarm, G3_b 1. So after the switch, Genie changes at about the rate of one process running alone, which is not zero on this board when hot. This is the "Genie heat-only change" exception of new finding 1 in `submission_readiness_2026-12-02.md`, now seen inside one registered run: one process, one call at a time, still changed 1 of 12 reference calls and 2 of 60 F calls. **Not used in the paper without a decision** (options: report S227b as invalid and drop the Genie clause; or register a rerun now, before any call, whose reference is fixed before the guard arms and whose V1 tolerates the measured one-process rate; that would be a new design, not S227b).

**M9-S231b incident (S, 2026-12-02 23:37 laptop clock).** The SM8750 dropped off USB during llama1b__F16 D (default threads): rows 0-141 ok, row 142 "Remote end closed connection without response" (about 23:15), rows 143-159 "Connection refused"; the arm logged chip "None". `adb devices` is empty at 2026-12-02 23:37. llama1b__Q4_0 N1 / D and llama1b__F16 N1 finished (160 rows each, all ok). llama1b__F16 D is incomplete (142 of 160 ok) and llama1b__Q8_0 and llama3b__Q8_0 did not start. By S231's validity rule the F16 D arm is set aside and rerun from zero when the board is back; nothing is read from it. Same pattern as the two SM8650 losses on F16 / large loads at default threads (S226 note 9): recorded, cause not tested.

**M9-S231b run note (resume) (S, 2026-12-02 23:59 laptop clock, BEFORE any further S231b call).** The SM8750 came back on USB at about 23:57 without a reboot (up 5 h 16 min). At 23:57-23:58 both waiting drivers stopped on "start failed": S231b on llama1b__Q8_0 N1, and the chain's S226b on qwen3__Q8_0, because the old F16 lane (llama-server, port 8080, model file already removed) was still running, hung. The chain then removed the files it had pushed (Llama 1B Q8_0 / F16, Qwen3 Q8_0; source sha ok). S stopped the hung lane (our own process). **The incomplete llama1b__F16 D arm is set aside** (files renamed `D_setaside_usb.*`, all 160 rows kept, nothing read from them) because the driver skips an arm with 160 rows. Resume script `results/nd/chain_s231b_resume_sm8750.sh` (the chain's own on / off / run functions, unchanged; the S231 and S226 drivers unchanged). Order: llama1b Q8_0; llama3b Q4_0 + Q8_0; **llama1b F16 last** (its D arm is the one that lost the board; N1 is done and skipped); then S226b qwen3 Q8_0. If the board is lost again, that arm is recorded as failed again and not retried unattended. M9-S232 still runs first if registered by then.

## Amendment M9-S234 (S, SM8750): is the default's steady difference from the one-thread answer deterministic, or fixed per session? (fixed 2026-12-03 01:39 laptop clock, BEFORE any S234 call; Shubham: "contine the runs")
**Why (post hoc observation that motivates it, stated as such).** M9-S226's race share counts a prompt when the default (D) answers differ from each other **or from the one-thread (N1) answer**. In most S226 / S231 combos on both chips the two D passes agree with each other on every prompt yet differ from N1 (e.g. SM8750 Qwen2.5 0.5B Q8_0: 24 prompts, D passes differing 0; Qwen2.5 0.5B F16 and Llama 1B F16: **80 of 80**, D passes differing 0; SM8650 Qwen2.5 0.5B Q8_0: 28, 0). The two passes are independent recomputations (passes over all 80 prompts, cache_prompt false). §4.5 already says these are "a slightly different computation", but Figure 6 labels the whole share "the race". Two explanations: (a) **deterministic**: the HVX thread count changes the arithmetic, the same every time; (b) **session-fixed**: the race outcome is set once per server session. A fresh session separates them.
**Expected direction, stated now:** (a) deterministic, for all five combos (thread count changes the reduction split).
**Design.** M9-S231's driver (itself M9-S226's) unchanged except a fresh folder `results/nd/m9_s234_sm8750` and ND_DATE_STRING "26 Jul 2024" for Llama combos only, as in their old sessions (Qwen sessions were unpinned; the Qwen template has no date line). Same request file (2fd3e514642b1f22), build 99b95488c, arms N1 then D, 2 passes x 80 prompts, cooling <= 42.0 C. Combos and the OLD session each is compared with: qwen05__Q8_0, qwen05__Q4_0, qwen05__F16 (M9-S226 SM8750, 1-2 Dec); llama1b__Q4_0, llama1b__F16 (M9-S231b, 2-3 Dec). Order: Q8_0, Q4_0, llama Q4_0, then the two F16 (llama1b F16 D lost the board once, last).
**Reading** (`bench/nd_s234.py` 07b73eb2…, text level): P = prompts whose OLD D answers agree with each other but differ from the OLD N1 modal answer; same_D = prompts in P whose NEW D answers all equal the OLD D answer. share >= 0.9 "deterministic"; <= 0.5 "session-fixed"; else "mixed"; |P| < 5 "too few prompts"; NEW arm answered < 95 % or NEW N1 repeating < 95 % "invalid". same_N1 and cross_D (all prompts whose NEW D modal differs from OLD D modal) reported beside. Tests `tests/test_nd_s234.py` 8 pass; mutations caught: all->any in same_D (test_one_new_rep_differing_does_not_count_as_same), MIN_P 5->3 (test_too_few_prompts), dropping the differs-from-N1 condition (test_prompts_where_old_default_varied_or_matched_n1_are_excluded), dropping N1-repeat validity (test_new_one_thread_not_repeating_is_invalid). Sanity: an old session compared with itself gives P = 80 / 24 / 12 / 80, equal to a separate hand count of "N1 pass 0 vs D pass 0 differ" minus D-pass variation.
**Claim this supports, stated now.** "Deterministic": on the 8 Elite, the default's steady difference from the one-thread answer is a fixed property of the thread setting (a configuration difference like the weight format), not run-to-run change; Figure 6 / §4.5's wording can then say the bars count "answers that differ from the one-thread computation", of which only the prompts whose default runs disagree are run-to-run change. 8 Elite only; it changes no 8 Gen 3 number (the SM8650 is gone). "Session-fixed": the race can set an answer for a whole server session, which is a stronger form of the race than §4.5 states. Paper text only with Shubham's yes.
**Driver** `results/nd/run_m9_s234.sh` c78462a2…, **chain** `results/nd/chain_s234_sm8750.sh` a503ba89… (pushes S's own Qwen2.5 0.5B Q8_0 / F16 and Llama 1B F16, sha-checked; removes only those). Starts after the S231b resume chain (qwen3 Q8_0) ends. About 1 h 30 min.

**M9-S231b result (S, 2026-12-03 01:39 laptop clock; run 2 Dec 22:40 - 3 Dec 01:23 with the USB-loss resume; `bench.nd_s231 read results/nd/m9_s231_sm8750 results/nd/m9_s226_sm8750`).** All ten arms valid (answered >= 157 of 160; the 5 unanswered calls are HTTP 500s in D arms: llama1b Q4_0 3, llama3b Q4_0 1, llama3b Q8_0 1). Text-level race share, pinned date: **llama1b Q4_0 11 / 80 (0.14, CI 0.08-0.23) against S226b batch 1's 19 / 80 (0.16-0.34): "differs"** (top level 0 vs 1: differs, by the CI rule); **llama3b Q4_0 19 / 80 against 20 / 80: "holds"** (top 1 vs 1). Q8_0 / F16 have no unpinned SM8750 session, so, as registered, no comparison: llama1b Q8_0 5 / 80, llama1b F16 **80 / 80**, llama3b Q8_0 20 / 80 (top: 0, 79, 2). The reader prints "holds" for those three against an empty S226 folder (n = 0, interval 0-1); those strings are not readings and are not used. **Same direction as on the 8 Gen 3:** pinning the date lowers the Llama 1B race share (8 Gen 3: M9-S231 "differs"), the 3B is unchanged. **Llama 1B F16 80 / 80 is not run-to-run change:** both D passes agree on all 80 prompts and both N1 passes agree; D differs from N1 on all 80 (post hoc, see M9-S234). The 8 Elite numbers change no 8 Gen 3 figure.

**M9-S226b result (S, 2026-12-03 01:44 laptop clock; batch 1 on 1 Dec, batch 2 on 2-3 Dec, `bench.nd_s226 read results/nd/m9_s226_sm8750`).** All ten combos valid. Registered reading per model (R = Q4_0 race share, Q = quant share against F16, else Q8_0): **Gemma 1B: quantization changes more answers** at text, json and top (Q 22 / 80 vs R 3; top 11 vs 1); **Qwen2.5 0.5B: quantization changes more answers** at all three levels (Q 80 vs R 12; top 65 vs 5); **Qwen3 1.7B: quantization changes more** at text / json (Q against Q8_0 77 vs R 26), **comparable** at top (0 vs 1); Llama 1B / 3B: no reading (only Q4_0 unpinned on the 8 Elite; the pinned Q8_0 / F16 are in M9-S231b). **Same verdict as the 8 Gen 3 (Finding 5): the format changes the wording more, and neither often changes the top diagnosis**, except Qwen2.5 0.5B, whose top choice is again position-driven (65 of 80 between formats). Race counts (text) for 8-bit / 16-bit: Gemma 4 / 0, Qwen2.5 0.5B 24 / **80**, Qwen3 Q8_0 20. Qwen2.5 0.5B F16's 80 (top 70) is, like Llama 1B F16 in S231b, a steady N1-vs-D difference with no D-pass variation (M9-S234 tests whether it is deterministic). 8 Elite data; it changes no 8 Gen 3 number.

## Amendment M9-S227c (S, SM8750): M9-S227b again with the reference rule fixed, and M9-S232 on Genie (P8's trigger alone) in the same run (fixed 2026-12-03 02:48 laptop clock, BEFORE any S227c call; Shubham 3 Dec: "S227c + S232 on Genie: yes")
**Why.** M9-S227b gave no reading: V1 required all 4 one-process reference calls per prompt to agree, and 1 of 12 (started at 65.3 C) changed; Genie on this board changes about that often even one call at a time. And P8 (ndguard commit 6f9bcd90: watch the trigger itself, here a second process holding /dev/fastrpc-cdsp) has never run on a board. **M9-S232 is narrowed to Genie on the SM8750** and folded in here: P8's LiteRT path needs the SM8650 (gone); on the SM8750 LiteRT heats to 105 C within ~90 s and its newest stack changed 5 of 1,196 calls, so a guard there has almost nothing to catch. P8 on LiteRT stays tested off-board only, and the paper says so.
**Design = M9-S227b's** (runner `bench.nd_s227b_run.Arm`, calls, <= 80 C gate, pairing, 6 prompts `nd_genie_distinct_1400_r.json` 7e77906c…, 10 blocks, canary code `core.Policy`, remedy = one call at a time, board-file sha checks, cool start <= 42.0 C and >= 10 min, USB rule) with these changes, all fixed now:
1. **V1 (changed):** per prompt, the reference is the text given by **at least 3 of its 4** reference calls (R_a + R_b, process 1, one at a time); a prompt without one makes the run invalid. Reported beside: reference calls off the reference.
2. **Arms:** R_a D_a G1_a **W_a** F **W_b** G1_b D_b R_b. G3 is dropped (M9-S227b note 2 already accepted that S227b could not inform R2, and G3 cost about 1 h).
3. **W arms (M9-S232):** two overlapping processes, **no canary**; before each block P8's `WatchedSharing` (background thread, `npu_clients` every 2 s over adb, max 1 client) is read; when it fires, `SerializeCalls` is applied: the rest of the arm runs one call at a time (both processes, as the G arms after a switch). Its event logs the reason (pids seen). Rows as a G arm without canary / load files.
4. **F arm:** as M9-S227b plus the same watcher, logged only; each check where it fires with one process = a **trigger false alarm**.
5. **V6 probe**, once before any arm: with the board idle the watcher must count 0 NPU processes, at least 1 during one Genie call (prompt 1, not counted), and 0 after; else the driver stops before any arm.
**Readings** (`bench/nd_s227c.py` 4a40e1c3…; thresholds = M9-S227's r1 / r4, unchanged): **R1_G1** = r1(G1_a, G1_b) (canary in front of Genie: "works" = switch by check 2 and at most 1 prompt varying after, both runs); **R1_W** = r1(W_a, W_b) (P8's trigger alone, same thresholds); R3 canary false alarms in F; **R3W** trigger false alarms in F; R4 = r4(D_a, D_b); R5 F holds if <= 1 prompt varies. Invalid: V1 above; an arm not finished or with wrong row counts; V4 10 events in G / F / W; V5 code commit; V6 probe.
**Expected, stated now:** R4 "the default varies" (S227b: 119 of 120 per D arm); **R1_G1 "works"** (S227b switched at check 1 in all guard arms); **R1_W "works" with the switch at check 2 in both runs**, because the watcher cannot fire before the first overlapping block has run (check 1 sees no calls); R3W none; R5 may read "leaks" (S227b's F: 2 of 60 calls changed, 2 prompts, post hoc). **Risk stated now:** after a switch Genie still changes about 1-2 of 120 calls when hot (S227b post hoc); if 2 or more prompts vary after a switch in one run, r1 reads "partial" by its unchanged thresholds.
**Claim this supports, stated now.** R1_G1 "works": §7.3 may say NDGuard's unchanged decision code, with "one call at a time" as the remedy, switched by the 2nd check in front of Genie on the 8 Elite and stopped the changes (B6). R1_W "works": the P8 trigger mode was validated on a board for Genie (B7), with its limits: it sees only processes of the shell's uid, it can fire only after sharing has happened, and its LiteRT path is not board-tested. Any other reading is reported as such. No claim for other models, chips or Genie versions.
**Code:** runner `bench/nd_s227c_run.py` 539f7a45…, scorer above, tests `tests/test_nd_s227c.py` (10 pass; with S227b's tests and ndguard's 78: 108 pass). Mutations caught (8 of 8 that change behaviour): REF_MIN 3->2 (test_two_changed_reference_calls_of_one_prompt_make_it_invalid), 3->4 (test_one_changed_reference_call_of_four_is_tolerated), W ignores its trigger (test_w_arm_switches_at_check_2…, test_end_to_end…), F without watcher and F not counting trigger false alarms (test_f_arm_counts_a_firing_watcher…), probe ignoring the idle count (test_probe_reads_ok_only…), V6 dropped (test_missing_or_failed_probe_is_invalid), R1_W reading the G1 arms (test_trigger_that_never_fires_reads_does_not_work). One mutation (F acts on the trigger) is equivalent: F never overlaps, so it cannot switch. Driver `results/nd/run_m9_s227c.sh` 4de741d4… (= S227b's, diff: folder, arms, code list, this amendment's check, probe step, reader). **Order:** after M9-S234 ends (~03:00); about 3 h.

**M9-S234 result (S, 2026-12-03 02:58 laptop clock; run 3 Dec 01:43-02:58, `bench.nd_s234 read`).** All ten arms valid (every call answered; new N1 repeats on 100 % of prompts). **Deterministic for 4 of 5 combos, as expected:** qwen05 Q8_0 24 of 24, qwen05 Q4_0 12 of 12, qwen05 F16 80 of 80, llama1b F16 80 of 80 prompts whose old default differed steadily from N1 gave the same default answer in the fresh session (share 1.0); **llama1b Q4_0 "mixed"** (4 of 6; cross_D 1 of 80). **Re-derived by a route the scorer does not use** (every row of the new file against the same (id, pass) row of the old file, all 80 prompts): N1 160 / 160 identical in all five combos; D 160 / 160 identical for qwen05 Q8_0, Q4_0, F16 and llama1b F16, and 151 / 160 for llama1b Q4_0. Equal in direction and count (the scorer's 2 of 6 non-repeating llama1b Q4_0 prompts lie among the 9 changed rows).
**What it means (8 Elite).** For these combos the default's difference from the one-thread answer is a fixed property of the thread setting, repeated exactly across server sessions: a different computation, not run-to-run change. Qwen2.5 0.5B showed no run-to-run change at all in these short cool runs (every default row identical across two sessions, all three formats), yet M9-S226b counts it 12 / 24 / 80 "race" prompts. Llama 1B Q4_0 is the only combo here with both parts: steady prompts that repeat, and run-to-run change (9 of 160 rows). **Consequence for the paper (Shubham's decision, nothing changed):** Figure 6 / §4.5 (8 Gen 3, M9-S226 / S231) label as "the race" a count that, in four of five models, the paper itself says is a steady difference from the one-thread answer; on the 8 Elite that steady part is shown to be deterministic. The 8 Gen 3 cannot be re-run. Finding 5's direction (quantization changes more) is unaffected: it only becomes stronger if the race bars shrink.

**M9-S227c note 1 (S, 2026-12-03 03:02 laptop clock, BEFORE any S227c arm): the V6 probe caught a defect in P8's detector; fixed; probe to run again.** At 03:00 the probe read idle 0, **during one Genie call 0**, after 0 (`probe_try1_failed.json`), and the driver stopped before any arm, as registered. Diagnosis with uncounted calls: (1) a running genie-t2t-run **does** hold /dev/fastrpc-cdsp (2 handles, for its whole ~4 s); (2) `npu_clients` ran one `ls` per process over /proc, **about 4 s per scan**, longer than a 4.4 s Genie call, so it could not see one. **Fix** (`tools/ndguard/ndguard/runtimes.py`, `npu_clients` only): one `find /proc/[0-9]*/fd -lname <node>`, pids de-duplicated, same "pid cmd" output; measured 0.06-0.11 s per scan, idle [] and, during one uncounted Genie call, 1 process (genie-t2t-run) on all 7 samples, 0 after it ended. ndguard + S227b + S227c tests 108 pass (the unit tests feed fake scan output, so this fix is checked only by the probe on the board). Nothing else changes: design, readings, thresholds and expectations as registered. **Recorded for the paper:** P8's first detector was too slow to see a per-call runtime; the registered probe caught it before any counted call. The paper's P8 description gets the fixed scan (and the 2 s poll stays).

## Amendment M9-S233 (S, laptop CPU, no NPU): is Fix A's one uncovered case (two clients on one two-slot server) batch-shape dependence rather than the NPU race? (fixed 2026-12-03 03:03 laptop clock, BEFORE any S233 call; Shubham 3 Dec: "yes to s233")
**Why.** With Fix A, two separate NPU servers held, but two slots in one server varied (M9-S186: 16-20 of 20 prompts, 8 Gen 3); admitting the requests one at a time removed it (M9-S204). Two slots in one server put both requests in one batch, so a reply can depend on its batch partner: the same mechanism as M9-S220's prompt-cache effect, which also changed CPU replies. If a CPU-only server varies the same way, the uncovered case is a serving effect, not an NPU one.
**Design = M9-S204's admission design** (paired arrivals, O = both dispatched, Q = one at a time alternating first, arms O_a Q_a Q_b O_b, 5 passes x 20 prompts per client, client B rotated by 10, M9-S204's own pairing / overlap / scoring code, its request file `results/nd/m9_s204_sm8650/requests.json`, date pinned, temperature 0, cache_prompt false) **on this laptop's CPU**: Homebrew llama-server (build 11429, commit d81235049; not the pinned board build), `--device none -ngl 0 -t 4 -c 4096 -np 2 --cache-ram 0 -fit off`, fresh server per arm; measured at a smoke start (uncounted): 2 slots, n_ctx_slot 2048, kv_unified false (as M9-S204). **Model: Llama 3.2 1B Q4_0** (the board's registered file, pulled and sha-checked e98128a5… = CANDIDATES), not the 3B: the 3B took ~2.3 h per arm on the board; the batching code is the same.
**Reading** (`bench/nd_s233.py` 38cbb32b…; text odd calls with the first two calls per client set aside, as M9-S204): "two slots vary on the CPU" = both O arms >= 1 odd call and both Q arms 0; "two slots hold on the CPU" = all four arms 0; else "mixed"; invalid = an arm without 100 answered rows per client, O overlap < 0.8, Q overlap > 0, or unpaired arrivals. Tests `tests/test_nd_s233.py` 7 pass; mutations caught: one O arm enough (test_one_o_arm_only_reads_mixed), Q ignored (test_q_varying_reads_mixed), ROWS 100->90 (5 tests), Q overlap not checked (test_q_arm_that_overlapped_is_invalid, added after this mutation first survived).
**Expected, stated now:** "two slots vary on the CPU" (batch-shape dependence; not certain: llama.cpp's CPU kernels may be batch-invariant for this shape).
**Claim this supports, stated now.** "Vary": §6.1 may say the one case Fix A does not cover also occurs on a CPU without any NPU, so it is a property of serving two requests in one batch, not of the NPU race; Fix A then covers every NPU-specific case we found. "Hold": the case stays an open NPU limit as §6.1 says now. "Mixed": reported as such. Limits: one laptop CPU, a different (Homebrew) build, the 1B model, 4 threads; runs while M9-S227c drives the board from the same laptop (4 of 8 cores used here).

**M9-S233 result (S, 2026-12-03 04:00 laptop clock; run 3 Dec 03:02-04:0x, `bench.nd_s233 read results/nd/m9_s233_laptop`): "two slots vary on the CPU", valid.** Every arm 100 / 100 answered per client, arrivals paired, overlap O_a 1.0 / O_b 1.0 / Q_a 0 / Q_b 0. Text odd calls (first two calls per client set aside): **O_a 4, Q_a 0, Q_b 0, O_b 2**, as expected. Throughput 0.261 / 0.240 / 0.222 / 0.231 answered per s (O_a, Q_a, Q_b, O_b). **Re-derived from the raw rows by a route the scorer does not use** (per client, each reply against its prompt's most common reply, first two rows dropped): 4 / 0 / 0 / 2, equal. **Size, stated plainly:** all 6 odd calls are on **one prompt (id 19) of 20**, in 2 of 5 passes per client; on the NPU the same design varied 16-20 of 20 prompts (M9-S186). So serving two requests in one batch changes answers on this CPU too, but far more weakly than on the NPU. **What the paper may say (registered claim, narrowed by the size):** the case Fix A does not cover is at least partly a serving effect (two requests in one batch), not only the NPU race; one-at-a-time admission removes it on both. It may NOT say the NPU case is only batching. Limits as registered (one laptop CPU, Homebrew build d81235049, 1B, 4 threads).

**M9-S233 correction (S, 2026-12-03 04:05 laptop clock; Shubham asked whether the NPU "changed much more").** The result note above says the CPU effect is "far more weakly than on the NPU" because "on the NPU the same design varied 16-20 of 20 prompts (M9-S186)". **That comparison was wrong:** 16-20 is M9-S186's **record-level** count (token ids + log-probabilities), while the CPU's "one prompt" was **text level**. Same measure, same design (M9-S204 on the NPU vs M9-S233 on the CPU), from each arm's score.json: **record level**, prompts varying per client (of 20) with both requests at once: NPU O_a 11 / 13, O_b 8 / 10; **CPU O_a 15 / 16, O_b 16 / 13**; one at a time: NPU Q 0 / 1 and 0 / 1, CPU 0 / 0 and 0 / 0. **Text level:** NPU 7 odd calls of 392 on 1-2 prompts per client; CPU 6 of 392 on 1 prompt. **Corrected reading of the size:** two requests batched in one server change the computation on this CPU about as often as on the NPU, and the reply text about as rarely; one-at-a-time admission removes it on both. So Fix A's uncovered case looks like a batching (serving) effect, not the NPU race. Still not shown: that the NPU case is *only* batching (different model 1B vs 3B, build and device). The paper text proposed before this correction ("much more weakly") must not be used.

**M9-S224r run note (S, 2026-12-03 04:26 laptop clock, BEFORE any S224r call from this laptop; Shubham 3 Dec: "queue [S224r] in").** The SM8750 is on S's laptop; G's partial run (A2_new 77 of 240 blocks, A2_old not started; block files and .ok markers on G's Mac, not in the repo) cannot be resumed here. **S runs M9-S224r from zero** with the registered driver `results/nd/run_m9_s224r.sh`, unchanged (same hashes, pushes, smoke, NPU check, 45 C block gate, 105 C pauses, block redo rules), into a fresh laptop folder `results/nd/m9_s224r_sm8750` (none exists in this checkout). G's partial data stay his and are reported separately if he pushes them; nothing is merged across the two runs. The driver re-pushes its own board files (sha-checked) into the same board folders; no other board file is touched. Starts after M9-S227c's driver exits; about 10-11 h (G's pace: 77 blocks in ~100 min of running). Reading as registered; the paper already reports M9-S224's "newest stack still varied with two processes (5 of 1,196)" and does not depend on S224r.
**M9-S224r run note 2 (S, 2026-12-03 04:30 laptop clock, BEFORE any S224r call from this laptop): no file of G's Mac is needed.** The driver checks the laptop's new-stack sources before any call. Missing here: `device/litert_jrunner/runner020.jar` and the v79 Skel / Stub in `~/nd-litert-npu/v020/stage/qnn252/` (this laptop's stage was built for the SM8650: v75 only). All three were pulled from the board's `nd_litert_npu020` folder (G's registered pushes) and each laptop sha256 equals the driver's registered value (c4ff01d8…, 3c65767a…, f0190e56…). Checked by hand before any call: all 9 new-stack sources ok, all 8 old-stack board files equal SHAO, board model 1904ceff…, prompts a543fed8…. Driver unchanged.

**M9-S227c result (S, 2026-12-03 06:45 laptop clock; run 3 Dec 03:02-06:44, `bench.nd_s227c read results/nd/m9_s227c_sm8750`): VALID.** V6 probe ok (idle 0, during a call 1, after 0); V1 ok (5 prompts 4 of 4 reference calls agree, D1400_s5 3 of 4: 1 reference call off, tolerated as registered); every arm finished, row and event counts as registered; W_b's first attempt was cut by a USB read failure at 05:09 and redone from zero by the registered rule (`dropped/W_b_050904`). **Readings:** **R4 "the default varies"** (D_a 119 / 120 calls, D_b 120 / 120, 6 / 6 prompts each). **R1_G1 "the guard works"** (canary, one prompt: switch at check 1 in both runs; after the switch 1 prompt varying in each, 1 of 120 calls). **R1_W "partial"** (P8 trigger alone: switch at check 2 in both runs, as predicted, the trigger reporting "up to 2 processes held the NPU"; before the switch the first block's 12 of 12 calls changed; after it 1 and 2 prompts varied (1 and 3 of 108 calls), and r1 asks for at most 1 in both runs). **R3** no canary false alarm in 30 checks; **R3W** no trigger false alarm in 10 checks with one process; **R5 "one process holds"** (F: 1 of 60 calls, 1 prompt). **Re-derived from the raw rows** (reference = the text given by at least 3 of 4 reference calls, counted per call, a route the scorer does not use for the guard arms): identical to the scorer in every count above.
**What it supports (as registered):** §6.3 may say NDGuard's unchanged canary code, with "run calls one at a time" as the remedy, switched at the first check in front of Genie on the 8 Elite and the changes stopped down to the one-process level (B6). P8's trigger mode switched without any canary but read **partial**: it can act only after sharing has happened (one block let through), and after the switch Genie still changed about 1 % of calls, the rate of one process alone when hot (S227b; F here 1 of 60). P8 on LiteRT stays untested on a board.
**M9-S224r run note 3 (S, 2026-12-03 06:46 laptop clock, BEFORE any S224r call).** The first start (06:45) stopped in the driver's own laptop sha check before any board action: `device/litert_jrunner/runner020.jar`, pulled and sha-checked at 04:3x, was no longer in the working tree (cause not found; the path is tracked on other branches). Re-pulled from the board's `nd_litert_npu020/runner.jar`, sha256 c4ff01d8… = registered. Driver unchanged; restarted.

**M9-S224r withdrawn (S, 2026-12-03 16:50 laptop clock; Shubham 3 Dec: "remove this task as this does not contribute anything").** The run from this laptop stopped making progress at 06:46: the SM8750 dropped off USB after the A2_new smoke call (one call, the smoke check), and the driver waited in its cool-down loop with no temperature reading. No block call ran. The driver was stopped by hand (no trap in the script; no board process to clean up, the board is not connected). **No reading is made from M9-S224r** and the paper does not use it; it already reports M9-S224 (newest stack still varied with two processes, 5 of 1,196). The laptop folder `results/nd/m9_s224r_sm8750` (pushes and smoke log only) is kept as the record. G's partial run on his Mac (77 of 240 A2_new blocks) is also not used.

## Amendment M9-S236 (S, SM8750): the prompt cache on the 8 Elite's CPU lane (fixed 2026-12-05 13:56 laptop clock, BEFORE any call; Shubham 5 Dec: "run the tests so the table is not blank")
**Question.** Does the prompt cache change CPU replies on the 8 Elite as it did on the 8 Gen 3 (M9-S220 part B: 10 of 20)? Fills the 8 Elite (v79) cell of Table 1's prompt-cache row.
**Design: M9-S220 part B unchanged except the board.** SM8750 (serial 1d9c8f40), pinned build 99b95488c (checked by `--version`), CPU lane (port 8081, `--device none -ngl 0`), Llama 3.2 3B Q4_0 (sha256 5aa3ece5… checked on the board), `reports/data/nd_s220_cachepairs.json` (same 20 prompts as M9-S220 B, sha 565c29e2…) as cold / warm pairs x 5 reps = 200 calls per arm, date pinned. Arms in order: C_n (cache off), C_c (cache on). Cool start <= 42.0 C (the SM8750 gate of M9-S208b / S208d) and >= 10 min after the previous arm.
**Scorer:** `bench.nd_s220 cpu` unchanged. **Readings (M9-S220 B's):** "the cache changes CPU replies too" if the warm (cached) reply differs from the uncached one on >= 1 prompt; "the cache does not change CPU replies" if on 0. Validity as M9-S220 B (each arm 200 / 200 answered; C_c's lane log shows the warm 1-token evaluations).
**Time limit:** no arm starts after 16:10 IST (paper deadline 17:29 IST). A run not finished by then gives no reading and the cell stays "–" for the CPU.
**What the paper does (fixed now):** Table 1's 8 Elite cell becomes "NPU 1 / 20, CPU N / 20" with N from this run and NPU from M9-S208d (valid, "the cache changes the answer, repeatably", 1 of 20, prompts 20-39); the row label says the prompt sets differ by cell. If this run gives no reading, the cell is "NPU 1 / 20". M9-S208b (prompts 0-19 on the SM8750) stays unused: invalid (V1_complete).
**Our guess:** "the cache changes CPU replies too", a count near the 8 Gen 3's (5-12 of 20).

**M9-S236 result (S, 2026-12-05 14:45 laptop clock; run 13:56-14:44, `bench.nd_s220 cpu` on `results/nd/m9_s236_sm8750`):** valid (200 / 200 per arm; C_c lane log 100 warm 1-token evaluations, C_n 0). **Reading "the cache changes CPU replies too": 10 of 20 prompts** (49 55 65 71 75 77 85 87 94 95), the **same ten prompts as M9-S220 B on the SM8650 CPU**. Guess matched. Paper (as registered): Table 1's 8 Elite cell = "NPU 1 / 20, CPU 10 / 20", NPU from M9-S208d; row label says the prompt sets differ by cell.

## Entries from branch `pixel9a-npu` (written there; merged into main 6 Dec 2026, appended here unchanged)

### M9-S123p run note 3 (A, 2026-11-30 14:14 laptop clock, BEFORE any Pixel model call; session N, branch `pixel9a-npu`)
**Phone (P0, read-only, 30 Nov 11:5x-12:2x):** Pixel 9a `tegu`, `ro.soc.model` = **Tensor G4**, Android 17 / SDK 37 (build CP3A.261005.005). `/sys/class/thermal` is permission-denied to adb; the thermal service's live HAL readings work (`nd_phone_check.hal_temps`; zones include BIG/MID/LITTLE/G3D/TPU). Battery `current_now` / `voltage_now` / `charge_counter` are readable without root; the phone was **charging over USB** (AC powered, +1.06 A at 87 %), so any battery reading taken on the cable is net of charging and is labelled so. Vendor ships `libedgetpu_litert.so` (public library) and the edgetpu NNAPI HAL. The formal `bench.nd_phone_check probe` output is committed with P1's files.
**P1 made concrete (nothing registered changed):**
- **Laptop:** Linux x86_64 (not the macOS laptop the drivers were written on). Files in `~/nd-litert-npu` (the driver's laptop layout: `jrunner/lib`, `vendor/google-tensor`, `jrunner`, `google_tensor`; named here by their phone paths): `jni/liblitertlm_jni.so` 44f900f3… (litertlm-android 0.17.1 aar, Maven sha1 9c8ab948… matched), `npu/libLiteRtDispatch_GoogleTensor.so` 6d378a84… (litert-npu-runtime-google-tensor 2.3.2 aar, Maven sha1 72365a9d… matched), `runner2.jar` 6c8fb1a1… (repo copy). All three equal their registered sha256.
- **Model registered now** in `reports/data/nd_phone_files.json`: `Gemma3-1B-IT_q8_ekv1280_Google_Tensor_G5.litertlm`, revision a9bd8564, 2,018,723,808 bytes, sha256 **c418f40c368ace7869e865d8e4d1e8b5f1d21c667e50648420e965f4f3b2410a** (the Hub's LFS sha256, read with the stored login before download). The laptop copy must equal it, else P1 is "not run: model hash differs".
- **Phone folder:** `/data/local/tmp/nd_s123p/` (session rule), not the driver default `/data/local/tmp/llm/nd_phone`; same subfolders (`jni/`, `npu/`, `out/`, `cache1/`). Every push sha256-checked on the phone.
- **The one smoke call (not counted)** is `run_m9_s123.sh`'s smoke, issued by hand because that driver stops at its chip gate on G4 by design: the first line of VERY_HARD's process-1 call list (prompt id 0 of `nd_s117_hard.json`, 300 pieces), `ND_BACKEND=google_tensor LD_LIBRARY_PATH=<bd>/npu:<bd>/jni CLASSPATH=<bd>/runner2.jar app_process -Djava.library.path=<bd>/jni /system/bin NdLiteRtNpu <bd>/model.litertlm <bd>/npu <calls> <out> 300 <bd>/cache1`, timeout 900 s.
- **Recorded:** "loads" iff the runner log has the engine-loaded line; "NPU use shown" iff `bench.nd_phone_check.npu_used(log, "google_tensor")` (backend=google_tensor line and no "Failed to initialize Dispatch API") and the row has status ok. Otherwise "does not load" with the exact error text (runner stderr plus `logcat` lines from the call window). Phone temperatures (`nd_phone_check temps`) before and after.

### M9-S123p run note 4 (A, 2026-11-30 14:22 laptop clock; after P1's registered smoke, BEFORE the diagnostic below)
**P1 as registered (run note 3) ran once at 14:21:34-14:21:40: "does not load", but at the backend, before the model or chip is tested.** Runner stderr ends after LiteRT-LM's container warnings with `EXIT=137`; logcat (call window) gives `com.google.ai.edge.litertlm.LiteRtLmJniException: Failed to create engine: INVALID_ARGUMENT: Not recognized backend: 5` at `LiteRtLmJni.nativeCreateEngine` <- `Engine.initialize(Engine.kt:75)` <- `NdLiteRtNpu.main(NdLiteRtNpu.java:65)`. In LiteRT-LM v0.17.1 `enum class Backend` (runtime/executor/executor_settings_base.h) value 5 is `GOOGLE_TENSOR_ARTISAN`, which the Kotlin `Backend.GOOGLE_TENSOR` maps to; the Maven `litertlm-android` 0.17.1 JNI does not build it (`google_tensor_enabled_by_flag` in build_config/BUILD). **Consequence beyond this phone:** runner2's `ND_BACKEND=google_tensor` cannot create an engine with the registered 0.17.1 JNI on any Pixel, G5/G6 included (M9-S123's Pixel path is affected; recorded, not changed here). Temperatures: before cpu 51.0 / TPU 49.0 C, after cpu 58.0 / TPU 52.0 C. Phone memory during the load: lmkd killed 9 cached apps ("low watermark is breached and swap is low"); MemAvailable afterwards 526 MB of 7.75 GB.
**One further diagnostic call (not counted; P1's label stays "does not load (backend 5 not recognised)"):** Google's own Tensor instructions for LiteRT-LM (developers.google.com/edge/litert/next/litert_lm_npu, Google Tensor section) run `--backend=npu` with the Google Tensor dispatch library. That is runner2's default path (ND_BACKEND unset -> `Backend.NPU(<bd>/npu)`, the folder holding `libLiteRtDispatch_GoogleTensor.so` 6d378a84…). Same files, model c418f40c…, prompt, 300 pieces, cache folder and command as note 3, with `ND_BACKEND` unset. Recorded as "loads / does not load (exact error)"; "NPU use shown" iff `npu_used(log, "npu")` (the `backend=npu(` line, no "Failed to initialize Dispatch API") and the row is ok. **Only if NPU use is shown** does P3 become possible, and then only after a further note (P3's runner path would be the NPU backend, not google_tensor). No engine version is changed in this note; a newer LiteRT-LM (0.20.0 exists) would need its own note.

### M9-S123p P1 result (A, recorded 2026-11-30 14:23 laptop clock): **"does not load"**, two independent reasons, the second being the chip
- **As registered (note 3, `ND_BACKEND=google_tensor`, 14:21:34-40):** `Failed to create engine: INVALID_ARGUMENT: Not recognized backend: 5` (LiteRT-LM 0.17.1 JNI; see note 4). Temps cpu 51.0 -> 58.0 C, TPU 49.0 -> 52.0 C.
- **Diagnostic (note 4, NPU backend + `libLiteRtDispatch_GoogleTensor.so` 2.3.2, 14:23:14-21):** the dispatch library loads, the Tensor driver answers ("SouthBound context created", "Found GoogleTensorOptions"), the dispatch delegate takes 1/1 nodes of `prefill_128`, then: **`Graph chip family 4 is not compatible with current platform 3.; node id: node_0, function_name: subgraph_0_fn`** -> "Failed to get SB invocation context" -> "Node number 0 (DISPATCH_OP) failed to prepare"; `EXIT=137`, no row. Temps cpu 53.0 -> 60.0 C, TPU 50.0 -> 54.0 C.
- **Meaning (no NPU reading; P3 and HOT not run: "not run: no model passes the smoke check on Tensor G4").** Google's G5 build is compiled for Tensor NPU chip family 4; the 9a's NPU is platform 3 and its runtime refuses it. The rest of the path (adb-launched app_process, LiteRT dispatch, the vendor Tensor runtime `libedgetpu_litert.so`) works on G4 without root, so a G4-compiled model is the only missing piece (P2).
- **Files:** `results/nd/m9_s123p_pixel_9a/` (P0 probe/plan, push sha table, runner stderr, logcat lines of the runner process only, temperatures). Whole-phone logcat is not committed (other apps' activity); kept on the laptop. lmkd killed 9 and 13 cached apps during the two model loads (2.0 GB model on a 7.75 GB phone). Battery not logged: no counted step ran.
- **Laptop/tooling notes:** adb's libusb backend could not start (laptop inotify limit); adb ran with `ADB_LIBUSB=0`, which shows no serial, so a session shim mapped `-s 4B011JEBF10587` to the transport whose `ro.serialno` matches. No repo code changed.
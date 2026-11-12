# nd module 9 on the SM8750 / which NPU backend setting carries the jitter, second chip: report

## Status
DONE. All 8 arms of amendment M9-1 (`reports/nd/m9_cause_prereg.md`, committed `1b8b587` before any SM8750 run) ran on
2026-11-12, 21:16–23:50 laptop time.
- **Board:** serial `1d9c8f40`, SM8750P, Hexagon v79, 6 HVX threads, 1 HMX unit.
- **Build:** the pinned 99b95488c (Docker rebuild with the v79 library). Package and model sha256 are equal on laptop and
  board.

All prompts come from synthetic plant data. Only model calls run on the board. No energy figures.
Data: `results/nd/m9_cause_sm8750/`. SM8650 counterpart: `reports/nd/m9_cause.md`.

## Results
Llama 3.2 3B Q4_0, NPU lane, 20 agent prompts × 5 calls per arm (`reports/data/nd_m9_first20.json`).

"Prompts varying" = the number of prompts whose `ok` calls do not all give the same chosen-token log-probability sequence.
It is counted from the raw rows, as the independent check. The other columns come from `bench.nd_probs analyse`, unchanged.

| arm | change (log line confirming it) | ok calls | prompts with varying replies | prompts with varying probabilities | reply pairs differing | bit-identical positions | jitter median | latency median | chip °C, before → after |
|---|---|---|---|---|---|---|---|---|---|
| B0 | none (`threads 6, hmx 1`) | 100 | 7 | 20 | 34 | 0.18% of 546 | 0.00550 | 2.3 s | 33.4 → 83.4 |
| B1 | `NHVX=1` (`threads 1`) | 100 | **0** | **0** | 0 | **100% of 673** | – | 4.8 s (2.1×) | 34.6 → 65.3 |
| B3 | `-fa off` (`flash_attn = disabled`) | 97 | 5 | 19 | 20 | 5.7% of 597 | 0.00662 | 3.7 s (1.6×) | 34.9 → 91.5 |
| B0b | none (again) | 100 | 7 | 18 | 38 | 11.9% of 530 | 0.00665 | 2.3 s | 35.3 → 84.2 |
| B5 | `MM_SELECT=1` (`threads 6, hmx 1`) | 100 | **0** | **0** | 0 | **100% of 667** | – | 12.5 s (5.4×) | 33.4 → 77.2 |
| **B6** | **`NHVX=2`** (`threads 2`) | 100 | **0** | **0** | 0 | **100% of 677** | – | **2.9 s (1.26×)** | 34.6 → 74.9 |
| B2 | `NHMX=0` (`hmx 0`) | 100 | **0** | **0** | 0 | **100% of 658** | – | 15.3 s (6.7×) | 34.6 → 75.7 |
| B4 | `FA_SELECT=1` (no log line; see below) | 96 | 3 | 18 | 17 | 11.7% of 633 | 0.00461 | 5.2 s (2.3×) | 33.4 → 95.3 |

All lane logs show 29/29 layers on HTP0 with `libggml-htp-v79.so`. Every arm started after ≥ 600 s of cooling, at
32.6–35.3 °C, so the COOL_C = 36.0 rule was met each time.

## Decision rule, as pre-registered
- **Drift** = |B0 − B0b| = 0.00115, so the "moves" threshold is 0.0023 and 20%.

| arm | result |
|---|---|
| B1, B5, B6, B2 | **remove the jitter** (100% ≥ 95%) |
| B3 `-fa off` | **does not move it** (median 0.00662, a change of 0.0011 < 0.0023; bit-identical inside the baselines' 0.2–11.9% range) |
| B4 `FA_SELECT=1` | **does not move it** (median 0.00461, a change of 0.0009 < 0.0023; 11.7%, equal to B0b) |

**Pre-registered expectation:** "if the mechanism is the same on v79, B1 ≥ 95% and B3 moves the jitter".
- B1 held.
- **B3 did not.** This is reported as a difference between the chips.

## What it means, in plain words
1. **The same switch works on a second chip generation.** With one NPU thread, every call is bit-identical on the SM8750,
   as on the SM8650, at the same cost (2.1×).
2. **Two threads are enough on this chip,** at 1.26× the time per call. That is a much cheaper deterministic mode.
   `NHVX=2` was not run on the SM8650.
3. **On v79 the variation lives in the matrix multiply on HMX, not in attention.**
   - Moving the matrix multiply to HVX (B5), or switching HMX off (B2), with all 6 threads, removes it.
   - Changing the attention path (B3, B4) does not.

   On v75 it was mainly the HMX fused-attention kernel (B3 94%, B4 89.5% there). **The common factor is multithreaded
   work on the single HMX unit.** Which operation carries it depends on the chip.
4. **What can be claimed across both chips:**
   - the run-to-run variation is not precision;
   - it comes from the multithreaded HMX path;
   - it can be switched off, at 1.26–2.1× (v79) or 2.1× (v75).

## Verification
| step | result |
|---|---|
| ran the module | 8 arms, 793 of 800 calls `ok` (7 failures, below), `bench.nd_probs analyse` per arm |
| self-tests | board knobs 17 passed, `test_nd_probs` 7 passed (run earlier today, code unchanged since) |
| independent re-derivation | the analysis tool's `share_bit_identical` = 1.0 for B1, B5, B6 and B2, against a direct raw-row count of 0 of 20 prompts varying in each; B0: tool 0.18%, count 20 of 20 varying. The two methods agree. |
| mutation check | no new analysis code. The `nd_queue.sh` COOL_C change was exercised: the log shows every start at ≤ 35.3 °C, and B0b waited until 35.3 (above the old 35.1, under the new 36.0). |
| settings took effect | lane logs as in the table; for B4 see "What I could not verify" |

## Direction checks
| | expected | measured | |
|---|---|---|---|
| B0, B0b vary | most replies not bit-identical | 0.18% / 11.9% | OK |
| B1 | ≥ 95% if the mechanism is the same | 100% | OK |
| B3 | moves, if the mechanism is the same | does not move | **differs from v75** (pre-registered as "reported as a difference") |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| COOL_C (SM8750) | 36.0 °C | DESIGN, pre-registered from 6 idle readings (34.6–35.7) | – | when each arm starts |
| B6 | `NHVX=2` | DESIGN, pre-registered | – | one arm |

## Numbers that changed
None. This is the first SM8750 run.

## Disagreements recorded, not resolved
- **Chip temperature is a confound.**
  - The arms that removed the jitter ended cooler (65–77 °C) than those that did not (83–95 °C). Heavier or slower work
    heats the chip differently.
  - On the SM8650, m2 found heat did not move the jitter, but that test was weak (`reports/nd/m2_settings.md`).
  - Two observations argue against heat as the driver:
    - B6 (2 threads) ran at speeds close to baseline, ended at 74.9 °C, and was 100% identical;
    - B3 started cool (34.9 °C).
  - If the mechanism is a race, timing and therefore temperature and clock could matter. **Not resolved:** a test at
    matched temperature (pauses between calls) would separate the two.
- **7 failed calls, all in the two attention arms, all late passes.**
  - B3: 3 calls in pass 4. B4: 4 calls in pass 5. The chip was at its hottest then (B3 ended at 91.5 °C, B4 at 95.3 °C).
  - Server error in every case: `Unexpected empty grammar stack after accepting piece: @ (31)`. The model chose token
    31 ("@"), which the reply grammar could not continue.
  - No failure in any other arm, on either chip.
  - Possibly related to the SM8650's rare far-off calls. Not explained.
- **The baseline's bit-identical share drifted from 0.18% to 11.9%** between B0 and B0b, while the median barely moved.
  On the SM8650 it was 0.2% and 0.0%. Not explained.
- **The second report on HMX attention (llama.cpp #26759, v75)** does not cover v79's matrix-multiply path. Our v79 result
  is consistent with it only in that "HMX multithreaded" is the common factor.

## Blocked / needs a decision
- **Board space:** about 1 GB free. Qwen3 (the other varying model) does not fit without deleting other users' files.
  Human decision.
- **Not pre-registered, proposed next:**
  - `NHVX=2` and `NHVX=3` on both chips;
  - B1 and B6 on 100 prompts;
  - Qwen3;
  - a matched-temperature arm;
  - a patched build that serialises or fixes the order of HMX work across threads (the cheap fix and the mechanism).

## What I could not verify
- **B4's attention path:** no log line names it. That `FA_SELECT=1` moved fused attention to HVX is taken from the source
  (`opt_fa_select`). The 2.3× latency is consistent with it.
- **The mechanism:** a varying order of HMX work across threads, or a race. Both fit, including "2 threads are fine,
  6 are not". Neither is tested.
- **Generality:** 20 prompts, one model, one boot on one SM8750 board. The board is shared with other users' files, which
  were not touched.
- **Latency:** the latency is laptop-side wall-clock per call, not a board-side profile.

## Addendum, 2026-11-13 05:00: the "@" failure on long prompts (Shubham's F3 run, same board, same night)
FaultExplainer F1 ran on this board's NPU lane: pinned build, standard flags, `cache_prompt` false, 108 calls, prompts of
2,471–2,642 tokens, answer cap 1,400.
- **Calls 1–4** were normal.
- **From call 5 on, 104 of 108 replies degenerated into the repeated token "@" (id 31) up to the cap.** No server error was
  logged, and the chip ended at 91 °C.
- **This is the same token** that broke the grammar in 7 calls of B3 and B4 above.

**For the paper:** a second, rarer NPU failure mode besides the jitter: silent degenerate output, which appears on long
prompts and long answers and persists across calls within one server session. Possibly related to the SM8650's 1–1.4% far-off calls
(m4). Cause not tested.

Data: `~/projects/fieldmind-bc/results/ext/faultexplainer_F1.jsonl` and `f3_lane_npu.log` (bc-runs branch).

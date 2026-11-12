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

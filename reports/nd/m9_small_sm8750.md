# nd module 9, amendment M9-7 B / gemma-3-1b and Qwen2.5-0.5B on the SM8750: report

## Status
DONE. Amendment M9-7 B (`reports/nd/m9_cause_prereg.md`, fixed before these runs).
- **When:** 2026-11-13, 15:21–15:56 laptop time.
- **Board:** `1d9c8f40` (SM8750, v79), after a reboot at about 15:20, when the USB was reconnected.
- **Interruption:** the first start at 11:36 was paused during GB0's cooling wait, before any call (logged in `m9.log`).
- **Checks:** build commit 99b95488c; gemma and Qwen2.5 sha256 re-checked equal to `bench.board.CANDIDATES` after
  reconnecting.

Synthetic plant data; only model calls on the board; no energy figures. Data: `results/nd/m9_small_sm8750/`.

## Results
20 agent prompts × 5 calls per arm (`reports/data/nd_m9_first20.json`), NPU lane. All arms started at ≤ 36 °C after
≥ 600 s of cooling.

| arm | model | setting (lane log) | ok | prompts with varying probabilities | prompts with varying replies | reply pairs differing | bit-identical positions | latency median | chip °C before → after |
|---|---|---|---|---|---|---|---|---|---|
| GB0 | gemma-3-1b-it-qat | default (`threads 6, hvx 6, hmx 1`) | 100 | 3 / 20 | 0 | 0 / 200 | **84.8%** of 546 | 0.91 s | 33.4 → 74.9 |
| GB6 | gemma-3-1b-it-qat | `NHVX=2` (`threads 2, hvx 2, hmx 1`) | 100 | **0 / 20** | 0 | 0 / 200 | **100%** of 546 | 1.14 s (1.26×) | 34.2 → 68.4 |
| Q25B0 | Qwen2.5-0.5B-Instruct | default (`threads 6, hvx 6, hmx 1`; 25/25 layers on HTP0) | 100 | **0 / 20** | 0 | 0 / 200 | **100%** of 619 | 0.75 s | 33.8 → 66.9 |
| Q25B6 | Qwen2.5-0.5B-Instruct | `NHVX=2` | not run: Q25B0 ≥ 95% (pre-registered) | | | | | | |

- **gemma, default:** when the log-probability spread is non-zero, its median is 0.00083 nats (p90 0.015). The baseline
  margin median is 4.15 nats.
- **Failed calls:** no failed calls and no "@" tokens in any arm.

## Against the pre-registered expectation
- **"Their word probabilities may still vary":**
  - gemma: **yes**, 84.8% bit-identical at the default, with 0 reply changes;
  - Qwen2.5: **no**, 100% at the default.
- **"If they vary, two threads make them ≥ 95%":** gemma, **yes** (100%).

## What it means, in plain words
1. **gemma behaves like Llama and Qwen3, only weaker:**
   - its arithmetic does vary at 6 threads;
   - 2 threads remove the variation, at the same 1.26× cost as Llama;
   - its replies never change on these prompts because its top choices are far apart (median gap 4.15 nats).
   - Its zero on the SM8650 (m1b) was therefore about replies, not arithmetic. On the SM8650 we have no probability data
     for gemma.
2. **Qwen2.5-0.5B is fully repeatable even at 6 threads.** It is the first model whose default setting does not vary on
   v79.
   - **Not explained.** Qwen2.5-0.5B has the smallest matrices of the four models. One possibility is that its shapes
     never reach a code path that splits a sum across threads. **That is untested.** It is recorded as a lead for the
     kernel reading, not as a cause.
3. **Thread switch so far on v79:** 3 of 3 models that vary at the default reach 100% with 2 threads (Llama, Qwen3,
   gemma).

## Verification
| step | result |
|---|---|
| ran it | 3 arms, 300 calls, all `ok`; the lane logs confirm the thread count and HMX of every arm |
| self-tests | `bench.nd_probs` unchanged since M9-1 (its tests in `tests/`); this run adds no code |
| independent recount | "prompts with varying probabilities" counted directly from the raw rows (distinct chosen-token log-probability sequences per prompt): GB0 3/20, GB6 0/20, Q25B0 0/20. Consistent with the analyser's shares (bit-identical 100% ⇔ 0 varying prompts; GB0 < 100% with 3 varying) |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| fewer threads → less variation (gemma) | GB6 ≥ GB0 | 100% vs 84.8% | OK |

## Disagreements recorded, not resolved
- **Qwen2.5:** it does not vary at 6 threads, while the three larger models do. The reason is unknown; see point 2 above.

## Blocked / needs a decision
None.

## What I could not verify
- **Why Qwen2.5 is stable:** needs the kernel source or a size-controlled test.
- **gemma probabilities on the SM8650:** no probability data exists for gemma there, so "the same as on v75" is not
  checked.

# M9-S137 — which stage of an HMX matmul carries the race (SM8650) — report

## Status
DONE (2026-11-22 22:06 laptop clock; run 18:25–21:53). Amendment M9-S137, registered before any call. Package `pin-hmxinl` (commit a9f40027e, G's build of
S's patches; source tree identical to S's). Llama 3.2 3B, 20 agent prompts × 5, default 4 threads, date pinned. Synthetic plant data.

## Registered reading
Validity: D varies (20 / 20 both passes), C fixes it (0 / 0), I7 fixes it (0 / 0), every lane log shows the arm's mask and 4 threads.
**Reading: "no single stage: it needs two or more stages inline"** (each single-stage arm < 0.95 share in both passes).

| arm | inline | varying (of 20) a / b | reply text a / b | clean vs C, a / b (secondary) | median call |
|---|---|---|---|---|---|
| D | none | 20 / 20 | 8 / 5 | 14 / 98, 25 / 98 | 2.84 s |
| Ia | activation conversion | 20 / 20 | 8 / 6 | 27 / 98, 33 / 98 | 2.83 s |
| **Id** | **weight dequantization** | **11 / 13** | **1 / 1** | **84 / 98, 81 / 98** | 2.99 s |
| Io | output copy | 18 / 20 | 4 / 5 | 52 / 98, 52 / 98 | 2.87 s |
| I7 | all three | 0 / 0 | 0 / 0 | **98 / 98, 98 / 98** | 3.03 s |
| C | HMX cap 1 (the fix) | 0 / 0 | 0 / 0 | – | 3.04 s |

Off-reference records that recur: 0 in every arm (as in `clean_answer_2026-11-22.md`).

## What it means
1. **Weight dequantization carries most of the race** (inline: clean share 0.20 → 0.84; reply-text changes 8 → 1); the **output copy**
   about half of the rest (0.53); **activation conversion very little** (0.31), as the cross-thread-consumption reading predicted
   (`barrier_reading_2026-11-22.md`). All three inline removes it at the fix's cost (3.03 s vs 3.04 s).
2. **I7's records equal C's bit for bit (98 / 98 in both passes)** although the two arms chunk the multiply differently: the registered
   secondary prediction ("chunk sizes do not change the arithmetic") holds, so the fix changes timing, not maths.
3. **Post hoc:** the stages are not independent. If each stage alone set a chance q of escaping corruption, D = q_act · q_deq · q_out
   and each single-inline arm drops one factor, so D = √(Ia · Id · Io); with the pooled clean shares (Ia 0.31, Id 0.84, Io 0.53)
   that predicts D ≈ 0.37, but D is 0.20. Inlining one stage helps more than independence allows, which fits a race that needs
   several threads busy at once. Not tested; recorded (corrected 22 Nov: an earlier line here gave a wrong prediction, 0.06).
4. **Next tests already queued:** M9-S148 / S151 (pairs: the reading predicts dequantization + output copy removes it), M9-S143 (the
   same stages on long prompts), M9-S138 (the SM8750).

## Verification
| step | result |
|---|---|
| ran | 12 arms, 1,200 calls, 0 failed |
| scorer | `bench.nd_s137` (tests + mutations caught, 22 Nov); reading.json above |
| independent check | clean shares from `bench.nd_clean` (a different module: hashes of full records against C) agree with the varying counts in direction for every arm |

## What I could not verify
- Why the stages interact (point 3) — post hoc.
- One model, short prompts, one chip (M9-S143, M9-S138 extend it).

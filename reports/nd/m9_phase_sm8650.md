# M9-S62 (#48): which HMX-matmul phase holds the race on v75? SM8650 twin of M9-51 — report

## Status
DONE. Amendment M9-S62 (`reports/nd/m9_cause_prereg.md`, fixed by commit before any run). Ran 2026-11-17 20:03–22:02
(laptop time). **Reading 3, "no single phase alone"**: no one phase run on one thread removes the variation on v75.
(Expected: none beyond M9-51's "1 or 3".)

## Result
SM8650 `ab8f6592`, Llama 3.2 3B Q4_0, NPU lane, default 4 HVX threads (every lane log `hwinfo: threads 4`), the 20 agent
prompts × 5 per arm, first 2 calls set aside; G's builds DQ1 / AC1 / OC1 (each one phase of the HMX matmul forced to one
thread, every other phase at 4), pushed by sha256 and `--version`.

| arm | build | share bit-identical | prompts varying (of 20) | odd calls | median call |
|---|---|---|---|---|---|
| D_a | pinned 99b95488c | 0.000 | 20 | 75 | 3.10 s |
| DQ1_a | weight dequantization on 1 thread | 0.359 | 14 | 16 | 3.18 s |
| AC1_a | activation transfer on 1 thread | 0.004 | 20 | 67 | 3.01 s |
| OC1_a | output copy on 1 thread | 0.105 | 18 | 40 | 3.02 s |
| OC1_b | output copy on 1 thread | 0.103 | 18 | 38 | 3.02 s |
| AC1_b | activation transfer on 1 thread | 0.004 | 20 | 63 | 3.03 s |
| DQ1_b | weight dequantization on 1 thread | 0.546 | 11 | 12 | 3.16 s |
| D_b | pinned 99b95488c | 0.004 | 20 | 69 | 3.01 s |

0 failed calls, 0 "@" replies in every arm.
- **Validity:** D varies in both passes (0.000, 0.004): the run is informative.
- **Per variant (registered rule):** DQ1 "does not" (0.359 / 0.546), AC1 "does not" (0.004 / 0.004), OC1 "does not"
  (0.105 / 0.103): none reaches ≥ 0.99 with ≤ 1 prompt varying in both passes. **Reading 3, "no single phase alone".**
- **Reported beside it (descriptive):** single-threading the weight dequantization cuts the variation most (odd calls
  75 / 69 → 16 / 12; prompts varying 20 → 14 / 11), the output copy partly (→ 40 / 38; 18), the activation transfer not at
  all. Single-threading costs little time (DQ1 +2–5 %; the others ≤ 1 %).
- **Comparison with M9-51 (SM8750):** to be filled when M9-51 ends (its first pass so far: DQ1 0.072, AC1 0.008).

## In plain words
On the 8 Gen 3 the race is not in one place. Making the weight-unpacking step single-threaded halves it, making the output
copy single-threaded trims it, and the input transfer does not matter; none alone makes calls repeatable. Only fewer HVX
threads for the whole matmul (1 thread, M9-S57) or the 100 µs wait before the output copy (M9-S55) remove it. That points
to an interaction between the threaded phases rather than one unsynchronised step.

## Verification
| step | result |
|---|---|
| ran the module | `bench.nd_probs analyse` + `nd_tune.odd_calls` per arm (driver lines and a rescore agree) → `results/nd/m9_phase_sm8650/result.json` |
| self-tests | the measures' tests (`tests/test_nd_tune.py`, `bench/nd_probs` tests) unchanged since their mutation checks |
| independent re-derivation | prompts varying recounted from raw rows with separate code (distinct `(token id, logprob)` sequences per prompt): 20 / 14 / 20 / 18 / 18 / 20 / 11 / 20, equal to the tool in every arm |
| validity | every lane log `hwinfo: threads 4`; each build's commit in its lane log (`build 11372 (…)`); packages equal by sha256 |

## Disagreements recorded, not resolved
- DQ1's two passes differ (0.359 vs 0.546), more than the other variants' passes do. Not explained (thermal or order
  effects are possible; not tested).
- On v79 the output copy pointed to as the place (the 100 µs wait at its entry fixes short runs, and an earlier one-thread
  copy arm read 100 % / 93.8 %); on v75 single-threading the copy only trims the variation. Unexplained; M9-51 will say
  whether v79 differs.

## What I could not verify
- Whether forcing one phase to one thread changes the other phases' timing enough to hide or create a race (M9-51's
  limit); one model, 20 prompts.

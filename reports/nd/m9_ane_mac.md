# nd module 9, amendment M9-52 (#51) / Apple Neural Engine repeatability pilot (Core ML, Apple M5): report

## Status
DONE. Amendment M9-52 (`reports/nd/m9_cause_prereg.md`, fixed about 18:40 on 17 Nov, before any counted run).
- **When:** 2026-11-17, ~18:41–18:58 laptop time. **Hardware:** G's Mac, Apple **M5**, macOS 27.2, 24 GB. Core ML through
  `coremltools` 9.0 (Python 3.13 venv), ML program, fp16, `CPU_AND_NE`.
- **Reading: 1, "ANE repeatable at this depth".** All 11 cases ran on the Neural Engine (compute plan), and every case
  gave **exactly one output** over 500 warm runs and 20 fresh model loads (5,720 runs in total). Expected 1: **met.**

Synthetic weights and inputs (fixed seeds), not an LLM. Data: `results/nd/m9_ane_mac/rows.jsonl` (the model packages,
1.1 GB of random weights, are kept on the laptop and not committed; they are rebuilt by `bench/nd_ane.py` from the seeds).

## Results

| case | rows | ops on the Neural Engine (compute plan) | distinct outputs, 500 warm + 20 fresh | mean run | max \|NE − CPU\| |
|---|---|---|---|---|---|
| matmul 3072 → 8192 | 1 | 1 matmul | **1** | 2.6 ms | 0.007 |
| matmul | 4 | 1 matmul | **1** | 2.7 ms | 0.008 |
| matmul | 5 | 1 matmul | **1** | 2.6 ms | 0.008 |
| matmul | 8 | 1 matmul | **1** | 2.7 ms | 0.051 |
| matmul | 64 | 1 matmul | **1** | 3.4 ms | 0.064 |
| matmul | 512 | 1 matmul | **1** | 10.5 ms | 0.066 |
| feed-forward chain | 5 | 3 matmul | **1** | 7.1 ms | 0.051 |
| feed-forward chain | 64 | 3 matmul | **1** | 6.4 ms | 0.133 |
| feed-forward chain | 512 | 3 matmul | **1** | 15.3 ms | 0.120 |
| decoder layer | 64 | 7 matmul + attention | **1** | 8.2 ms | 6.95 |
| decoder layer | 512 | 7 matmul + attention | **1** | 20.2 ms | 7.72 |

Every fresh-load output equals the warm output. **Zero-count bound:** per case, < 0.57 % (95 %, 520 runs); pooled over
the 5,720 runs, < 0.05 %.

## Reading (as registered)
- 11 / 11 cases on the Neural Engine, 0 odd runs: **reading 1, "ANE repeatable at this depth".**
- **Expected:** 1. Met.

## What it means, in plain words
1. **Apple's Neural Engine, through Apple's own Core ML stack, gave bit-identical results every time** on LLM-shaped
   work: single multiplies above and below the 4 / 5-row point, the feed-forward chain and a full decoder layer, in one
   process and across fresh loads.
2. **This is a contrast, not a comparison of chips:** Qualcomm's own runtime (Genie) also varies only rarely; the
   heavy variation we study sits in llama.cpp's Hexagon backend at its default thread count. This pilot shows that run-
   to-run variation is not something a phone NPU must have.
3. **The Neural Engine and the CPU give different numbers** (up to 0.13 on the multiplies; up to ~7 on the decoder
   layer). Each is repeatable; they disagree with each other, as two backends do.

## Verification
| step | result |
|---|---|
| ran it | 11 cases, 5,720 runs, no errors; compute plan read for every case |
| self-tests | `tests/test_nd_ane.py` 3 pass (reading and odd-run counting) |
| independent re-derivation | distinct outputs recounted from the raw per-run hashes in `rows.jsonl` (set size over warm + fresh, not `odd_runs`): 1 in every case, the same as the tool (difference 0) |
| mutation check | changing the "varies" rule (`o >= 3`) fails `test_reading_varies_on_two_odd_runs_or_two_cases_and_other_on_one` |

## Disagreements recorded, not resolved
- **Decoder layer: max |NE − CPU| ≈ 7** against ≤ 0.13 for the multiplies (seen in the dry run and registered before
  the counted run). Not explained: candidates are fp16 range in attention on random weights, or the −1e4 mask value;
  not tested.

## Blocked / needs a decision
- None. For the paper (G + S): one sentence and a table row ("Apple M5 Neural Engine via Core ML: 0 differing runs in
  5,720 across 11 LLM-shaped cases"), with the limits below.

## What I could not verify
- That the Neural Engine actually executed the ops (the compute plan gives the preferred device; no hardware trace).
- Behaviour on a real converted LLM, with quantized weights, under load or heat, or on an iPhone.
- Pixel (Tensor) and AMD (XDNA): no hardware.

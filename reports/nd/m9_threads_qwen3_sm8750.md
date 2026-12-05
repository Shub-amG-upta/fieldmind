# nd module 9, amendment M9-15 / HVX thread sweep with Qwen3-1.7B on the SM8750 (v79): report

## Status
DONE. Amendment M9-15 (`reports/nd/m9_cause_prereg.md`, committed `3ec254b` before any run).
- **When:** 2026-11-14, 05:33–08:12 laptop time.
- **Board:** SM8750 `1d9c8f40`, the boot of 23:59; pinned build 99b95488c.

Synthetic plant data; only model calls run on the board; no energy figures. Latency was measured under laptop load.
Data: `results/nd/m9_threads_qwen3_sm8750/`.

## Results
Qwen3-1.7B Q4_0 (`4a4ebf10…`), NPU lane, 20 agent prompts × 5 calls per arm. N is confirmed by every lane log. 1,200
calls in all, 0 failed.

| N | bit-identical, pass A / B | reply pairs differing, A / B | median call (A / B) |
|---|---|---|---|
| 1 | **100% / 100%** | 0 / 0 | 3.12 / 3.12 s (2.2×) |
| 2 | **100% / 100%** | 0 / 0 | 1.92 / 1.92 s |
| 3 | **100% / 100%** | 0 / 0 | 1.56 / 1.55 s |
| 4 | **100% / 100%** | 0 / 0 | 1.45 / 1.44 s (1.0×) |
| 5 | **75.6% / 89.4%** | 0 / 0 | 1.47 / 1.47 s |
| 6 (default) | **11.6% / 5.8%** | 21 / 18 | 1.43 / 1.44 s |

- **Order:** pass A ran 4, 1, 6, 3, 5, 2; pass B ran 2, 5, 3, 6, 1, 4.
- **Temperature:** every arm started at 33.0–35.3 °C. It ended at 62 °C (1 thread) to 84 °C (5–6 threads).

## Pre-registered reading
`analysis.py --nmax 6`: 12 valid arms. **Reading: threshold at k = 4.** N ≤ 4 is ≥ 0.99, and N > 4 is < 0.95, in both
passes.
- **Expected (stated before):** 1 and 2 at 100%, and 6 varying. **Held.**
- **Secondary measure** (each session's first call set aside, pre-registered): identical to the primary in every arm. No
  cold-start effect for Qwen3 on the SM8750.

## What it means, in plain words
1. **Qwen3 on the SM8750 is fully repeatable up to 4 HVX threads.** It varies at 5 and 6.
2. **The cost is negligible:** 4 threads run as fast as the default 6 (1.44 s against 1.43 s per call). Here a
   deterministic setting costs nothing measurable.
3. **All four curves now measured:**

   | model, chip | repeatable up to | registered reading |
   |---|---|---|
   | Llama 3B, SM8650 (v75) | 1 | threshold at 1 |
   | Qwen3 1.7B, SM8650 | 3 (post hoc) | none, because of the cold-start effect at 1 thread |
   | Llama 3B, SM8750 (v79) | 3, with 4 borderline | graded |
   | **Qwen3 1.7B, SM8750** | **4** | **threshold at 4** |

   - **Direction:** in no case does adding threads make repeat calls more identical.
   - **The safe count depends on chip and model:** it is higher on v79 than on v75, and higher for Qwen3 than for Llama.
   - **On both chips, Qwen3 tolerates one more thread than Llama.**

## Verification
| step | result |
|---|---|
| ran it | 12 arms, 1,200 calls, 0 failed; N confirmed in every lane log |
| self-tests | `analysis.py --selftest` 9 pass |
| independent re-derivation | the shares were recomputed by a separate implementation: all 12 equal the analyser's (relative difference 0) |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| more threads → not more repeatable | non-increasing in N, each pass | A: 1, 1, 1, 1, 0.76, 0.12; B: 1, 1, 1, 1, 0.89, 0.06 | OK |
| more threads → faster calls | latency falls with N | 3.12 → 1.92 → 1.55 → 1.45 s, then flat | OK |

## Disagreements recorded, not resolved
- **N = 5:** pass A 75.6% against pass B 89.4%. Both are below 0.95, so the reading is unaffected. The size of the spread
  at fixed N is reported, not explained.
- **Why Qwen3 tolerates one more thread than Llama on both chips:** not known. Model size and matrix shapes are a guess,
  not tested.

## Blocked / needs a decision
None.

## What I could not verify
- **The latency comparison** was measured under laptop load. Bit-identity is not affected.

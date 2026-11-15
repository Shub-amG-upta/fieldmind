# nd module 9, amendment M9-S6c2 / operation map on the SM8650 with the fixed harness, model-sized cases included: report

## Status
DONE. Amendment M9-S6c2 (`reports/nd/m9_cause_prereg.md`, fixed `9675a47` before any run). The SM8650 twin of M9-30.
- **When:** 2026-11-15, 16:12–21:13 laptop time.
- **Board:** SM8650 `ab8f6592`. G's fixed #6a package (`pin-6afix-63ec5dac9`): tarball sha256 `95ee5545…`, 26 files
  equal to G's checksums, pushed to `/data/local/tmp/llm/nd_m3/pin-6afix` and equal by sha256 on the board.
- **Arms:** D_a, T1_a, T1_b, D_b (D = default 4 HVX threads, T1 = `GGML_HEXAGON_NHVX=1`), `test-backend-ops repeat
  -b HTP0 -r 10` per operation group, each capped at 45 min.

Operator test shapes with random inputs. No plant data, no energy figures. Data: `results/nd/m9_opaudit2_sm8650/` (raw
arm files; `summary.json` on the cases present in all four arms; `summary_new_cases.json` on the cases absent from
M9-S6c).

## Results
| | D_a | T1_a | T1_b | D_b |
|---|---|---|---|---|
| cases run (present in all four arms) | 5,239 | 5,239 | 5,239 | 5,239 |
| of these, new (absent from M9-S6c) | 410 | 410 | 410 | 410 |
| **nondeterministic cases** | **2** | **0** | **0** | **1** |

**The three nondeterministic cases, across all four arms:**

| case (MUL_MAT, 4096 × 14336) | D_a | T1_a | T1_b | D_b |
|---|---|---|---|---|
| q4_K weights, 8 rows | 1 of 10 runs differs, 84 of 131,072 bytes | identical | identical | identical |
| q5_K weights, 8 rows | 1 of 10, 90 bytes | identical | identical | identical |
| q2_K weights, 5 rows | identical | identical | identical | 1 of 10, 83 of 81,920 bytes |

- **Q4_0 weights** (the format our models use) were identical in every arm at 1, 2, 3, 4, 5, 8 and 512 rows.
- **Groups:**
  - MUL_MAT and MUL_MAT_ID complete in every arm (exit 0).
  - FLASH_ATTN_EXT partial in every arm:
    - at D, aborted (exit 134, `fastrpc_mmap failed`) after about 5,500 lines, at the same point as M9-30's SM8750
      abort, with a different message;
    - at T1, cut by the 45-minute cap (exit 124).
  - Element-wise group complete.
- By the rule, only cases present in all four arms are compared.

## Pre-registered reading (M9-S6c's rule)
**2, "threads explain it".**
1. **Operation map** = {MUL_MAT}: MUL_MAT has at least one nondeterministic case in both D arms.
2. **MUL_MAT is identical in both T1 arms.**

- **On the new cases only** (reported apart, as registered): the same reading. All three cases are new perf cases.
- **Expected (a guess, as M9-30's):** MUL_MAT's prefill-sized Q4_0 case varies at D and not at T1.
  - The reading (map, then threads) held.
  - The guessed case did not: the Q4_0 512-row case was identical. The varying ones are K-quant, few-row cases.

## What it means, in plain words
1. **On the SM8650, a single matrix multiply can vary on its own,** at the default 4 threads and never at 1 thread. This
   did not happen on the SM8750 (M9-30: 0 of 5,250).
2. **It is rare and does not repeat case by case.**
   - Each of the three cases differed in 1 run of 10, by under 100 bytes, in one D arm only, and was identical in the
     other D arm.
   - The reading holds at the operation level, as the rule is worded, not at the level of a single repeatable case.
3. **It is K-quant weights at 5 to 8 rows,** just above the 4 rows where llama.cpp switches the multiply to HMX
   (`HTP_MM_HMX_MIN_NROWS`). The Q4_0 cases that our models use did not vary.
4. **So it does not explain the model-level variation of our Q4_0 models,** which varies on every call at default
   threads. The model still varies far more than any single operation. It is a second, much rarer sign of the same
   thread-dependent race, visible without the model on v75 only.

## Verification
| step | result |
|---|---|
| ran it | 4 arms × 4 groups; MUL_MAT, MUL_MAT_ID and the element-wise group complete in every arm |
| self-tests | `bench.nd_opaudit` tests: 4 passed (`--common` / `--exclude-cases-in` added for this amendment, 3/3 mutations caught) |
| independent re-derivation | a plain search for `NONDETERMINISTIC` in the raw arm files (not the parser): D_a 2, T1_a 0, T1_b 0, D_b 1; equal to the parser's counts. Each case traced across all four arms by its full variable string (table above) |
| mutation check | done for the new parser options (above); the harness itself was checked in #6a |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| fewer threads → fewer nondeterministic cases | T1 ≤ D | T1 0 and 0; D 2 and 1 | OK |
| the prefill-sized Q4_0 multiply varies at D | > 0 | 0 in both D arms | not reproduced |

## Disagreements recorded, not resolved
- **SM8650 against SM8750:**
  - **SM8650:** single multiplies vary rarely (3 cases of 5,239, K-quants, few rows).
  - **SM8750:** none (0 of 5,250, M9-30).
  - Not explained. The two chips run different HTP libraries (v75 against v79).
- **Rare single-operation variation against every model call varying:** the model needs more than one operation run in
  isolation (M9-30's reading). Unchanged.

## Blocked / needs a decision
None.

## What I could not verify
- **Whether the three cases vary in a longer run.** 10 runs per case is too few to estimate a 1-in-10 rate.
- **The largest fused-attention perf cases,** which abort at D and are cut at T1.
- **Why K-quants and not Q4_0.** Not tested.

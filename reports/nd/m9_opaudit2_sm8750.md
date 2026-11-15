# nd module 9, amendment M9-30 / operation map on the SM8750 with the fixed harness, model-sized cases included: report

## Status
DONE. Amendment M9-30 (`reports/nd/m9_cause_prereg.md`, fixed `6ed90ec` before any run). It reruns M9-26 with the fixed
#6a harness, so the perf (model-sized) cases run.
- **When:** 2026-11-15, 07:58–11:33 laptop time.
- **Board:** SM8750 `1d9c8f40`. Package `pin-6afix` built from 63ec5dac9 (55dac3750 plus the harness fix), 26 files
  equal by sha256 at push.
- **Arms:** D_a, T1_a, T1_b, D_b (D = default 6 HVX threads, T1 = `GGML_HEXAGON_NHVX=1`), `test-backend-ops repeat -b HTP0
  -r 10` per operation group, each group capped at 30 min.

Operator test shapes with random inputs; no plant data; no energy figures. Data: `results/nd/m9_opaudit2_sm8750/`
(raw arm files, `summary.json` from `bench/nd_opaudit.py`).

## Results
| | D_a | T1_a | T1_b | D_b |
|---|---|---|---|---|
| cases run | 5,250 | 5,184 | 5,184 | 5,250 |
| of these, beyond M9-26's 4,814 eval cases | 436 | 370 | 370 | 436 |
| **nondeterministic cases** | **0** | **0** | **0** | **0** |
| failed cases | 0 | 0 | 0 | 0 |

- **MUL_MAT ran in full in every arm** (1,907 lines, rc 0): 1,010 cases run, 897 not supported. The perf list includes
  Q4_0, Q8_0 and F16 weights at **4096 × 14336 with 1, 2, 3, 4, 5, 8 and 512 activation rows**. The 512-row case is a
  prefill-sized multiply. **All are identical in 10 of 10 runs, at 6 threads and at 1.**
- **Groups that did not finish:**
  - FLASH_ATTN_EXT at D: aborts after 5,500 lines in both arms, at the same case, with the backend's own message "op
    does not fit into empty batch (vmem/tensor/buffer limit exceeded)" (a 65,536-entry attention perf case). 2,781 cases
    run before it.
  - FLASH_ATTN_EXT and the element-wise group at T1: cut by the 30-minute cap (rc 124), 14 and about 100 lines short.
  - By the registered rule these groups are partial, and only cases present in every arm are compared.

## Pre-registered reading
**4, "no variation at operation level":** no operation has a nondeterministic case in both D arms (none has one in any arm).
- **On the perf cases only** (reported apart, as registered): the same, 0 of 436 at D.
- **Expected (a guess):** the prefill-sized Q4_0 multiply varies at D and not at T1. **Did not hold.**

## What it means, in plain words
1. **Run alone, no operation varies, including the model-sized multiply at the default 6 threads.** Inside the model,
   every call at 6 threads varies (the pinned controls of M9-24 and M9-27: 0.2–5.8% bit-identical).
2. **So the variation needs something the single-operation test does not have.** Candidates, none tested here: fused
   operations (the model's multiplies are fused with adds, and several weights share one input); operations sent in
   batches and run back to back; the model's own shapes; real activations in place of random inputs. M9-31 (running)
   tests the first two.
3. **The registered wording of reading 4** ("the model-level variation needs the whole graph, not a single op") now
   stands on the model-sized cases too, with the limits below.

## Verification
| step | result |
|---|---|
| ran it | 4 arms × 4 groups; MUL_MAT and MUL_MAT_ID complete in every arm; 3 groups partial (above) |
| self-tests | `bench.nd_opaudit` tests: 3 passed (unchanged). Harness fix checked on the Mac CPU backend before the run: 1,907 MUL_MAT cases, rc 0 (before: 1,689, rc 139) |
| independent re-derivation | nondeterministic count by a plain search for `NONDETERMINISTIC` in the raw arm files (not the parser): 0 in each of the 4 files; equal to the parser's 0 |
| mutation check | not applicable to the run. The harness itself was checked in #6a (it reports a planted difference) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| the prefill-sized Q4_0 multiply varies at 6 threads | D > 0 | 0 of 10 runs differ, both D arms | not reproduced |

## Disagreements recorded, not resolved
- **Model level against operation level.** Every model call varies; no single operation does. Unexplained until M9-31
  or a replay of the model's own operation list says which ingredient is needed.

## Blocked / needs a decision
None.

## What I could not verify
- **That the harness would catch this fault if it occurred.** It compares 10 runs of one operation with pauses between
  them (inputs restored, outputs read back). A fault that needs back-to-back operations would not show.
- **The largest attention perf case,** which the backend refuses at 6 threads.

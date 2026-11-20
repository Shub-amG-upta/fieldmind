# nd module 9, amendment M9-26 / operation-level determinism map on the SM8750 (v79), task #6b: report

## Status
PARTIAL. Amendment M9-26 (`reports/nd/m9_cause_prereg.md`, fixed 2026-11-14 about 23:03, before any run), which applies
M9-S6c's readings unchanged. **Only the eval cases ran; every model-sized (perf) case is missing**, because the #6a
repeat harness crashes at the first perf case (see "Harness crash").
- **When:** 2026-11-15, 06:14–06:58 laptop time, after M9-27.
- **Board:** SM8750 `1d9c8f40`. Package `pin-6a` (#6a, patch 55dac3750 on 99b95488c), 26 files equal by sha256 at push.
- **Arms:** D_a, T1_a, T1_b, D_b (D = default 6 HVX threads, T1 = `GGML_HEXAGON_NHVX=1`); each runs
  `test-backend-ops repeat -b HTP0 -r 10` per operation group (MUL_MAT; FLASH_ATTN_EXT; MUL_MAT_ID; the element-wise and
  normalisation group).

Operator test shapes with random inputs; no plant data; no energy figures. Data: `results/nd/m9_opaudit_sm8750/`
(raw arm files and `summary.json` from `bench/nd_opaudit.py`).

## Results
| | D_a | T1_a | T1_b | D_b |
|---|---|---|---|---|
| cases run (identical or not) | 4,814 | 4,814 | 4,814 | 4,814 |
| **nondeterministic cases** | **0** | **0** | **0** | **0** |
| failed cases | 0 | 0 | 0 | 0 |

Per operation, D_a (the other arms are the same): MUL_MAT 904 run, 785 not supported; FLASH_ATTN_EXT 2,595 / 2,717;
MUL_MAT_ID 405 / 534; ROPE 287 / 183; CPY 138 / 462; ADD 78 / 76; CONT 72 / 6; MUL 69 / 73; SET_ROWS 55; RMS_NORM 51 / 0;
GET_ROWS 44 / 196; SCALE 4 / 3; and so on. **No case differed in any of its 10 runs, in any arm.**

## Harness crash
- **Every group ends with rc = 139 (segmentation fault)**, at the same case count in every arm (MUL_MAT 1,689; the four
  groups 10,671 lines together).
- **The 1,689 is the eval list.** The Mac's CPU backend (host build of the same patch) prints exactly the same 1,689
  MUL_MAT cases, in the same order, then crashes the same way. The repeat mode appends the perf cases after the eval
  cases (`make_test_cases_perf()`), so the crash is at the **first perf case**. Shubham found the same on the SM8650 and
  on Metal (TASKS, 06:46).
- **Where:** `lldb` on the Mac stops in `ggml_build_forward_expand` reading address 0x4, i.e. a null graph. No
  "not enough space" message is printed. Why the graph is null for a perf case is not found yet.
- **G's 06:40 note on the task board ("crash at exit") was wrong**; Shubham's reading (first perf case) is the right one.
- **Smaller gaps:** FLASH_ATTN_EXT's last eval line is cut off mid-print, and MUL_MAT_ID shows 939 of 945 (the last 6 lines
  missing), both consistent with output lost at the crash. Only cases present in every arm are compared (registered rule).

## Pre-registered reading
**4, "no variation at operation level":** the set of operations with a nondeterministic case in both D arms is empty.
- **Expected (a guess):** (1) with MUL_MAT and FLASH_ATTN_EXT in the map, then (2). **Did not hold.**
- **This reading covers the eval cases only.** The registered text says (4) "would mean the model-level variation needs
  the whole graph, not a single op". That conclusion is **not** supported here, because the cases most like the model
  never ran (next section).

## What it means, in plain words
1. **On test-backend-ops' eval shapes, every HTP operation is repeatable on the SM8750, at 6 threads and at 1.**
2. **Those shapes barely reach the code path where the model's variation enters.** The variation enters in the
   pipelined HMX matmul loop, used when there are more than 32 activation rows and the weights span several column
   chunks (prefill). Of the 61 identical Q4_0 MUL_MAT cases, 3 have more than 32 activation rows, and at most one
   (m = 576, n = 512, k = 576) is large enough for several chunks. The model's matrices (3,072 × 3,072 and larger, with
   prompts of 100+ tokens) are not in the eval list.
3. **So the operation map is still open.** The perf cases, which are model-sized, are exactly the ones the crash removed.

## Verification
| step | result |
|---|---|
| ran it | 4 arms × 4 groups; 4,814 cases per arm read; rc 139 in every group (harness crash, above) |
| self-tests | `tests/` for `bench.nd_opaudit`: 3 passed |
| independent re-derivation | nondeterministic count by a plain search for `differing_runs=[1-9]` in the raw arm files (not the parser): 0 in each of the 4 files; equal to the parser's 0 |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| MUL_MAT varies at 6 threads, not at 1 | D > 0, T1 = 0 | D 0, T1 0 (eval shapes only) | not reproduced at operation level |

## Disagreements recorded, not resolved
- **Model level vs operation level:** every model call at 6 threads varies (M9-24, M9-27 controls), while no eval-shape
  operation does. The likely reason is shape coverage (above), but that is **not tested**; it stays an explanation to
  check, not a finding.

## Blocked / needs a decision
- **Fix the #6a harness so the perf cases run**, then run them as a **new amendment** (the perf cases only, the same
  four arms). Both #6b and #6c need this. Options: (a) find and fix the null graph for perf cases; (b) add model-sized
  MUL_MAT cases (Q4_0, Llama 3B's shapes, n = 128) to the eval list instead.

## What I could not verify
- **Why the perf cases get a null graph.** Not debugged further (time box).
- **Whether the lost lines at each crash held results.** Missing cases are left out of the comparison by rule.

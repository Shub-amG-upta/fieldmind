# Agent-LLM half: run index

One row per run, as Gagan's `reports/nd/INDEX.md`. All data is committed on branch `fe-baseline` (results are
gitignored, so they are added with `git add -f`).
- **Data:** the boiler is synthetic, TEP is simulated, and Cranfield is a real rig.
- **Where it ran:** "Mac" = Gagan's 24 GB Mac (laptop replays); "NPU" = QIDK board, pinned llama.cpp `99b95488c`.
- **Status:** `kept`, `negative` (pre-registered and did not hold) or `running`.

| date | run | where | data folder / files | what | headline | status | report |
|---|---|---|---|---|---|---|---|
| 11-11 | echo on saved runs | laptop analysis of saved board runs | `results/benchmarks/*` (read only) | line-1 share over 44 dev run rows | the 3B picks line 1 on ≈ 0.97–1.00 of calls | kept | `reports/echo_saved.md` |
| 11-11 | echo vs scheduling | laptop | – | accuracy with and without the model | Cranfield 0.524 / 0.524 | kept | `reports/echo_stage1_sched.md` |
| 11-12 | echo replay, 3 precisions | Mac | `results/echo/` (replay rows) | 4-bit, 8-bit, 16-bit, original and shuffled lists | line 1: 0.991 / 0.913 / 0.922 | kept | `reports/echo_replay.md` |
| 11-12 | echo causes E1–E3 | Mac | `results/echo/scores/e1_ceiling.json`, `e2_vote.json`, `e3_hint.json` | retrieval ceiling, voting, hint | ceiling 0.611; voting and hint no gain | kept / negative | `reports/echo_causes_e1_e3.md` |
| 11-12 | echo causes E5–E8 | Mac | `results/echo/scores/*.json` | 8 models | best 0.419 vs line 1 0.401 | kept | `reports/echo_causes_e5_e8.md` |
| 11-12/13 | FaultExplainer F1, F2 | NPU SM8650 | `results/ext/faultexplainer_F1*.jsonl`, `_F2.jsonl` | outside system | no line-1 copy; favourite cause | kept | `reports/ext_faultexplainer_prereg.md` |
| 11-13 | FaultExplainer code baseline | laptop | `results/ext/faultexplainer_code_overlap*` | word-overlap baseline | 4 of 9 (chance 3.38) | kept | `reports/ext_faultexplainer_baseline_*.md` |
| 11-13 | FaultExplainer rerun, 2 threads | NPU SM8750 | `results/ext/fe_*`, `faultexplainer_rerun_*` | 4-bit and 8-bit, 0 garbage | top-3 4–5 of 9; no outcome fired | negative | `reports/ext_faultexplainer_prereg.md` (A2, A3) |
| 11-13 | hidden signal (exploratory) | Mac | `results/echo/scores/prior.json`, `relabel.json`, `L_pooled.json`, `R_*.json` | p(line 1) as a right/wrong signal | 4-bit near chance on set R (later not replicated) | kept (exploratory) | `reports/echo_hidden_signal_exploratory.md` |
| 11-13/14 | **4-bit vs 8-bit**, 6 models | Mac + NPU SM8750 + SM8650 | `results/echo/h_prior_*.jsonl`, `results/echo/scores/4bit_*.json` | the ranking signal at two precisions, MMLU, SQuAD | Llama 3B +0.072 / +0.085 / +0.085 | negative (not replicated); effect kept | `reports/echo_4bit_prereg.md` |
| 11-13 | fuel gauge 1 Hz under NPU load | NPU SM8750 | session log | current_now under load vs idle | −2,394 vs −2,506, no difference | kept (negative) | `NOTE_FOR_TA_FUEL_GAUGE.md` |
| 11-14 | **power probe** | NPU SM8650, SM8750 | `results/power_probe/` | fuel gauge vs all-core load | +0.0085 W, +0.030 W: FAIL | kept | `reports/power_probe_build.md` |
| 11-14 | NPU timing | NPU SM8650 | `results/npu_timing/` | ranking call vs one-word check | 3,825 vs 687 ms median | kept (no report yet) | – |
| 11-14 | **reading test, set H** | Mac, 5 arms | `results/echo/reading_list_*.jsonl`, `reading_per_case_*.jsonl` | forms without belief / example; one-word check | 8-bit reads: 0.805 vs code 0.789; one-by-one no gain for the 3B; Qwen 7B +0.065 | kept | `reports/reading_test_prereg.md` |
| 11-14 | **reading test, TEP (held out)** | Mac, 5 arms | `results/echo/*_tep.jsonl`, `scores/tep_all.txt` | H1–H5 | **H5 confirmed +0.319**; H1 partly; H2–H4 not | kept | `reports/reading_test_prereg.md` |
| 11-14 | reading test, Cranfield (not held out) | Mac, 5 arms | `results/echo/*_cranfield.jsonl`, `scores/cranfield_all.txt` | report only | no model reads it; H5 +0.382 | kept | `reports/reading_test_prereg.md` |
| 11-14 | **H5 on the NPU, TEP** (A5) | NPU SM8650 | `results/echo/reading_per_case_npu8650_*_tep.jsonl`, `scores/h5_npu8650_tep.json`, `RUNLOG_h5_npu.txt` | 4-bit vs 8-bit one-word check | **+0.234 [+0.178, +0.280]: holds** | kept | `reports/reading_test_prereg.md` (A5 result) |
| 11-14 | H5 on the NPU, set H | NPU SM8650 | `results/echo/reading_per_case_npu8650_q{4,8}_0.jsonl`, `scores/h5_npu8650_setH.json` | report only | +0.310 [+0.089, +0.570] | kept | same |
| 11-14 | **conclusion test** | NPU SM8650 | `results/echo/reading_*_npu8650_*_conc.jsonl`, `scores/conclusion_npu8650*.{json,txt}` | trend facts as conclusions | undetermined (−0.077, −0.013); post hoc family split | negative | `reports/conclusion_test_prereg.md` |
| 11-14 | **fuel-gauge power and energy** (advisor's instruction) | NPU SM8650 | `results/power_fg_sm8650/` | W4, W8, R4, R8, CW4 | *running* | running | `reports/power_fuelgauge_sm8650.md` |
| 11-14 | H5 on two more models (A6) | Mac | (on Gagan's Mac) | Qwen 7B, Llama 8B at 4-bit | *running per Gagan's M9-20 report; "agreed" not yet recorded* | running | `reports/reading_test_prereg.md` (A6) |
| – | H5 on the SM8750 (A5) | NPU SM8750 | – | Llama 3B | ready, not run | – | `HANDOFF_H5_NPU.md` |

**Handoffs:** `HANDOFF_READING_TEST.md` (Mac, sections 1–7), `HANDOFF_H5_NPU.md` (board), `HANDOFF_POWER_PROBE_SM8750.md`.

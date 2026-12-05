# bench

Everything that runs, measures or checks the agent and the board. Run modules from the repository root with
`.venv/bin/python -m bench.<name>`. Board scripts unset `PYTHONPATH` themselves.

## Agent benchmarks

| File | Purpose |
|---|---|
| `harness.py`, `evaluator.py` | Replay an episode tick by tick and score it (state, cause, evidence, actions, false positives, lead time). |
| `benchmark.py` | The board benchmark behind `scripts/benchmark.sh`: one folder per test name in `results/benchmarks/`. Guide: `docs/guides/BENCHMARK_GUIDE.md`. |
| `campaign.py`, `model_choice.py` | Multi-stage board campaigns and the model-choice rule. |
| `compare_runs.py`, `accuracy_table.py`, `episode_stats.py`, `realtime_summary.py` | Read and compare saved runs. |
| `replay_multi.py` | Replay saved model answers under different merge rules. |
| `band_calibration.py`, `band_sanity.py`, `belief_saturation.py`, `case_groups.py`, `notefact_coverage.py` | Calibration and diagnostics for the checks, bands and case library. |
| `validate_data.py` | Checks the generated episodes. |

## The board

| File | Purpose |
|---|---|
| `board.py` | Start and stop the `llama-server` lanes, chip temperature, lane speed, the list of allowed model files with their sha256 (`CANDIDATES`). |
| `board_preflight.py`, `probe_device.py` | Checks before a run: model, lane, NPU placement, libraries. A wrong flag falls back to the CPU silently, so run these first. |
| `board_sampler.py`, `board_sampler.sh`, `board_resources.py`, `board_session.sh` | Memory, temperature and process sampling on the board during runs. |
| `stage_monitor.py`, `stage_monitor_multi.py`, `live_display.py`, `display/` | Live views of a run (terminal and web). |
| `board_insights.py`, `soak_cache.py`, `time_single_hard.py` | Single-purpose measurements. |

## Model files

| File | Purpose |
|---|---|
| `build_candidate_gguf.sh` | The Q4_0 recipe: every matrix Q4_0, token embedding and output Q8_0, from the original 16-bit weights. |
| `build_sweep_models.sh`, `build_s168_models.sh`, `build_f16_s226.sh`, `build_f16_gemma3_1b.sh` | Builds for the model sweep and the weight-format comparison. |
| `gguf_types.py`, `token_count.py`, `tokenizers/` | Check that a file's tensors are pure Q4_0 or Q8_0, count tokens. |

Build records (Hugging Face source revisions, commands, sha256): `reports/nd/model_builds/`.

## bev-decider (System One)

`bev_convert.py`, `bev_calibrate.py`, `bev_conformance.py`, `bev_report.py`, `bev_savings_estimate.py`. Notes in
`docs/bev/`.

## The nondeterminism study (`nd_*.py`, `nd_*.sh`)

About 120 scripts, one per measurement module or registered run, named after it (for example `nd_s220.py` for
M9-S220). Common ones:

- `nd_repeat.py`: resend saved prompts word for word and compare reply pairs.
- `nd_decisions.py`: replay saved answers under each merge rule.
- `nd_probs.py`: per-token log-probabilities, to see where replies split.
- `nd_tune.py`: the odd-call counter used by the thread and setting sweeps.
- `nd_queue.sh`: runs a job list on a board with the hygiene checks.

Which script produced which result is recorded in `reports/nd/INDEX.md` and in each run's registration in
`reports/nd/m9_cause_prereg.md`.

## Standalone checks

`test_checks.py`, `test_envelope_logging.py`, `test_orchestrator.py` are scripts, not pytest files: run them as
`python bench/test_checks.py`. The pytest suite is `tests/`.

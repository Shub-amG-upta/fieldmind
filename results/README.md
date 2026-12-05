# results

Raw outputs of real runs. Nothing here is edited by hand after a run. Reports that interpret these files are in
`reports/`.

| Folder | What it holds |
|---|---|
| `benchmarks/` | Board benchmarks from `scripts/benchmark.sh`, one folder per test name: `test.json` (settings and every run), `RESULTS.md`, per-episode summaries, full replayable runs (`*.run.json.gz`), lane startup lines proving NPU or CPU placement, chip temperatures. `RUN_LOG.jsonl` and `RUN_LOG.md` list every run. |
| `nd/` | The nondeterminism study: one folder per registered run (`m9_s<number>_<chip>/` and earlier module folders such as `m1_repeat/`), with the replies, scores, lane logs and temperatures, plus the driver scripts (`run_m9_*.sh`). Index: `reports/nd/INDEX.md`. Registrations: `reports/nd/m9_cause_prereg.md`. |
| `baselines/` | Saved summary numbers of the single and multi-agent baselines. |
| `board/` | Early October model screening on the board (one folder per stage and model). |
| `board_aborted_20261003/` | The first board campaign, aborted on 3 Oct and never used. Its README says why. |
| `presentation_benchmark/` | Single agent against multi-agent on six episodes (one per family), for the presentation. |

Chip names in folder names: `sm8650` is the Snapdragon 8 Gen 3 board (Hexagon v75), `sm8750` the 8 Elite board (v79).

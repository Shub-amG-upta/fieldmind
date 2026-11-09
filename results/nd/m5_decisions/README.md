# m5_decisions — how far reply differences reach decisions (saved runs, no board)

All plant data is synthetic. Agent code ran on the laptop; only model calls ran on the board.
No energy figures.

| field | value |
|---|---|
| date (laptop) | 2026-11-09 16:07 +0530 |
| board | none for this module: re-reads saved runs |
| tool | `bench/nd_decisions.py` (branch `nd-paper`) |
| inputs | `results/benchmarks/bevideas_A1`, `A2`, `A3`, `A_meas`, `A_soak` — 10 dev episodes each, lockstep, merge rule `hybrid` (their `test.json`) |
| input runs' dates | A1 2026-10-19 15:26, A2 2026-10-19 19:27, A3 2026-10-21 03:43, A_soak 2026-10-21 04:53, A_meas 2026-10-21 05:50 (+0530, from `test.json`) |
| input runs' repo commit | A1, A2 `41e2bd0`; A3, A_meas, A_soak `4c527f8` (no change under `fieldmind/` between them) |
| input runs' lanes | NPU Llama-3.2-3B-Instruct-Q4_0-pure-embq8 (29/29 layers on HTP0); CPU gemma-3-1b-it-qat-Q4_0-pure-embq8; bev-decider-0.4B-backbone-Q8_0 **loaded on HTP0** but never called (0 jobs) |
| input runs' llama.cpp build, GGUF sha256 | **not recorded in the saved runs** (pinned build by project rule; not verified from the files) |
| chip temperature | per episode in each input run's RESULTS.md; this module ran no model |

## Files
- `command.txt` — the exact command
- `summary.txt` — its printed output (summary and per-arm group top-1)
- `ticks.json.gz` — the full output, one row per (episode, tick) with every level per rule

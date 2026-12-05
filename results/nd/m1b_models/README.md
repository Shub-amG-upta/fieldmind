# m1b_models — repeat test (A1) on 3 more models, NPU and CPU lanes, pinned build

All plant data behind these prompts is synthetic. Only model calls run on the board; no agent code is involved.
No energy figures. The saved-set replay check (`nd_repeat fidelity`) does not apply here: the saved replies
come from Llama 3B, so for these models there is nothing to replay against.

| field | value |
|---|---|
| date (laptop) | 2026-11-09 22:54 to 2026-11-10 05:04 +0530 |
| board serial | `ab8f6592` (SM8650) |
| build | 99b95488c (pinned, same board package as m1) |
| models (board `sha256sum` = `bench.board.CANDIDATES`, checked by `bench.board start` at every start) | Qwen3-1.7B-Q4_0-pure-embq8.gguf `4a4ebf10354822c45dfa38b9248a42a59ebae53c0ad992147b881dd7ed09c56c`; gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf `3a229fece56839877093042f0699939d9c4a65691dda81999f80ff27dae2cc5f`; Qwen2.5-0.5B-Instruct-Q4_0-pure-embq8.gguf `00d3bb3f9210f132ef246cc5db2a7d8c9f8b63785679a95aef3558875b50e341` |
| requests | `reports/data/nd_requests.json` (the same 100 dev requests as m1), 5 repeats per session, 2 sessions per lane |
| lane flags | as m1 (full commands in `*.start.txt`) |
| NPU confirmation (every NPU session's lane log) | Qwen3 29/29 layers, HTP0 model buffer 1071.77 MiB; gemma 27/27, 680.82 MiB; Qwen2.5 25/25, 330.17 MiB; output layer offloaded in all 6 |
| other load | one lane at a time (`bench.board stop` after every session) |
| cooling rule | as m1: at least 10 min since the last session and `cpu_max_c` ≤ 35.1 °C before every session |
| laptop | `caffeinate -dimsu` for the whole run; on battery (100% to about 60%), lid open; no sleep pauses or USB resets |
| driver and exact commands | `run_a1.sh`, `driver.log`, `commands.txt` |

## Sessions
Chip temperature is °C (cpu max / npu max). The before reading is taken after the cooling check; for Qwen3 NPU s2
it was 35.2, just over the 35.1 that passed the check a few seconds earlier.

| model | lane | session | server started | chip before | chip after | median s / call | sha256 |
|---|---|---|---|---|---|---|---|
| Qwen3-1.7B | npu | s1 | 22:54:10 | 30.2 / 29.7 | 74.0 / 72.2 (23:11:56) | 2.05 | 4a4ebf10 |
| Qwen3-1.7B | npu | s2 | 23:22:28 | 35.2 / 34.7 | 74.0 / 72.2 (23:40:20) | 2.08 | 4a4ebf10 |
| Qwen3-1.7B | cpu | s1 | 23:50:52 | 34.5 / 33.9 | 76.8 / 66.8 (00:39:28) | 5.71 | 4a4ebf10 |
| Qwen3-1.7B | cpu | s2 | 00:50:00 | 31.8 / 30.8 | 77.1 / 66.8 (01:36:04) | 5.42 | 4a4ebf10 |
| gemma-3-1b-it-qat | npu | s1 | 01:46:35 | 31.4 / 30.8 | 64.7 / 61.7 (01:57:29) | 1.23 | 3a229fec |
| gemma-3-1b-it-qat | npu | s2 | 02:08:01 | 31.0 / 30.5 | 65.9 / 63.3 (02:18:45) | 1.22 | 3a229fec |
| gemma-3-1b-it-qat | cpu | s1 | 02:29:16 | 31.6 / 30.8 | 77.1 / 66.0 (02:54:35) | 3.00 | 3a229fec |
| gemma-3-1b-it-qat | cpu | s2 | 03:05:07 | 32.4 / 30.8 | 76.4 / 65.6 (03:30:15) | 2.98 | 3a229fec |
| Qwen2.5-0.5B-Instruct | npu | s1 | 03:40:46 | 31.4 / 30.8 | 58.5 / 55.6 (03:50:22) | 1.09 | 00d3bb3f |
| Qwen2.5-0.5B-Instruct | npu | s2 | 04:00:54 | 31.0 / 30.5 | 58.5 / 56.0 (04:10:37) | 1.10 | 00d3bb3f |
| Qwen2.5-0.5B-Instruct | cpu | s1 | 04:21:09 | 31.8 / 30.8 | 75.6 / 65.6 (04:37:19) | 1.90 | 00d3bb3f |
| Qwen2.5-0.5B-Instruct | cpu | s2 | 04:47:50 | 31.4 / 30.8 | 75.6 / 65.6 (05:03:56) | 1.89 | 00d3bb3f |

All times are laptop time (2026-11-09 to 2026-11-10). 6,000 / 6,000 calls ok.

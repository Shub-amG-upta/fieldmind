# m8_public — MMLU repeat test (A2, A3), NPU and CPU lanes, pinned build

Public questions, not plant data. Only model calls run on the board. No energy figures. Complete: all 4 models, both lanes, 2 sessions each (the last 9 sessions ran 2026-11-11 05:07–07:52).

| field | value |
|---|---|
| date (laptop) | 2026-11-10 05:09 to 08:26 +0530 |
| board serial | `ab8f6592` (SM8650) |
| build | 99b95488c (pinned) |
| models | Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf `5aa3ece50ab33d09a7181888a75f8755f924c662dc99626e7f45440adfeadcdb`; Qwen3-1.7B-Q4_0-pure-embq8.gguf `4a4ebf10354822c45dfa38b9248a42a59ebae53c0ad992147b881dd7ed09c56c` (board `sha256sum` checked by `bench.board start` at every start) |
| requests | `reports/data/nd_public_requests.json`: 300 MMLU test questions (hendrycks/test, MIT; data.tar sha256 `bec563ba…`), seed 0, drawn before any run; zero-shot template; grammar `root ::= "A" \| "B" \| "C" \| "D"`; cap 4; temperature 0, seed 0, `cache_prompt` false. Prompts are 81–781 tokens (median 126.5, Llama tokenizer); every reply is 2 tokens |
| reps | 5 per session, 2 sessions per lane |
| lane flags | as m1 (full commands in `*.start.txt`) |
| NPU confirmation | every NPU lane log: 29/29 layers offloaded, output layer included |
| cooling rule | as m1 (at least 10 min and `cpu_max_c` ≤ 35.1 °C) |
| laptop | `caffeinate -dimsu`, on battery with the lid open; no sleep pauses or USB resets |
| driver, commands | `run_a2.sh` (started by a waiter after A1 ended), `hard_stop.sh` (09:00), `driver.log`, `commands.txt` |

## Sessions
| model | lane | session | server started | chip before | chip after | median s / call | calls | sha256 |
|---|---|---|---|---|---|---|---|---|
| Llama-3.2-3B-Instruct | npu | s1 | 05:09:56 | 35.1 / 33.9 | 68.2 / 67.2 (05:19:00) | 0.32 | 1500 | 5aa3ece5 |
| Llama-3.2-3B-Instruct | npu | s2 | 05:29:32 | 31.2 / 30.5 | 68.2 / 67.5 (05:38:33) | 0.32 | 1500 | 5aa3ece5 |
| Llama-3.2-3B-Instruct | cpu | s1 | 05:49:05 | 31.6 / 30.5 | 74.0 / 64.1 (06:29:16) | 1.28 | 1500 | 5aa3ece5 |
| Llama-3.2-3B-Instruct | cpu | s2 | 06:39:48 | 31.4 / 30.8 | 73.6 / 64.1 (07:19:49) | 1.28 | 1500 | 5aa3ece5 |
| Qwen3-1.7B | npu | s1 | 07:30:21 | 31.0 / 30.5 | 55.8 / 54.4 (07:37:58) | 0.27 | 1500 | 4a4ebf10 |
| Qwen3-1.7B | npu | s2 | 07:48:30 | 31.4 / 30.5 | 56.2 / 54.8 (07:56:11) | 0.27 | 1500 | 4a4ebf10 |
| Qwen3-1.7B | cpu | s1 | 08:06:43 | 31.0 / 30.5 | 73.6 / 64.1 (08:26:29) | 0.62 | 1500 | 4a4ebf10 |

| Qwen2.5-0.5B-Instruct | cpu | s1 | 11-11 07:28 | 30.6 / 29.7 | 74.0 / 64.1 (07:34:53) | 0.21 | 1500 | 00d3bb3f |
| Qwen2.5-0.5B-Instruct | cpu | s2 | 11-11 07:45 | 31.0 / 30.5 | 74.0 / 63.7 (07:52:07) | 0.21 | 1500 | 00d3bb3f |
| Qwen2.5-0.5B-Instruct | npu | s1 | 11-11 07:00 | 32.1 / 31.2 | 50.4 / 49.0 (07:03:37) | 0.11 | 1500 | 00d3bb3f |
| Qwen2.5-0.5B-Instruct | npu | s2 | 11-11 07:14 | 31.2 / 29.7 | 50.4 / 48.6 (07:17:40) | 0.11 | 1500 | 00d3bb3f |
| Qwen3-1.7B | cpu | s2 | 11-11 05:07 | 32.5 / 32.4 | 75.6 / 66.4 (05:27:57) | 0.64 | 1500 | 4a4ebf10 |
| gemma-3-1b-it-qat | cpu | s1 | 11-11 06:13 | 31.0 / 30.8 | 75.6 / 66.4 (06:26:26) | 0.41 | 1500 | 3a229fec |
| gemma-3-1b-it-qat | cpu | s2 | 11-11 06:36 | 32.8 / 31.2 | 74.4 / 65.6 (06:49:33) | 0.41 | 1500 | 3a229fec |
| gemma-3-1b-it-qat | npu | s1 | 11-11 05:38 | 32.4 / 31.2 | 56.2 / 54.4 (05:45:35) | 0.26 | 1500 | 3a229fec |
| gemma-3-1b-it-qat | npu | s2 | 11-11 05:56 | 32.0 / 30.5 | 56.2 / 54.4 (06:03:18) | 0.26 | 1500 | 3a229fec |

Times before 2026-11-10 08:30 are from the first night. Later rows (date shown) ran from `bench/nd_queue.sh` (`results/nd/queue_2026-11-10.jobs`); all laptop time.

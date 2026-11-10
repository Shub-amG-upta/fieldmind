# m8_public — MMLU repeat test (A2, A3), NPU and CPU lanes, pinned build

Public questions, not plant data. Only model calls run on the board. No energy figures. Partial: Llama 3B and
Qwen3-1.7B were run; Qwen3's CPU s2, gemma-3-1b and Qwen2.5-0.5B were not, because no session starts after the
human's time limit (board free by 09:00, last start 08:15).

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

All times are laptop time, 2026-11-10.

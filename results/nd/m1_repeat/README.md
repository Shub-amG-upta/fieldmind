# m1_repeat — repeat test, Llama 3.2 3B, NPU and CPU lanes, pinned build

All plant data behind these prompts is synthetic. Only model calls run on the board; no agent
code is involved. No energy figures.

| field | value |
|---|---|
| date (laptop) | 2026-11-09, start 16:30 +0530 |
| board serial | `ab8f6592` (`ro.soc.model` SM8650) |
| build | `llama-server --version`: build 11371, commit 99b95488c (board) |
| model | Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf, sha256 `5aa3ece50ab33d09a7181888a75f8755f924c662dc99626e7f45440adfeadcdb` (board `sha256sum` = `bench.board.CANDIDATES`) |
| requests | `reports/data/nd_requests.json` (100 dev requests, seed 0), 5 repeats per session |
| lane flags | NPU: `-c 4096 -np 1 --device HTP0 -ngl 99 -fit off --cache-ram 0 -lv 4`; CPU: `-c 4096 -np 1 --device none -ngl 0 -t 6 -fit off --cache-ram 0 -lv 4` (full commands in `*.start.txt`) |
| other load | one lane at a time: the other lane and bev-decide stopped (`pgrep` empty before s1) |
| NPU confirmation | `npu_s1.lane.log`: 29/29 layers offloaded incl. output layer, HTP0 model buffer 1911.90 MiB, n_slots 1, n_ctx_slot 4096, tensor types f32 58 / q4_0 196 / q8_0 1 |
| cooling rule (DESIGN, set before s1) | at least 10 min between sessions and until `cpu_max_c` is within 3 °C of the first reading of the day (32.1 °C at 16:30:14) |
| exact commands | `commands.txt` |

## Sessions
| session | lane | server started (laptop) | chip before (cpu/npu max °C) | chip after | file |
|---|---|---|---|---|---|
| s1 | npu | 2026-11-09 16:30:15 (calls 16:31–17:18) | 32.1 / 31.6 | 67.4 / 64.8 (17:18:54) | `npu_s1.jsonl` |
| s2 | npu | 2026-11-09 17:30:07 (calls 17:30–17:55), after a 10.7 min gap that reached 32.4 °C | 31.4 / 30.8 | 67.8 / 65.2 (17:55:29) | `npu_s2.jsonl` |

Chip temperature is also logged before every pass in each JSONL row (`chip_before`).

## Incidents
- **s1: the laptop went to sleep during the run** (on battery; `pmset -g log` shows sleep from about
  16:47 to 17:03, repeated maintenance sleeps). The client paused; no call failed (500 / 500 ok). The
  chip cooled during the pause: `cpu_max_c` before each pass 32.9, 65.5, 55.4, 67.8, 68.2. From
  about 17:06 `caffeinate -i -w <pid>` kept the system awake; every later run is wrapped in
  `caffeinate -i`. s1 is kept and labelled; its idle gaps are an uncontrolled condition.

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
| s1 | cpu | 2026-11-09 18:07:17 (calls 18:07–19:25), after a cooling wait that reached 31.4 °C; the reading taken at lane start was 35.6 / 30.5, and the first pass's `chip_before` was 32.8 / 32.0 | 35.6 / 30.5 | 77.5 / 67.2 (19:25:22) | `cpu_s1.jsonl` |
| s2 | cpu | 2026-11-09 19:41:07 (calls 19:43–21:39, with laptop sleep); **incomplete: 313 / 500, USB reset** | 31.0 / 30.8 | not read (board unreachable) | `cpu_s2.jsonl` |
| s3 | cpu | 2026-11-09 21:54:01 (calls 21:54–22:05, mains power, `caffeinate -is`); **incomplete: 74 / 500, USB reset** | 31.8 / 30.8 | not read (board unreachable) | `cpu_s3.jsonl` |

Chip temperature is also logged before every pass in each JSONL row (`chip_before`).

## Incidents
- **s1: the laptop went to sleep during the run** (on battery; `pmset -g log` shows sleep from about
  16:47 to 17:03, repeated maintenance sleeps). The client paused; no call failed (500 / 500 ok). The
  chip cooled during the pause: `cpu_max_c` before each pass 32.9, 65.5, 55.4, 67.8, 68.2. From
  about 17:06 `caffeinate -i -w <pid>` kept the system awake; every later run is wrapped in
  `caffeinate -i`. s1 is kept and labelled; its idle gaps are an uncontrolled condition.
- **cpu s2: the laptop slept again, then the USB link reset, so the session is incomplete.** The server
  started at 19:41:07 after a cooling wait (chip 31.0 / 30.8 °C at 19:41:05). The laptop was on battery,
  and `caffeinate -i` was running, but `pmset -g log` shows Maintenance Sleep from about 19:41 with brief
  DarkWakes about every 2 min. Each pass of 100 calls took 37–40 min instead of about 13; the per-call
  median was unchanged (7.7–7.8 s). At 21:39:59 the client got `RemoteDisconnected`. adb showed a new
  transport id with the port forwards gone, the board had not rebooted (uptime 5:13), and the server had
  logged `cancel task` for the call in flight. A minute later adb lost the board completely. Kept:
  **313 ok calls (passes 0–2 complete, pass 3 calls 0–12)**, none failed before the disconnect. No
  after-temperature: the board was unreachable. The lane log was saved at 21:53 after adb came back
  (`cpu_s2.lane.log`): 314 `stop processing` lines, which is 313 completed calls plus the one cancelled at the reset.
  The server was still running and was stopped then. The cause of the USB reset is
  unknown. s2 is not resumed: a new server start would be a new session.
- **cpu s3: the USB link reset again after 74 calls (22:05:39), with the laptop awake on mains power.** No
  sleep in `pmset -g log`; adb came back with a new transport id (9 to 10); the board had not rebooted. Board
  logcat (`board_logcat_usb_thermal.txt`) shows `adbd: USB event: FUNCTIONFS_DISABLE` at board 21:04:42
  (laptop about 22:05:39). Kept: 74 ok calls, pass 0 calls 0-73. The cause is unknown.
- **The first reset (cpu s2, laptop about 21:40) looks physical on the board side:** logcat shows
  `USB_STATE=DISCONNECTED` and the PHY's available current going from 900 to 100 mA, then back to connected.
  The laptop switched from battery to mains power in the same window. Whether plugging in the charger
  caused it was not tested.
- **The CPU lane throttles. This was not visible in the pass-level readings.** Logcat holds 4,248 thermal-service
  events where a CPU sensor reaches 95 °C (severity 3), from the start of the buffer (board 19:34, laptop about 20:35,
  CPU s2) to the s3 drop. There are none in board 20:40-20:49, while the lane sat idle after the first reset.
  In s3, which ran without sleep pauses, there were about 1,100-1,300 per 10 min. `chip_before` is read only once
  per pass, between passes, and showed at most 79.5 °C, so it misses these peaks. Whether the second USB reset
  is linked to the heat was not tested (unknown). Earlier CPU s1 events are outside the logcat buffer.
- Board clock: board 21:05:59 = laptop 22:06:56 (board 1 h 0 min 57 s behind, year 2023), read at 22:06.
- **cpu s4 (2026-11-11 09:26–10:48, after the board reboot of 2026-11-10 about 11:44): internally identical, but a
  different reply set from s1–s3.** Within s4: 0 / 1,000 pairs differ. All CPU sessions together: 1,110 / 8,944 pairs,
  25 / 100 requests, every differing pair being s4 against s1–s3. s1–s3 (2026-11-09, before the reboot) agree completely.
  The lane start-up logs of s1 and s4 match line for line (build 11371 / 99b95488c, 6 threads, `CPU_REPACK` buffer
  1,911.23 MiB). The NPU had produced 19 of s4's 25 differing replies, and 20 of s1's, at some point in m1. **Hypothesis
  (not tested): the CPU lane's temperature-0 reply set is fixed per board boot.** s5 (same boot) is the next check; a reboot
  followed by another session is the direct test. GSM8K fits it so far: both of its CPU sessions ran after the reboot and
  match, apart from s1's transient (`results/nd/m8b_gsm8k/NOTE_cpu_varies.md`).
- **cpu s5 (2026-11-11 10:58–12:20, same boot as s4): identical to s4.** s4 + s5: 0 / 4,500 pairs. s1–s3: 0 / 3,509.
  The same 25 requests differ between the two groups. Within a board boot the CPU lane is exactly repeatable across server
  restarts; across the reboot it is a different reply set. The boot is confounded with the date and the board's uptime; a
  reboot followed by a session on the same day is the direct test (asked, not yet run).
- **Reboot test, expected outcome stated before the reboot (2026-11-11, human OK "sure keep running on the board"):** reboot the
  board, then CPU session s6 (same 100 requests, 5 repeats) and a CPU probe. If s6 differs from s4/s5 on some requests, that
  supports "the CPU lane's reply set is fixed per board boot". If s6 equals s4/s5 on every request, the reboot is not the cause,
  and the s1–s3 vs s4/s5 difference came from something else (date, uptime, or an unknown).
- **Reboot test result (first pass of s6, all 100 requests; board rebooted at 15:42, s6 started 15:43):** s6 equals s1 on
  **100 / 100** requests and differs from s4 on 25, exactly the 25 where s1 and s4 differ. Boot 1 (s1–s3) and boot 3 (s6) give
  answer set X; boot 2 (s4–s5) gives answer set Y. So the CPU lane's temperature-0 answers are fixed within a boot and can
  change at a reboot, and the observed sets so far are two. Supports the per-boot hypothesis; date or uptime drift does not
  explain a return to X. Which boot-time state selects the set is unknown. Details: `reboot_test.txt`; s6 and the CPU probe
  (m4 cpu s2) continue.
- **CPU probe after the reboot (m4 `cpu_s2`, boot 3, 17:17–18:46):** within the boot, 100% bit-identical log-probabilities
  across calls (3,363 identical-prefix positions), 0 / 1,000 pairs differ, 0 far-off calls. **Against the boot-2 probe
  (`cpu_s1`), same prompts, pass 0:** identical token sequence on 75 / 100 prompts; at the positions both share, the chosen
  token's log-probability is bit-identical at only 18 / 2,939, with a median gap of 0.0042 nats where it differs. The CPU's
  arithmetic is fixed within a boot and slightly different between boots, by about 0.004 nats per token (the NPU's per-call
  jitter is about 0.010). That is enough to flip near-ties, which matches the 25 differing replies. Which boot-time choice
  (thread placement, memory layout, kernel path) differs is not tested.

# Benchmark `laya_es_tep_board`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml,configs/tep.yaml,configs/laya_board.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `laya-7b928d8-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. Plant data: simulated (Tennessee Eastman Process, Rieth et al. 2017).

bev ideas switches: `explain=on,clear_skip=on`. Laya on llama-server on npu. bev idea calls: answered by Laya on llama-server (failed = no answer, which makes the run invalid and is not kept; rejected = refused by the gate's check). used = an answer that changed what the agent did; shadow = asked and only logged. Decode tokens per tick: answer tokens written by every model per tick (bev writes none).

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | bev idea calls / failed / rejected | bev used / shadow | decode tokens per tick | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tep_board_F01_r1 | 1 | 2026-11-08 12:31 | 319 | 681 | 322 / 0 / 0 | 325 / 0 | 9.87 | 0 | 285,909 | 0.22 | 0.00 | 0.22 | 0.98 | – | – | – | 5080 | 773 | 42.8 → 61.7 | 405.7 / 251.3 / 149.8 | 585 / 1574 / 265 |
| tep_board_F02_r1 | 1 | 2026-11-08 12:43 | 319 | 630 | 296 / 0 / 0 | 300 / 0 | 8.58 | 0 | 232,127 | 0.17 | 0.59 | 0.17 | 0.98 | – | – | – | 4351 | 625 | 45.3 → 62.1 | 368.0 / 84.0 / 126.1 | 584 / 1563 / 255 |
| tep_board_F03_r1 | 1 | 2026-11-08 12:46 | 319 | 147 | 39 / 0 / 0 | 48 / 0 | 2.46 | 0 | 39,950 | 0.00 | 0.00 | 0.00 | 1.00 | – | – | – | 1554 | 106 | 45.7 → 59.0 | 93.8 / 26.3 / 7.4 | 540 / 1536 / 164 |
| tep_board_F04_r1 | 1 | 2026-11-08 12:50 | 319 | 299 | 110 / 0 / 0 | 149 / 0 | 4.40 | 0 | 76,039 | 0.79 | 0.67 | 0.79 | 0.95 | – | – | – | 2167 | 207 | 46.7 → 61.7 | 176.2 / 27.0 / 26.9 | 549 / 1536 / 205 |
| tep_board_F05_r1 | 1 | 2026-11-08 13:05 | 319 | 685 | 321 / 0 / 0 | 328 / 0 | 10.11 | 0 | 270,600 | 0.00 | 0.00 | 0.00 | 0.96 | – | – | – | 4995 | 768 | 45.9 → 64.0 | 408.1 / 305.8 / 144.2 | 587 / 1572 / 266 |
| tep_board_F06_r1 | 1 | 2026-11-08 13:19 | 319 | 668 | 317 / 0 / 0 | 321 / 0 | 9.41 | 0 | 281,944 | 0.43 | 0.82 | 0.43 | 1.00 | – | – | – | 5108 | 776 | 45.5 → 62.9 | 408.4 / 180.5 / 146.3 | 587 / 1568 / 266 |
| tep_board_F07_r1 | 1 | 2026-11-08 13:36 | 319 | 696 | 327 / 0 / 0 | 332 / 0 | 10.57 | 0 | 314,278 | 0.09 | 0.00 | 0.09 | 0.94 | – | – | – | 5445 | 888 | 45.3 → 63.3 | 420.4 / 527.0 / 157.4 | 587 / 1578 / 269 |
| tep_board_F08_r1 | 1 | 2026-11-08 13:50 | 319 | 634 | 296 / 0 / 0 | 299 / 0 | 9.39 | 0 | 264,750 | 0.01 | 0.38 | 0.01 | 0.98 | – | – | – | 5287 | 748 | 45.5 → 62.4 | 369.8 / 448.9 / 131.6 | 581 / 1585 / 258 |
| tep_board_F09_r1 | 1 | 2026-11-08 13:53 | 319 | 149 | 39 / 0 / 0 | 48 / 0 | 2.50 | 0 | 41,427 | 0.00 | 0.00 | 0.00 | 1.00 | – | – | – | 1639 | 110 | 46.1 → 59.4 | 93.9 / 26.4 / 8.5 | 538 / 1538 / 187 |
| tep_board_F10_r1 | 1 | 2026-11-08 13:59 | 319 | 404 | 175 / 0 / 0 | 180 / 0 | 6.00 | 0 | 115,462 | 0.00 | 0.00 | 0.00 | 0.82 | – | – | – | 3712 | 318 | 46.3 → 62.5 | 225.9 / 89.3 / 60.2 | 557 / 1559 / 227 |
| tep_board_F11_r1 | 1 | 2026-11-08 14:06 | 319 | 388 | 153 / 0 / 0 | 162 / 0 | 6.36 | 0 | 109,499 | 0.00 | 0.00 | 0.00 | 0.90 | – | – | – | 3094 | 329 | 46.1 → 62.8 | 218.1 / 160.8 / 56.0 | 558 / 1559 / 224 |
| tep_board_F12_r1 | 1 | 2026-11-08 14:20 | 319 | 655 | 310 / 0 / 0 | 319 / 0 | 9.13 | 0 | 259,264 | 0.59 | 0.15 | 0.59 | 1.00 | – | – | – | 4849 | 719 | 46.5 → 62.1 | 388.0 / 143.1 / 140.0 | 584 / 1568 / 265 |
| tep_board_F13_r1 | 1 | 2026-11-08 14:28 | 319 | 418 | 175 / 0 / 0 | 184 / 0 | 6.53 | 0 | 157,369 | 0.00 | 0.00 | 0.00 | 0.98 | – | – | – | 4781 | 435 | 46.1 → 62.5 | 253.3 / 186.3 / 74.1 | 562 / 1575 / 235 |
| tep_board_F14_r1 | 1 | 2026-11-08 14:37 | 319 | 465 | 209 / 0 / 0 | 212 / 0 | 6.42 | 0 | 157,612 | 0.55 | 0.08 | 0.55 | 0.98 | – | – | – | 3672 | 445 | 46.5 → 62.9 | 270.9 / 55.2 / 80.8 | 566 / 1564 / 241 |
| tep_board_F15_r1 | 1 | 2026-11-08 14:41 | 319 | 154 | 42 / 0 / 0 | 49 / 0 | 2.57 | 0 | 42,093 | 0.00 | 0.00 | 0.00 | 1.00 | – | – | – | 1514 | 113 | 45.9 → 59.7 | 98.9 / 26.7 / 8.1 | 539 / 1537 / 164 |
| tep_board_F16_r1 | 1 | 2026-11-08 14:47 | 319 | 393 | 177 / 0 / 0 | 190 / 0 | 5.51 | 0 | 112,464 | 0.69 | 0.38 | 0.69 | 0.96 | – | – | – | 3193 | 327 | 46.7 → 62.9 | 229.1 / 27.2 / 64.2 | 557 / 1538 / 235 |
| tep_board_F17_r1 | 1 | 2026-11-08 14:53 | 319 | 281 | 114 / 0 / 0 | 124 / 0 | 4.42 | 0 | 79,138 | 0.57 | 0.89 | 0.57 | 0.97 | – | – | – | 3118 | 232 | 44.8 → 62.1 | 159.2 / 83.7 / 42.0 | 550 / 1562 / 224 |
| tep_board_F18_r1 | 1 | 2026-11-08 15:02 | 319 | 437 | 197 / 0 / 0 | 205 / 0 | 6.74 | 0 | 180,727 | 0.16 | 0.33 | 0.16 | 1.00 | – | – | – | 4935 | 502 | 46.1 → 64.0 | 262.1 / 331.4 / 87.1 | 564 / 1573 / 239 |
| tep_board_F19_r1 | 1 | 2026-11-08 15:12 | 319 | 487 | 215 / 0 / 0 | 230 / 0 | 6.99 | 0 | 148,183 | 0.56 | 0.17 | 0.56 | 0.97 | – | – | – | 3891 | 447 | 44.9 → 62.5 | 298.0 / 26.9 / 92.3 | 569 / 1537 / 246 |
| tep_board_F20_r1 | 1 | 2026-11-08 15:18 | 319 | 360 | 142 / 0 / 0 | 152 / 0 | 5.50 | 0 | 116,043 | 0.38 | 0.44 | 0.38 | 0.95 | – | – | – | 3608 | 330 | 46.7 → 61.7 | 221.6 / 81.8 / 54.2 | 559 / 1568 / 230 |
| tep_board_N_r1 | 1 | 2026-11-08 15:22 | 319 | 143 | 37 / 0 / 0 | 46 / 0 | 2.41 | 0 | 39,289 | – | – | – | 1.00 | – | – | 6.27 | 1494 | 105 | 46.7 → 59.0 | 92.8 / 26.6 / 7.7 | 542 / 1537 / 164 |
| tep_board_N_r2 | 1 | 2026-11-08 15:24 | 319 | 98 | 11 / 0 / 0 | 11 / 0 | 2.30 | 0 | 27,570 | – | – | – | 0.79 | – | – | 5.33 | 1414 | 84 | 46.1 → 60.1 | 66.1 / 78.8 / 2.1 | 525 / 1571 / 168 |

## bev ideas per episode

| episode | run | idea | calls | failed | rejected | used | shadow | other counters |
|---|---|---|---|---|---|---|---|---|
| tep_board_F01_r1 | 1 | clear_skip | 0 | 0 | 0 | 3 | 0 | – |
| tep_board_F01_r1 | 1 | explain | 322 | 0 | 0 | 322 | 0 | over_limit 0 |
| tep_board_F02_r1 | 1 | clear_skip | 0 | 0 | 0 | 4 | 0 | – |
| tep_board_F02_r1 | 1 | explain | 296 | 0 | 0 | 296 | 0 | over_limit 0 |
| tep_board_F03_r1 | 1 | clear_skip | 0 | 0 | 0 | 9 | 0 | – |
| tep_board_F03_r1 | 1 | explain | 39 | 0 | 0 | 39 | 0 | over_limit 0 |
| tep_board_F04_r1 | 1 | clear_skip | 0 | 0 | 0 | 39 | 0 | – |
| tep_board_F04_r1 | 1 | explain | 110 | 0 | 0 | 110 | 0 | over_limit 0 |
| tep_board_F05_r1 | 1 | clear_skip | 0 | 0 | 0 | 7 | 0 | – |
| tep_board_F05_r1 | 1 | explain | 321 | 0 | 0 | 321 | 0 | over_limit 0 |
| tep_board_F06_r1 | 1 | clear_skip | 0 | 0 | 0 | 4 | 0 | – |
| tep_board_F06_r1 | 1 | explain | 317 | 0 | 0 | 317 | 0 | over_limit 0 |
| tep_board_F07_r1 | 1 | clear_skip | 0 | 0 | 0 | 5 | 0 | – |
| tep_board_F07_r1 | 1 | explain | 327 | 0 | 0 | 327 | 0 | over_limit 0 |
| tep_board_F08_r1 | 1 | clear_skip | 0 | 0 | 0 | 3 | 0 | – |
| tep_board_F08_r1 | 1 | explain | 296 | 0 | 0 | 296 | 0 | over_limit 0 |
| tep_board_F09_r1 | 1 | clear_skip | 0 | 0 | 0 | 9 | 0 | – |
| tep_board_F09_r1 | 1 | explain | 39 | 0 | 0 | 39 | 0 | over_limit 0 |
| tep_board_F10_r1 | 1 | clear_skip | 0 | 0 | 0 | 5 | 0 | – |
| tep_board_F10_r1 | 1 | explain | 175 | 0 | 0 | 175 | 0 | over_limit 0 |
| tep_board_F11_r1 | 1 | clear_skip | 0 | 0 | 0 | 9 | 0 | – |
| tep_board_F11_r1 | 1 | explain | 153 | 0 | 0 | 153 | 0 | over_limit 0 |
| tep_board_F12_r1 | 1 | clear_skip | 0 | 0 | 0 | 9 | 0 | – |
| tep_board_F12_r1 | 1 | explain | 310 | 0 | 0 | 310 | 0 | over_limit 0 |
| tep_board_F13_r1 | 1 | clear_skip | 0 | 0 | 0 | 9 | 0 | – |
| tep_board_F13_r1 | 1 | explain | 175 | 0 | 0 | 175 | 0 | over_limit 0 |
| tep_board_F14_r1 | 1 | clear_skip | 0 | 0 | 0 | 3 | 0 | – |
| tep_board_F14_r1 | 1 | explain | 209 | 0 | 0 | 209 | 0 | over_limit 0 |
| tep_board_F15_r1 | 1 | clear_skip | 0 | 0 | 0 | 7 | 0 | – |
| tep_board_F15_r1 | 1 | explain | 42 | 0 | 0 | 42 | 0 | over_limit 0 |
| tep_board_F16_r1 | 1 | clear_skip | 0 | 0 | 0 | 13 | 0 | – |
| tep_board_F16_r1 | 1 | explain | 177 | 0 | 0 | 177 | 0 | over_limit 0 |
| tep_board_F17_r1 | 1 | clear_skip | 0 | 0 | 0 | 10 | 0 | – |
| tep_board_F17_r1 | 1 | explain | 114 | 0 | 0 | 114 | 0 | over_limit 0 |
| tep_board_F18_r1 | 1 | clear_skip | 0 | 0 | 0 | 8 | 0 | – |
| tep_board_F18_r1 | 1 | explain | 197 | 0 | 0 | 197 | 0 | over_limit 0 |
| tep_board_F19_r1 | 1 | clear_skip | 0 | 0 | 0 | 15 | 0 | – |
| tep_board_F19_r1 | 1 | explain | 215 | 0 | 0 | 215 | 0 | over_limit 0 |
| tep_board_F20_r1 | 1 | clear_skip | 0 | 0 | 0 | 10 | 0 | – |
| tep_board_F20_r1 | 1 | explain | 142 | 0 | 0 | 142 | 0 | over_limit 0 |
| tep_board_N_r1 | 1 | clear_skip | 0 | 0 | 0 | 9 | 0 | – |
| tep_board_N_r1 | 1 | explain | 37 | 0 | 0 | 37 | 0 | over_limit 0 |
| tep_board_N_r2 | 1 | explain | 11 | 0 | 0 | 11 | 0 | over_limit 0 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

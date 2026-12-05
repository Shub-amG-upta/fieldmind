# Benchmark `m9s193_C_a`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-27 14:42 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 4896 | 183 | 33.7 → 59.4 | 200.4 / 171.6 / 0.1 | 543 / 1565 / 265 |
| dev_A04_strainer_choke | 1 | 2026-11-27 14:50 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 3188 | 156 | 37.0 → 56.3 | 211.3 / 9.2 / 0.1 | 543 / 1546 / 265 |
| dev_A05_fcv_caught | 1 | 2026-11-27 14:56 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 3674 | 90 | 36.6 → 54.6 | 108.2 / 57.0 / 0.0 | 527 / 1548 / 265 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-27 15:01 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2939 | 72 | 36.6 → 51.9 | 90.4 / 0.1 / 0.0 | 532 / 1475 / 265 |
| dev_B03_tube_leak_slow | 1 | 2026-11-27 15:11 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 4065 | 360 | 36.3 → 60.2 | 446.8 / 149.0 / 0.1 | 550 / 1557 / 265 |
| dev_B04_cbd_left_open | 1 | 2026-11-27 15:18 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 3079 | 103 | 37.0 → 53.2 | 128.0 / 0.1 / 0.0 | 528 / 1474 / 265 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-27 15:26 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 3114 | 191 | 36.4 → 57.1 | 236.7 / 8.5 / 0.1 | 537 / 1549 / 265 |
| dev_C03_wet_coal_mild | 1 | 2026-11-27 15:33 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 3569 | 75 | 37.0 → 51.9 | 98.6 / 0.1 / 0.0 | 530 / 1475 / 265 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-27 15:40 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 5664 | 187 | 37.0 → 57.9 | 247.4 / 25.6 / 0.1 | 538 / 1552 / 265 |
| dev_C05_low_cv_coal | 1 | 2026-11-27 15:49 | 210 | 80 | 0 | 56,588 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3775 | 260 | 36.8 → 58.9 | 338.7 / 53.6 / 0.1 | 536 / 1563 / 265 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-27 15:56 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 3743 | 101 | 36.6 → 54.0 | 135.6 / 0.1 / 0.0 | 527 / 1475 / 265 |
| dev_D02_low_primary_air | 1 | 2026-11-27 16:05 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 3775 | 306 | 36.4 → 59.3 | 416.2 / 0.4 / 0.1 | 537 / 1475 / 265 |
| dev_D04_low_pa_caught | 1 | 2026-11-27 16:12 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 3205 | 58 | 36.8 → 49.8 | 73.5 / 0.1 / 0.0 | 524 / 1475 / 265 |
| dev_E01_fouling_drift | 1 | 2026-11-27 16:15 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 8 | 36.8 → 37.4 | 0.0 / 0.0 / 0.0 | 489 / 1475 / 265 |
| dev_E02_fouling_drift | 1 | 2026-11-27 16:16 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 7 | 37.0 → 37.8 | 0.0 / 0.0 / 0.0 | 489 / 1475 / 265 |
| dev_E03_fouling_drift | 1 | 2026-11-27 16:17 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 8 | 12 | 36.6 → 38.2 | 3.7 / 0.0 / 0.0 | 516 / 1474 / 265 |
| dev_N03_normal | 1 | 2026-11-27 16:17 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 3 | 7 | 36.4 → 38.2 | 0.0 / 0.0 / 0.0 | 489 / 1475 / 265 |
| dev_N04_normal | 1 | 2026-11-27 16:19 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 9 | 14 | 36.6 → 41.8 | 10.4 / 0.0 / 0.0 | 522 / 1475 / 265 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

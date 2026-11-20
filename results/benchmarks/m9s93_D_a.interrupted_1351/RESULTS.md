# Benchmark `m9s93_D_a`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-19 12:13 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 4776 | 181 | 35.9 → 54.0 | 209.1 / 172.2 / 0.0 | 533 / 1557 / 265 |
| dev_A04_strainer_choke | 1 | 2026-11-19 12:17 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 3155 | 161 | 39.3 → 56.2 | 220.8 / 9.0 / 0.1 | 536 / 1546 / 265 |
| dev_A05_fcv_caught | 1 | 2026-11-19 12:21 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 3669 | 91 | 39.3 → 53.5 | 115.2 / 57.2 / 0.0 | 526 / 1546 / 265 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-19 12:24 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 3127 | 76 | 39.3 → 49.4 | 94.2 / 0.1 / 0.0 | 528 / 1474 / 265 |
| dev_B03_tube_leak_slow | 1 | 2026-11-19 12:31 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 4067 | 366 | 38.6 → 56.3 | 465.4 / 150.7 / 0.1 | 547 / 1560 / 265 |
| dev_B04_cbd_left_open | 1 | 2026-11-19 12:35 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 2981 | 102 | 38.6 → 52.3 | 134.0 / 0.1 / 0.0 | 530 / 1474 / 265 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-19 12:40 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 3021 | 189 | 39.3 → 55.2 | 250.3 / 8.6 / 0.0 | 534 / 1548 / 265 |
| dev_C03_wet_coal_mild | 1 | 2026-11-19 12:44 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 3553 | 76 | 38.6 → 51.2 | 104.3 / 0.1 / 0.0 | 525 / 1475 / 265 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-19 12:49 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 5562 | 186 | 38.7 → 56.0 | 261.6 / 24.8 / 0.1 | 535 / 1546 / 265 |
| dev_C05_low_cv_coal | 1 | 2026-11-19 12:56 | 210 | 80 | 0 | 56,588 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3803 | 258 | 39.0 → 58.7 | 352.3 / 55.1 / 0.1 | 543 / 1555 / 265 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-19 13:01 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 3719 | 100 | 39.0 → 53.6 | 143.4 / 0.1 / 0.0 | 527 / 1474 / 265 |
| dev_D02_low_primary_air | 1 | 2026-11-19 13:08 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 3833 | 308 | 39.0 → 58.7 | 440.3 / 0.3 / 0.1 | 538 / 1474 / 265 |
| dev_D04_low_pa_caught | 1 | 2026-11-19 13:13 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 3103 | 57 | 39.0 → 50.8 | 77.6 / 0.1 / 0.0 | 524 / 1474 / 265 |
| dev_E01_fouling_drift | 1 | 2026-11-19 13:15 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 8 | 38.4 → 38.6 | 0.0 / 0.0 / 0.0 | 489 / 1475 / 265 |
| dev_E02_fouling_drift | 1 | 2026-11-19 13:15 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 7 | 38.4 → 38.6 | 0.0 / 0.0 / 0.0 | 489 / 1475 / 265 |
| dev_E03_fouling_drift | 1 | 2026-11-19 13:16 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 8 | 12 | 38.7 → 39.5 | 3.8 / 0.0 / 0.0 | 516 / 1475 / 265 |
| dev_N03_normal | 1 | 2026-11-19 13:16 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 4 | 7 | 38.7 → 39.3 | 0.0 / 0.0 / 0.0 | 489 / 1474 / 265 |
| dev_N04_normal | 1 | 2026-11-19 13:17 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 8 | 14 | 38.0 → 42.4 | 10.8 / 0.0 / 0.0 | 517 / 1474 / 265 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

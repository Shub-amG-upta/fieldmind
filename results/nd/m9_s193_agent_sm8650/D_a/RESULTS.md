# Benchmark `m9s193_D_a`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-27 13:01 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 4578 | 172 | 34.1 → 57.5 | 196.9 / 173.6 / 0.1 | 535 / 1558 / 266 |
| dev_A04_strainer_choke | 1 | 2026-11-27 13:08 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 3027 | 150 | 37.8 → 56.3 | 215.9 / 8.8 / 0.0 | 533 / 1546 / 266 |
| dev_A05_fcv_caught | 1 | 2026-11-27 13:14 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 3484 | 86 | 37.4 → 53.6 | 108.0 / 57.4 / 0.0 | 530 / 1548 / 266 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-27 13:18 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2731 | 66 | 37.4 → 51.7 | 89.8 / 0.1 / 0.0 | 532 / 1476 / 266 |
| dev_B03_tube_leak_slow | 1 | 2026-11-27 13:26 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 3912 | 343 | 37.8 → 59.4 | 441.6 / 152.0 / 0.1 | 547 / 1562 / 266 |
| dev_B04_cbd_left_open | 1 | 2026-11-27 13:33 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 2813 | 95 | 37.8 → 53.6 | 125.6 / 0.1 / 0.0 | 538 / 1475 / 266 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-27 13:39 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 2941 | 181 | 37.4 → 56.7 | 247.9 / 8.5 / 0.1 | 535 / 1554 / 266 |
| dev_C03_wet_coal_mild | 1 | 2026-11-27 13:45 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 3415 | 71 | 37.0 → 51.3 | 98.7 / 0.1 / 0.0 | 526 / 1476 / 266 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-27 13:51 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 5164 | 174 | 37.2 → 57.5 | 246.5 / 24.7 / 0.1 | 534 / 1552 / 266 |
| dev_C05_low_cv_coal | 1 | 2026-11-27 13:59 | 210 | 80 | 0 | 56,588 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3774 | 252 | 37.8 → 59.4 | 348.0 / 54.1 / 0.1 | 548 / 1559 / 266 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-27 14:06 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 3542 | 94 | 37.2 → 53.6 | 137.3 / 0.1 / 0.0 | 529 / 1475 / 266 |
| dev_D02_low_primary_air | 1 | 2026-11-27 14:14 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 3671 | 296 | 37.4 → 59.7 | 425.3 / 0.3 / 0.1 | 538 / 1476 / 266 |
| dev_D04_low_pa_caught | 1 | 2026-11-27 14:21 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 2955 | 55 | 37.2 → 50.5 | 75.3 / 0.1 / 0.0 | 526 / 1475 / 266 |
| dev_E01_fouling_drift | 1 | 2026-11-27 14:24 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 8 | 37.8 → 39.0 | 0.0 / 0.0 / 0.0 | 490 / 1475 / 266 |
| dev_E02_fouling_drift | 1 | 2026-11-27 14:25 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 8 | 37.4 → 38.6 | 0.0 / 0.0 / 0.0 | 490 / 1475 / 266 |
| dev_E03_fouling_drift | 1 | 2026-11-27 14:26 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 8 | 11 | 37.0 → 39.5 | 4.2 / 0.0 / 0.0 | 516 / 1476 / 266 |
| dev_N03_normal | 1 | 2026-11-27 14:27 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 3 | 7 | 37.2 → 38.2 | 0.0 / 0.0 / 0.0 | 490 / 1475 / 266 |
| dev_N04_normal | 1 | 2026-11-27 14:27 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 8 | 13 | 36.6 → 41.3 | 9.2 / 0.0 / 0.0 | 518 / 1476 / 266 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

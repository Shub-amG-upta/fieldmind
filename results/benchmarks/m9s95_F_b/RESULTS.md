# Benchmark `m9s95_F_b`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-20 02:50 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 3839 | 144 | 38.0 → 73.0 | 161.3 / 144.7 / 0.0 | 539 / 1570 / 281 |
| dev_A04_strainer_choke | 1 | 2026-11-20 02:55 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 2600 | 134 | 41.5 → 69.9 | 162.1 / 31.3 / 0.0 | 549 / 1588 / 281 |
| dev_A05_fcv_caught | 1 | 2026-11-20 03:00 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 2895 | 67 | 41.5 → 70.7 | 82.5 / 48.5 / 0.0 | 539 / 1559 / 281 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-20 03:03 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2271 | 52 | 41.5 → 68.0 | 68.0 / 0.0 / 0.0 | 535 / 1488 / 281 |
| dev_B03_tube_leak_slow | 1 | 2026-11-20 03:11 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 3630 | 301 | 39.9 → 77.6 | 338.0 / 126.4 / 0.0 | 556 / 1562 / 281 |
| dev_B04_cbd_left_open | 1 | 2026-11-20 03:16 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 2407 | 76 | 40.7 → 69.6 | 97.2 / 0.0 / 0.0 | 533 / 1487 / 281 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-20 03:22 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 2643 | 153 | 40.7 → 74.6 | 185.7 / 7.9 / 0.0 | 542 / 1567 / 281 |
| dev_C03_wet_coal_mild | 1 | 2026-11-20 03:26 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 2827 | 57 | 41.5 → 66.9 | 77.0 / 0.0 / 0.0 | 544 / 1488 / 281 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-20 03:31 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 4875 | 150 | 40.7 → 73.8 | 192.1 / 20.4 / 0.0 | 543 / 1556 / 281 |
| dev_C05_low_cv_coal | 1 | 2026-11-20 03:38 | 210 | 80 | 0 | 56,588 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3407 | 216 | 40.3 → 75.7 | 261.5 / 43.8 / 0.0 | 542 / 1561 / 281 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-20 03:43 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 2888 | 76 | 41.5 → 69.9 | 99.2 / 0.0 / 0.0 | 538 / 1480 / 281 |
| dev_D02_low_primary_air | 1 | 2026-11-20 03:51 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 3379 | 261 | 41.1 → 76.9 | 324.2 / 0.1 / 0.0 | 550 / 1487 / 281 |
| dev_D04_low_pa_caught | 1 | 2026-11-20 03:56 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 2506 | 42 | 41.1 → 64.6 | 58.5 / 0.0 / 0.0 | 536 / 1488 / 281 |
| dev_E01_fouling_drift | 1 | 2026-11-20 03:58 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 3 | 41.5 → 45.7 | 0.0 / 0.0 / 0.0 | 501 / 1480 / 281 |
| dev_E02_fouling_drift | 1 | 2026-11-20 03:59 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 3 | 39.9 → 43.0 | 0.0 / 0.0 / 0.0 | 501 / 1487 / 281 |
| dev_E03_fouling_drift | 1 | 2026-11-20 03:59 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 5 | 6 | 40.3 → 44.6 | 2.9 / 0.0 / 0.0 | 522 / 1487 / 281 |
| dev_N03_normal | 1 | 2026-11-20 04:00 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 4 | 2 | 40.7 → 40.7 | 0.0 / 0.0 / 0.0 | 500 / 1487 / 281 |
| dev_N04_normal | 1 | 2026-11-20 04:01 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 6 | 9 | 41.5 → 47.3 | 8.1 / 0.0 / 0.0 | 525 / 1488 / 281 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

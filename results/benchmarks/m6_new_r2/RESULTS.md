# Benchmark `m6_new_r2`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-12 15:39 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 4800 | 177 | 41.5 → 59.8 | 204.9 / 179.4 / 0.1 | 540 / 1572 / 266 |
| dev_A04_strainer_choke | 1 | 2026-11-12 15:44 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 3271 | 151 | 44.0 → 60.2 | 215.7 / 8.1 / 0.0 | 538 / 1551 / 266 |
| dev_A05_fcv_caught | 1 | 2026-11-12 15:47 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 3517 | 86 | 44.8 → 59.0 | 105.5 / 60.5 / 0.0 | 529 / 1567 / 266 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-12 15:50 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2739 | 66 | 44.4 → 56.7 | 92.3 / 0.1 / 0.0 | 529 / 1475 / 266 |
| dev_B03_tube_leak_slow | 1 | 2026-11-12 15:57 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 4212 | 356 | 44.6 → 63.7 | 457.0 / 158.9 / 0.1 | 552 / 1566 / 266 |
| dev_B04_cbd_left_open | 1 | 2026-11-12 16:01 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 2911 | 97 | 45.1 → 59.3 | 127.5 / 0.1 / 0.0 | 532 / 1475 / 266 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-12 16:06 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 3019 | 183 | 44.6 → 61.4 | 244.0 / 8.9 / 0.1 | 543 / 1549 / 266 |
| dev_C03_wet_coal_mild | 1 | 2026-11-12 16:10 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 3360 | 71 | 44.8 → 57.5 | 99.4 / 0.1 / 0.0 | 525 / 1476 / 266 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-12 16:14 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 5689 | 181 | 45.3 → 61.4 | 238.2 / 27.1 / 0.1 | 535 / 1552 / 266 |
| dev_C05_low_cv_coal | 1 | 2026-11-12 16:20 | 210 | 81 | 0 | 56,966 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3764 | 259 | 44.4 → 62.5 | 338.3 / 66.6 / 0.1 | 536 / 1556 / 266 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-12 16:25 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 3392 | 96 | 44.4 → 57.1 | 129.9 / 0.1 / 0.0 | 528 / 1475 / 266 |
| dev_D02_low_primary_air | 1 | 2026-11-12 16:31 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 3864 | 309 | 44.8 → 63.7 | 425.8 / 0.3 / 0.1 | 542 / 1475 / 266 |
| dev_D04_low_pa_caught | 1 | 2026-11-12 16:35 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 3113 | 57 | 44.6 → 55.4 | 73.5 / 0.1 / 0.0 | 529 / 1476 / 266 |
| dev_E01_fouling_drift | 1 | 2026-11-12 16:37 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 8 | 9 | 44.0 → 44.8 | 0.0 / 0.0 / 0.0 | 490 / 1475 / 266 |
| dev_E02_fouling_drift | 1 | 2026-11-12 16:37 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 8 | 8 | 44.4 → 44.0 | 0.0 / 0.0 / 0.0 | 490 / 1475 / 266 |
| dev_E03_fouling_drift | 1 | 2026-11-12 16:38 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 20 | 13 | 44.2 → 44.4 | 4.1 / 0.0 / 0.0 | 517 / 1475 / 266 |
| dev_N03_normal | 1 | 2026-11-12 16:38 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 6 | 7 | 44.4 → 44.0 | 0.0 / 0.0 / 0.0 | 490 / 1476 / 266 |
| dev_N04_normal | 1 | 2026-11-12 16:39 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 13 | 15 | 43.2 → 48.2 | 10.4 / 0.0 / 0.0 | 522 / 1475 / 266 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

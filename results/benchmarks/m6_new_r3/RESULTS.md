# Benchmark `m6_new_r3`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-12 16:44 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 4875 | 179 | 39.5 → 59.8 | 207.3 / 180.4 / 0.1 | 536 / 1561 / 266 |
| dev_A04_strainer_choke | 1 | 2026-11-12 16:50 | 230 | 49 | 0 | 33,104 | – | – | – | 0.95 | – | – | – | 3304 | 157 | 41.8 → 61.7 | 217.3 / 9.4 / 0.0 | 537 / 1546 / 266 |
| dev_A05_fcv_caught | 1 | 2026-11-12 16:55 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 3478 | 87 | 41.7 → 56.6 | 108.1 / 58.9 / 0.0 | 527 / 1549 / 266 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-12 16:58 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2883 | 69 | 41.3 → 54.8 | 92.8 / 0.1 / 0.0 | 534 / 1474 / 266 |
| dev_B03_tube_leak_slow | 1 | 2026-11-12 17:02 | 290 | 241 | 241 | 0 | 0.38 | 0.38 | 0.38 | 1.00 | 0.40 / 1.00 | – | – | 193 | 125 | 41.3 → – | – / – / – | – / – / – |
| dev_B03_tube_leak_slow | 2 | 2026-11-12 18:01 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 3906 | 337 | 41.8 → 61.2 | 436.9 / 153.4 / 0.1 | 545 / 1564 / 266 |
| dev_B04_cbd_left_open | 1 | 2026-11-12 17:15 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 2692 | 90 | 36.8 → 52.5 | 121.3 / 0.1 / 0.0 | 529 / 1476 / 266 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-12 17:19 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 2897 | 175 | 41.3 → 59.0 | 234.4 / 8.6 / 0.1 | 535 / 1549 / 266 |
| dev_C03_wet_coal_mild | 1 | 2026-11-12 17:23 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 3249 | 68 | 41.3 → 55.8 | 95.9 / 0.1 / 0.0 | 525 / 1476 / 266 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-12 17:28 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 5306 | 175 | 41.3 → 60.1 | 243.9 / 25.1 / 0.1 | 540 / 1552 / 266 |
| dev_C05_low_cv_coal | 1 | 2026-11-12 17:35 | 210 | 80 | 0 | 56,588 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3638 | 244 | 42.0 → 62.1 | 336.1 / 55.7 / 0.1 | 538 / 1564 / 266 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-12 17:40 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 3279 | 90 | 41.3 → 57.0 | 127.3 / 0.1 / 0.0 | 529 / 1475 / 266 |
| dev_D02_low_primary_air | 1 | 2026-11-12 17:47 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 3635 | 290 | 42.0 → 61.7 | 419.2 / 0.3 / 0.1 | 538 / 1476 / 266 |
| dev_D04_low_pa_caught | 1 | 2026-11-12 17:51 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 2917 | 53 | 41.3 → 54.0 | 71.0 / 0.1 / 0.0 | 525 / 1476 / 266 |
| dev_E01_fouling_drift | 1 | 2026-11-12 17:53 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 7 | 42.0 → 42.2 | 0.0 / 0.0 / 0.0 | 490 / 1475 / 266 |
| dev_E02_fouling_drift | 1 | 2026-11-12 17:53 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 7 | 41.7 → 41.5 | 0.0 / 0.0 / 0.0 | 490 / 1475 / 266 |
| dev_E03_fouling_drift | 1 | 2026-11-12 17:54 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 7 | 11 | 41.5 → 43.0 | 3.9 / 0.0 / 0.0 | 517 / 1475 / 266 |
| dev_N03_normal | 1 | 2026-11-12 17:54 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 2 | 6 | 42.0 → 41.8 | 0.0 / 0.0 / 0.0 | 490 / 1475 / 266 |
| dev_N04_normal | 1 | 2026-11-12 17:55 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 6 | 13 | 42.0 → 44.0 | 11.5 / 0.0 / 0.0 | 521 / 1475 / 266 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

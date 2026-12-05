# Benchmark `m9s193_D_b`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-27 18:36 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 4676 | 174 | 33.9 → 56.0 | 207.4 / 171.7 / 0.1 | 528 / 1560 / 260 |
| dev_A04_strainer_choke | 1 | 2026-11-27 18:43 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 3003 | 148 | 37.0 → 56.2 | 216.7 / 8.2 / 0.0 | 531 / 1545 / 260 |
| dev_A05_fcv_caught | 1 | 2026-11-27 18:49 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 3429 | 85 | 37.4 → 55.6 | 108.1 / 57.5 / 0.0 | 521 / 1566 / 260 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-27 18:55 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2774 | 67 | 37.4 → 52.1 | 88.3 / 0.1 / 0.0 | 525 / 1469 / 260 |
| dev_B03_tube_leak_slow | 1 | 2026-11-27 19:04 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 4061 | 349 | 37.0 → 61.4 | 449.8 / 150.8 / 0.1 | 536 / 1565 / 260 |
| dev_B04_cbd_left_open | 1 | 2026-11-27 19:12 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 2827 | 96 | 37.0 → 52.9 | 126.8 / 0.1 / 0.0 | 531 / 1470 / 260 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-27 19:18 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 2954 | 180 | 37.2 → 57.1 | 241.0 / 8.5 / 0.0 | 534 / 1544 / 260 |
| dev_C03_wet_coal_mild | 1 | 2026-11-27 19:24 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 3354 | 70 | 37.4 → 51.3 | 94.5 / 0.1 / 0.0 | 524 / 1469 / 260 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-27 19:30 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 5379 | 177 | 37.4 → 58.1 | 244.6 / 25.4 / 0.1 | 541 / 1546 / 260 |
| dev_C05_low_cv_coal | 1 | 2026-11-27 19:39 | 210 | 81 | 0 | 56,966 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3689 | 251 | 36.8 → 60.2 | 338.5 / 63.5 / 0.1 | 532 / 1550 / 260 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-27 19:45 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 3497 | 95 | 37.4 → 55.0 | 135.8 / 0.1 / 0.0 | 522 / 1469 / 260 |
| dev_D02_low_primary_air | 1 | 2026-11-27 19:54 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 3772 | 299 | 37.4 → 60.2 | 421.7 / 0.3 / 0.1 | 532 / 1470 / 260 |
| dev_D04_low_pa_caught | 1 | 2026-11-27 20:02 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 2936 | 55 | 37.4 → 51.3 | 73.2 / 0.1 / 0.0 | 518 / 1470 / 260 |
| dev_E01_fouling_drift | 1 | 2026-11-27 20:06 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 4 | 8 | 37.0 → 38.2 | 0.0 / 0.0 / 0.0 | 484 / 1470 / 260 |
| dev_E02_fouling_drift | 1 | 2026-11-27 20:07 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 8 | 36.6 → 37.6 | 0.0 / 0.0 / 0.0 | 484 / 1469 / 260 |
| dev_E03_fouling_drift | 1 | 2026-11-27 20:08 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 8 | 12 | 37.4 → 38.7 | 3.6 / 0.0 / 0.0 | 511 / 1470 / 260 |
| dev_N03_normal | 1 | 2026-11-27 20:09 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 3 | 7 | 37.0 → 38.6 | 0.0 / 0.0 / 0.0 | 484 / 1470 / 260 |
| dev_N04_normal | 1 | 2026-11-27 20:09 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 8 | 13 | 37.4 → 40.7 | 10.4 / 0.0 / 0.0 | 517 / 1470 / 260 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

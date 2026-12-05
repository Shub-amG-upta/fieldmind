# Benchmark `m9s95_D_b`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-20 04:13 | 110 | 69 | 1 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 3643 | 135 | 33.0 → 73.8 | 159.2 / 144.2 / 0.0 | 538 / 1572 / 281 |
| dev_A04_strainer_choke | 1 | 2026-11-20 04:21 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 2458 | 116 | 37.6 → 74.6 | 161.7 / 7.3 / 0.0 | 542 / 1546 / 281 |
| dev_A05_fcv_caught | 1 | 2026-11-20 04:27 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 2717 | 72 | 37.3 → 69.9 | 85.8 / 77.0 / 0.0 | 545 / 1565 / 281 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-20 04:32 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2170 | 49 | 37.6 → 66.1 | 71.6 / 0.0 / 0.0 | 536 / 1488 / 281 |
| dev_B03_tube_leak_slow | 1 | 2026-11-20 04:40 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 3303 | 288 | 38.0 → 80.7 | 331.5 / 157.9 / 0.0 | 559 / 1570 / 281 |
| dev_B04_cbd_left_open | 1 | 2026-11-20 04:48 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 2211 | 71 | 37.3 → 68.8 | 97.1 / 0.0 / 0.0 | 533 / 1488 / 281 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-20 04:54 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 2410 | 141 | 38.0 → 73.8 | 180.5 / 8.0 / 0.0 | 547 / 1558 / 281 |
| dev_C03_wet_coal_mild | 1 | 2026-11-20 04:59 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 2726 | 53 | 37.6 → 66.1 | 75.7 / 0.0 / 0.0 | 532 / 1487 / 281 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-20 05:05 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 4410 | 136 | 38.0 → 74.9 | 185.9 / 20.3 / 0.0 | 542 / 1564 / 281 |
| dev_C05_low_cv_coal | 1 | 2026-11-20 05:13 | 210 | 80 | 0 | 56,588 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 2963 | 196 | 37.6 → 79.9 | 252.2 / 43.9 / 0.0 | 546 / 1574 / 281 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-20 05:20 | 170 | 28 | 1 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 2766 | 72 | 37.3 → 69.9 | 99.8 / 0.0 / 0.0 | 535 / 1488 / 281 |
| dev_D02_low_primary_air | 1 | 2026-11-20 05:28 | 250 | 87 | 3 | 67,989 | – | – | – | 0.96 | – | – | – | 3041 | 239 | 38.0 → 78.4 | 316.4 / 0.1 / 0.0 | 545 / 1487 / 281 |
| dev_D04_low_pa_caught | 1 | 2026-11-20 05:35 | 160 | 17 | 1 | 12,180 | – | – | – | 0.92 | – | – | – | 2312 | 40 | 37.6 → 64.1 | 56.2 / 0.0 / 0.0 | 532 / 1488 / 281 |
| dev_E01_fouling_drift | 1 | 2026-11-20 05:38 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 3 | 38.0 → 40.7 | 0.0 / 0.0 / 0.0 | 500 / 1491 / 281 |
| dev_E02_fouling_drift | 1 | 2026-11-20 05:39 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 3 | 37.3 → 39.2 | 0.0 / 0.0 / 0.0 | 501 / 1488 / 281 |
| dev_E03_fouling_drift | 1 | 2026-11-20 05:39 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 5 | 6 | 37.6 → 42.3 | 3.4 / 0.0 / 0.0 | 525 / 1488 / 281 |
| dev_N03_normal | 1 | 2026-11-20 05:40 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 3 | 2 | 37.3 → 40.3 | 0.0 / 0.0 / 0.0 | 500 / 1488 / 281 |
| dev_N04_normal | 1 | 2026-11-20 05:41 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 5 | 8 | 38.0 → 44.9 | 8.6 / 0.0 / 0.0 | 528 / 1487 / 281 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

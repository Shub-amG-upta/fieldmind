# Benchmark `m9s193_C_b`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-27 16:33 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 4790 | 183 | 33.2 → 57.0 | 199.9 / 170.5 / 0.1 | 532 / 1568 / 266 |
| dev_A04_strainer_choke | 1 | 2026-11-27 16:41 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 3180 | 159 | 36.0 → 56.0 | 214.3 / 7.3 / 0.1 | 532 / 1551 / 266 |
| dev_A05_fcv_caught | 1 | 2026-11-27 16:49 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 3651 | 90 | 35.2 → 54.0 | 106.9 / 57.6 / 0.0 | 528 / 1547 / 266 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-27 16:54 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 3031 | 72 | 35.5 → 51.2 | 92.9 / 0.1 / 0.0 | 528 / 1475 / 266 |
| dev_B03_tube_leak_slow | 1 | 2026-11-27 17:05 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 4081 | 363 | 35.6 → 59.8 | 448.4 / 148.3 / 0.1 | 548 / 1563 / 266 |
| dev_B04_cbd_left_open | 1 | 2026-11-27 17:14 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 3045 | 103 | 36.0 → 54.4 | 128.0 / 0.1 / 0.0 | 531 / 1475 / 266 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-27 17:22 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 3126 | 194 | 35.5 → 56.6 | 244.8 / 8.4 / 0.1 | 534 / 1548 / 266 |
| dev_C03_wet_coal_mild | 1 | 2026-11-27 17:29 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 3628 | 76 | 35.9 → 50.5 | 99.5 / 0.1 / 0.0 | 535 / 1475 / 266 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-27 17:37 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 5608 | 188 | 35.9 → 56.6 | 249.4 / 25.0 / 0.0 | 534 / 1546 / 266 |
| dev_C05_low_cv_coal | 1 | 2026-11-27 17:47 | 210 | 80 | 0 | 56,588 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3855 | 264 | 35.6 → 59.0 | 349.7 / 53.1 / 0.1 | 536 / 1557 / 260 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-27 17:55 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 3741 | 102 | 35.9 → 52.5 | 133.8 / 0.1 / 0.0 | 522 / 1469 / 260 |
| dev_D02_low_primary_air | 1 | 2026-11-27 18:06 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 3879 | 314 | 35.9 → 59.8 | 425.1 / 0.4 / 0.1 | 544 / 1470 / 260 |
| dev_D04_low_pa_caught | 1 | 2026-11-27 18:14 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 3255 | 58 | 36.0 → 49.0 | 73.0 / 0.1 / 0.0 | 519 / 1470 / 260 |
| dev_E01_fouling_drift | 1 | 2026-11-27 18:18 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 7 | 36.0 → 37.4 | 0.0 / 0.0 / 0.0 | 483 / 1469 / 260 |
| dev_E02_fouling_drift | 1 | 2026-11-27 18:19 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 8 | 36.0 → 37.4 | 0.0 / 0.0 / 0.0 | 483 / 1469 / 260 |
| dev_E03_fouling_drift | 1 | 2026-11-27 18:20 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 8 | 12 | 35.9 → 38.4 | 4.0 / 0.0 / 0.0 | 510 / 1469 / 260 |
| dev_N03_normal | 1 | 2026-11-27 18:21 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 3 | 7 | 35.9 → 37.0 | 0.0 / 0.0 / 0.0 | 483 / 1469 / 260 |
| dev_N04_normal | 1 | 2026-11-27 18:22 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 9 | 14 | 35.6 → 41.3 | 10.9 / 0.0 / 0.0 | 515 / 1469 / 260 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

# Benchmark `m9s93_D_a`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-19 18:21 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 4544 | 166 | 33.3 → 53.9 | 200.9 / 169.3 / 0.1 | 534 / 1555 / 266 |
| dev_A04_strainer_choke | 1 | 2026-11-19 18:26 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 2861 | 143 | 36.6 → 55.2 | 202.2 / 8.7 / 0.1 | 537 / 1551 / 266 |
| dev_A05_fcv_caught | 1 | 2026-11-19 18:30 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 3309 | 83 | 36.8 → 52.1 | 103.3 / 56.4 / 0.0 | 527 / 1556 / 266 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-19 18:33 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2710 | 66 | 36.6 → 52.3 | 88.1 / 0.1 / 0.0 | 533 / 1475 / 266 |
| dev_B03_tube_leak_slow | 1 | 2026-11-19 18:42 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 3907 | 343 | 36.4 → 60.5 | 442.4 / 150.6 / 0.1 | 543 / 1569 / 266 |
| dev_B04_cbd_left_open | 1 | 2026-11-19 18:49 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 2790 | 94 | 36.6 → 53.5 | 124.0 / 0.1 / 0.0 | 531 / 1475 / 266 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-19 18:55 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 2892 | 178 | 36.6 → 56.3 | 240.8 / 8.5 / 0.0 | 533 / 1550 / 266 |
| dev_C03_wet_coal_mild | 1 | 2026-11-19 19:01 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 3338 | 70 | 36.8 → 52.1 | 98.7 / 0.1 / 0.0 | 526 / 1475 / 266 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-19 19:06 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 5265 | 172 | 36.6 → 56.7 | 245.8 / 24.6 / 0.0 | 542 / 1551 / 266 |
| dev_C05_low_cv_coal | 1 | 2026-11-19 19:17 | 210 | 80 | 0 | 56,588 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3678 | 247 | 36.6 → 60.8 | 334.8 / 54.2 / 0.1 | 541 / 1551 / 266 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-19 19:26 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 3479 | 94 | 36.4 → 54.4 | 133.4 / 0.1 / 0.0 | 528 / 1475 / 266 |
| dev_D02_low_primary_air | 1 | 2026-11-19 19:38 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 3674 | 296 | 36.4 → 62.8 | 420.0 / 0.3 / 0.1 | 539 / 1475 / 266 |
| dev_D04_low_pa_caught | 1 | 2026-11-19 19:49 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 2884 | 54 | 36.6 → 50.9 | 74.3 / 0.1 / 0.0 | 538 / 1476 / 266 |
| dev_E01_fouling_drift | 1 | 2026-11-19 19:54 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 8 | 36.3 → 37.8 | 0.0 / 0.0 / 0.0 | 490 / 1475 / 266 |
| dev_E02_fouling_drift | 1 | 2026-11-19 19:55 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 8 | 36.8 → 38.7 | 0.0 / 0.0 / 0.0 | 490 / 1476 / 266 |
| dev_E03_fouling_drift | 1 | 2026-11-19 19:56 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 8 | 12 | 36.6 → 39.3 | 4.0 / 0.0 / 0.0 | 517 / 1475 / 266 |
| dev_N03_normal | 1 | 2026-11-19 19:57 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 4 | 7 | 36.3 → 38.0 | 0.0 / 0.0 / 0.0 | 490 / 1475 / 266 |
| dev_N04_normal | 1 | 2026-11-19 19:58 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 8 | 13 | 36.3 → 40.7 | 9.8 / 0.0 / 0.0 | 519 / 1475 / 266 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

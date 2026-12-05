# Benchmark `m9s95_F_a`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-19 15:32 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 3715 | 140 | 33.4 → 69.2 | 154.0 / 142.8 / 0.0 | 540 / 1575 / 281 |
| dev_A04_strainer_choke | 1 | 2026-11-19 15:38 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 2492 | 119 | 38.0 → 68.8 | 158.3 / 5.8 / 0.0 | 540 / 1565 / 281 |
| dev_A05_fcv_caught | 1 | 2026-11-19 15:42 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 2763 | 66 | 37.3 → 66.1 | 78.6 / 47.9 / 0.0 | 539 / 1560 / 281 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-19 15:46 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2222 | 50 | 37.3 → 62.6 | 67.9 / 0.0 / 0.0 | 534 / 1506 / 281 |
| dev_B03_tube_leak_slow | 1 | 2026-11-19 15:52 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 3320 | 280 | 37.6 → 69.9 | 334.0 / 124.0 / 0.0 | 546 / 1585 / 281 |
| dev_B04_cbd_left_open | 1 | 2026-11-19 15:56 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 2291 | 74 | 37.6 → 64.8 | 97.0 / 0.0 / 0.0 | 541 / 1506 / 281 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-19 16:00 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 2456 | 145 | 37.3 → 68.0 | 184.1 / 7.8 / 0.0 | 546 / 1568 / 281 |
| dev_C03_wet_coal_mild | 1 | 2026-11-19 16:04 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 2783 | 55 | 38.0 → 62.3 | 75.6 / 0.0 / 0.0 | 531 / 1508 / 281 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-19 16:08 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 4501 | 143 | 36.9 → 68.8 | 187.8 / 20.1 / 0.0 | 540 / 1562 / 281 |
| dev_C05_low_cv_coal | 1 | 2026-11-19 16:14 | 210 | 80 | 0 | 56,588 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3140 | 203 | 37.3 → 69.9 | 260.7 / 43.0 / 0.0 | 547 / 1564 / 281 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-19 16:18 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 2897 | 74 | 38.0 → 66.9 | 100.9 / 0.0 / 0.0 | 535 / 1508 / 281 |
| dev_D02_low_primary_air | 1 | 2026-11-19 16:24 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 3128 | 245 | 37.6 → 69.9 | 328.6 / 0.1 / 0.0 | 550 / 1506 / 281 |
| dev_D04_low_pa_caught | 1 | 2026-11-19 16:28 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 2501 | 42 | 37.6 → 61.5 | 54.9 / 0.0 / 0.0 | 531 / 1509 / 281 |
| dev_E01_fouling_drift | 1 | 2026-11-19 16:30 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 3 | 38.0 → 39.6 | 0.0 / 0.0 / 0.0 | 500 / 1506 / 281 |
| dev_E02_fouling_drift | 1 | 2026-11-19 16:30 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 3 | 36.9 → 39.6 | 0.0 / 0.0 / 0.0 | 501 / 1506 / 281 |
| dev_E03_fouling_drift | 1 | 2026-11-19 16:31 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 4 | 6 | 37.6 → 40.3 | 2.8 / 0.0 / 0.0 | 525 / 1510 / 281 |
| dev_N03_normal | 1 | 2026-11-19 16:31 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 3 | 2 | 37.3 → 39.6 | 0.0 / 0.0 / 0.0 | 501 / 1508 / 281 |
| dev_N04_normal | 1 | 2026-11-19 16:32 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 5 | 8 | 36.9 → 44.2 | 7.6 / 0.0 / 0.0 | 529 / 1506 / 281 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

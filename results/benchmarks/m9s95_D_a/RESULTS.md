# Benchmark `m9s95_D_a`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-19 14:27 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 3548 | 131 | 34.7 → 71.1 | 158.1 / 143.9 / 0.0 | 542 / 1568 / 280 |
| dev_A04_strainer_choke | 1 | 2026-11-19 14:31 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 2393 | 112 | 38.8 → 71.9 | 162.4 / 7.1 / 0.0 | 541 / 1560 / 21 |
| dev_A05_fcv_caught | 1 | 2026-11-19 14:34 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 2668 | 64 | 39.6 → 68.4 | 82.4 / 48.0 / 0.0 | 533 / 1560 / 21 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-19 14:36 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2150 | 48 | 39.9 → 66.0 | 70.1 / 0.0 / 0.0 | 537 / 1508 / 21 |
| dev_B03_tube_leak_slow | 1 | 2026-11-19 14:42 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 3086 | 263 | 39.6 → 73.8 | 329.4 / 125.0 / 0.0 | 551 / 1569 / 21 |
| dev_B04_cbd_left_open | 1 | 2026-11-19 14:46 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 2186 | 70 | 39.2 → 68.4 | 95.0 / 0.0 / 0.0 | 541 / 1508 / 21 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-19 14:50 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 2315 | 138 | 38.8 → 70.7 | 181.9 / 7.9 / 0.0 | 542 / 1567 / 21 |
| dev_C03_wet_coal_mild | 1 | 2026-11-19 14:53 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 2661 | 53 | 39.9 → 65.7 | 77.3 / 0.0 / 0.0 | 532 / 1506 / 21 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-19 14:57 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 4218 | 134 | 38.4 → 73.4 | 189.9 / 20.4 / 0.0 | 542 / 1560 / 21 |
| dev_C05_low_cv_coal | 1 | 2026-11-19 15:03 | 210 | 80 | 1 | 55,881 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 2872 | 188 | 38.8 → 73.8 | 254.3 / 43.3 / 0.0 | 548 / 1572 / 21 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-19 15:07 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 2723 | 71 | 39.9 → 68.4 | 101.5 / 0.0 / 0.0 | 535 / 1506 / 21 |
| dev_D02_low_primary_air | 1 | 2026-11-19 15:12 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 2952 | 231 | 39.6 → 73.8 | 314.6 / 0.1 / 0.0 | 547 / 1508 / 21 |
| dev_D04_low_pa_caught | 1 | 2026-11-19 15:15 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 2289 | 40 | 39.2 → 63.8 | 55.6 / 0.0 / 0.0 | 531 / 1508 / 21 |
| dev_E01_fouling_drift | 1 | 2026-11-19 15:17 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 3 | 39.2 → 39.9 | 0.0 / 0.0 / 0.0 | 501 / 1508 / 21 |
| dev_E02_fouling_drift | 1 | 2026-11-19 15:18 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 3 | 38.8 → 40.7 | 0.0 / 0.0 / 0.0 | 500 / 1508 / 21 |
| dev_E03_fouling_drift | 1 | 2026-11-19 15:18 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 5 | 6 | 38.0 → 41.1 | 3.0 / 0.0 / 0.0 | 527 / 1506 / 21 |
| dev_N03_normal | 1 | 2026-11-19 15:19 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 3 | 2 | 38.0 → 39.2 | 0.0 / 0.0 / 0.0 | 501 / 1506 / 21 |
| dev_N04_normal | 1 | 2026-11-19 15:19 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 6 | 8 | 39.6 → 46.1 | 8.7 / 0.0 / 0.0 | 528 / 1508 / 21 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

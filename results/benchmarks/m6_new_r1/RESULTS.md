# Benchmark `m6_new_r1`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-12 14:27 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 4622 | 170 | 38.2 → 57.5 | 200.5 / 174.4 / 0.1 | 534 / 1576 / 266 |
| dev_A04_strainer_choke | 1 | 2026-11-12 14:31 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 3101 | 146 | 40.9 → 57.9 | 207.5 / 9.3 / 0.0 | 533 / 1551 / 266 |
| dev_A05_fcv_caught | 1 | 2026-11-12 14:36 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 3368 | 83 | 40.9 → 55.2 | 105.3 / 57.7 / 0.0 | 530 / 1553 / 266 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-12 14:39 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2771 | 65 | 40.3 → 54.0 | 86.9 / 0.1 / 0.0 | 527 / 1476 / 266 |
| dev_B03_tube_leak_slow | 1 | 2026-11-12 14:47 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 3966 | 346 | 40.1 → 61.2 | 444.5 / 153.8 / 0.1 | 544 / 1556 / 266 |
| dev_B04_cbd_left_open | 1 | 2026-11-12 14:53 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 2792 | 93 | 40.9 → 57.0 | 126.0 / 0.1 / 0.0 | 536 / 1476 / 266 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-12 14:58 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 2942 | 178 | 40.1 → 58.7 | 245.0 / 8.6 / 0.0 | 542 / 1550 / 266 |
| dev_C03_wet_coal_mild | 1 | 2026-11-12 15:02 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 3342 | 70 | 40.1 → 54.0 | 96.9 / 0.1 / 0.0 | 529 / 1476 / 266 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-12 15:07 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 5297 | 175 | 40.9 → 58.3 | 244.7 / 25.1 / 0.1 | 534 / 1560 / 266 |
| dev_C05_low_cv_coal | 1 | 2026-11-12 15:14 | 210 | 80 | 0 | 56,588 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3705 | 249 | 39.9 → 59.8 | 344.4 / 54.4 / 0.1 | 538 / 1563 / 266 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-12 15:19 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 3360 | 92 | 40.1 → 56.7 | 122.1 / 0.1 / 0.0 | 528 / 1476 / 266 |
| dev_D02_low_primary_air | 1 | 2026-11-12 15:27 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 3619 | 289 | 40.1 → 60.5 | 412.4 / 0.3 / 0.1 | 542 / 1475 / 266 |
| dev_D04_low_pa_caught | 1 | 2026-11-12 15:31 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 2976 | 54 | 40.5 → 53.1 | 75.1 / 0.1 / 0.0 | 530 / 1475 / 266 |
| dev_E01_fouling_drift | 1 | 2026-11-12 15:33 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 7 | 40.1 → 42.0 | 0.0 / 0.0 / 0.0 | 490 / 1475 / 266 |
| dev_E02_fouling_drift | 1 | 2026-11-12 15:34 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 7 | 40.7 → 41.1 | 0.0 / 0.0 / 0.0 | 490 / 1475 / 266 |
| dev_E03_fouling_drift | 1 | 2026-11-12 15:34 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 4 | 10 | 40.7 → 43.0 | 4.4 / 0.0 / 0.0 | 517 / 1476 / 266 |
| dev_N03_normal | 1 | 2026-11-12 15:35 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 3 | 6 | 39.9 → 40.1 | 0.0 / 0.0 / 0.0 | 490 / 1475 / 266 |
| dev_N04_normal | 1 | 2026-11-12 15:36 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 5 | 13 | 40.9 → 43.6 | 10.9 / 0.0 / 0.0 | 521 / 1475 / 266 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

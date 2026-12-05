# Benchmark `m9s128_H_a`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-22 14:12 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 5063 | 189 | 54.3 → 58.7 | 206.9 / 192.4 / 0.1 | 532 / 1562 / 265 |
| dev_A04_strainer_choke | 1 | 2026-11-22 14:15 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 3262 | 160 | 56.0 → 61.0 | 220.7 / 9.3 / 0.0 | 533 / 1544 / 265 |
| dev_A05_fcv_caught | 1 | 2026-11-22 14:17 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 3756 | 92 | 56.2 → 58.5 | 111.0 / 63.1 / 0.0 | 525 / 1551 / 265 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-22 14:19 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 3016 | 72 | 55.6 → 57.4 | 95.9 / 0.1 / 0.0 | 530 / 1473 / 265 |
| dev_B03_tube_leak_slow | 1 | 2026-11-22 14:25 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 4173 | 368 | 55.2 → 56.3 | 458.3 / 163.6 / 0.1 | 541 / 1576 / 265 |
| dev_B04_cbd_left_open | 1 | 2026-11-22 14:28 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 3577 | 120 | 53.9 → 52.1 | 129.6 / 0.1 / 0.0 | 532 / 1473 / 265 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-22 14:32 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 3220 | 200 | 49.4 → 58.1 | 251.3 / 9.1 / 0.1 | 546 / 1553 / 265 |
| dev_C03_wet_coal_mild | 1 | 2026-11-22 14:33 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 3734 | 78 | 54.6 → 57.1 | 101.9 / 0.1 / 0.0 | 523 / 1473 / 265 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-22 14:37 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 5791 | 190 | 53.2 → 58.3 | 252.1 / 27.0 / 0.1 | 532 / 1545 / 265 |
| dev_C05_low_cv_coal | 1 | 2026-11-22 14:41 | 210 | 80 | 0 | 56,588 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3831 | 264 | 56.0 → 59.7 | 354.1 / 56.8 / 0.1 | 546 / 1554 / 265 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-22 14:43 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 3646 | 101 | 56.0 → 58.5 | 134.8 / 0.1 / 0.0 | 525 / 1473 / 265 |
| dev_D02_low_primary_air | 1 | 2026-11-22 14:49 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 3916 | 312 | 54.8 → 58.1 | 436.3 / 0.3 / 0.1 | 539 / 1475 / 265 |
| dev_D04_low_pa_caught | 1 | 2026-11-22 14:50 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 3210 | 58 | 55.6 → 57.1 | 74.2 / 0.1 / 0.0 | 523 / 1473 / 265 |
| dev_E01_fouling_drift | 1 | 2026-11-22 14:51 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 8 | 55.2 → 50.2 | 0.0 / 0.0 / 0.0 | 488 / 1474 / 265 |
| dev_E02_fouling_drift | 1 | 2026-11-22 14:51 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 8 | 49.8 → 47.8 | 0.0 / 0.0 / 0.0 | 488 / 1473 / 265 |
| dev_E03_fouling_drift | 1 | 2026-11-22 14:52 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 8 | 12 | 46.9 → 46.9 | 3.1 / 0.0 / 0.0 | 515 / 1473 / 265 |
| dev_N03_normal | 1 | 2026-11-22 14:52 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 3 | 7 | 45.7 → 44.9 | 0.0 / 0.0 / 0.0 | 488 / 1473 / 265 |
| dev_N04_normal | 1 | 2026-11-22 14:53 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 8 | 14 | 44.2 → 47.3 | 11.7 / 0.0 / 0.0 | 517 / 1474 / 265 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

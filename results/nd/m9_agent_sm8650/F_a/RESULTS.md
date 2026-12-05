# Benchmark `m9s93_F_a`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-20 00:58 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 7301 | 313 | 36.0 → 50.2 | 240.5 / 160.6 / 0.1 | 545 / 1555 / 10 |
| dev_A04_strainer_choke | 1 | 2026-11-20 01:05 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 6534 | 299 | 38.7 → 50.0 | 242.6 / 8.4 / 0.1 | 532 / 1545 / 10 |
| dev_A05_fcv_caught | 1 | 2026-11-20 01:09 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 7157 | 157 | 39.0 → 49.2 | 125.3 / 54.9 / 0.1 | 527 / 1547 / 10 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-20 01:12 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 5876 | 133 | 39.1 → 49.8 | 102.8 / 0.2 / 0.0 | 526 / 1474 / 10 |
| dev_B03_tube_leak_slow | 1 | 2026-11-20 01:24 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 7683 | 640 | 39.3 → 50.8 | 503.5 / 141.8 / 0.2 | 540 / 1561 / 10 |
| dev_B04_cbd_left_open | 1 | 2026-11-20 01:30 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 5868 | 189 | 39.0 → 49.2 | 146.7 / 0.2 / 0.1 | 541 / 1474 / 10 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-20 01:37 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 5857 | 355 | 39.5 → 52.9 | 279.0 / 8.8 / 0.1 | 538 / 1568 / 10 |
| dev_C03_wet_coal_mild | 1 | 2026-11-20 01:43 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 7513 | 145 | 39.1 → 47.7 | 115.9 / 0.2 / 0.0 | 523 / 1473 / 10 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-20 01:51 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 10604 | 350 | 39.0 → 50.4 | 284.7 / 23.0 / 0.1 | 545 / 1551 / 10 |
| dev_C05_low_cv_coal | 1 | 2026-11-20 02:01 | 210 | 80 | 0 | 56,588 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 7314 | 481 | 39.7 → 52.1 | 387.0 / 49.4 / 0.1 | 546 / 1561 / 10 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-20 02:06 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 7593 | 193 | 39.7 → 47.5 | 152.5 / 0.2 / 0.1 | 531 / 1474 / 10 |
| dev_D02_low_primary_air | 1 | 2026-11-20 02:17 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 7601 | 600 | 39.5 → 48.6 | 491.4 / 0.7 / 0.2 | 536 / 1473 / 10 |
| dev_D04_low_pa_caught | 1 | 2026-11-20 02:20 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 6586 | 110 | 39.5 → 46.5 | 86.7 / 0.1 / 0.0 | 523 / 1473 / 10 |
| dev_E01_fouling_drift | 1 | 2026-11-20 02:21 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 8 | 39.5 → 39.5 | 0.0 / 0.0 / 0.0 | 488 / 1474 / 10 |
| dev_E02_fouling_drift | 1 | 2026-11-20 02:22 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 8 | 39.5 → 39.1 | 0.0 / 0.0 / 0.0 | 488 / 1474 / 10 |
| dev_E03_fouling_drift | 1 | 2026-11-20 02:22 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 8 | 14 | 39.0 → 39.7 | 4.1 / 0.0 / 0.0 | 515 / 1474 / 10 |
| dev_N03_normal | 1 | 2026-11-20 02:23 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 4 | 7 | 39.3 → 39.0 | 0.0 / 0.0 / 0.0 | 488 / 1473 / 10 |
| dev_N04_normal | 1 | 2026-11-20 02:24 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 9 | 22 | 38.4 → 41.5 | 12.1 / 0.0 / 0.0 | 518 / 1473 / 10 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

# Benchmark `m9s128_H_b`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-22 14:56 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 4897 | 181 | 43.4 → 57.9 | 207.7 / 179.9 / 0.0 | 539 / 1556 / 264 |
| dev_A04_strainer_choke | 1 | 2026-11-22 15:00 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 3183 | 159 | 46.1 → 57.5 | 218.4 / 8.9 / 0.0 | 543 / 1549 / 264 |
| dev_A05_fcv_caught | 1 | 2026-11-22 15:03 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 3622 | 89 | 45.9 → 58.1 | 104.3 / 60.4 / 0.0 | 525 / 1556 / 264 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-22 15:05 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2917 | 70 | 44.9 → 55.8 | 94.4 / 0.1 / 0.0 | 526 / 1473 / 264 |
| dev_B03_tube_leak_slow | 1 | 2026-11-22 15:12 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 4001 | 356 | 44.4 → 60.1 | 452.1 / 156.2 / 0.1 | 547 / 1560 / 264 |
| dev_B04_cbd_left_open | 1 | 2026-11-22 15:14 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 3014 | 101 | 46.5 → 57.0 | 128.9 / 0.1 / 0.0 | 527 / 1474 / 264 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-22 15:19 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 3056 | 189 | 45.7 → 58.1 | 249.4 / 8.9 / 0.1 | 537 / 1547 / 264 |
| dev_C03_wet_coal_mild | 1 | 2026-11-22 15:21 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 3636 | 75 | 45.9 → 55.0 | 100.4 / 0.1 / 0.0 | 523 / 1473 / 264 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-22 15:25 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 5564 | 185 | 47.1 → 56.3 | 252.5 / 25.4 / 0.1 | 533 / 1550 / 264 |
| dev_C05_low_cv_coal | 1 | 2026-11-22 15:30 | 210 | 80 | 0 | 56,588 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3821 | 260 | 45.7 → 60.1 | 352.2 / 55.4 / 0.1 | 538 / 1554 / 264 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-22 15:33 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 3718 | 101 | 46.7 → 57.1 | 139.9 / 0.1 / 0.0 | 525 / 1474 / 264 |
| dev_D02_low_primary_air | 1 | 2026-11-22 15:39 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 3866 | 310 | 46.1 → 60.2 | 433.2 / 0.3 / 0.1 | 545 / 1474 / 264 |
| dev_D04_low_pa_caught | 1 | 2026-11-22 15:41 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 3162 | 58 | 47.5 → 57.0 | 76.7 / 0.1 / 0.0 | 527 / 1474 / 264 |
| dev_E01_fouling_drift | 1 | 2026-11-22 15:42 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 6 | 8 | 46.7 → 46.1 | 0.0 / 0.0 / 0.0 | 488 / 1473 / 264 |
| dev_E02_fouling_drift | 1 | 2026-11-22 15:42 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 7 | 46.7 → 46.1 | 0.0 / 0.0 / 0.0 | 488 / 1473 / 264 |
| dev_E03_fouling_drift | 1 | 2026-11-22 15:43 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 8 | 12 | 44.4 → 44.4 | 4.1 / 0.0 / 0.0 | 515 / 1473 / 264 |
| dev_N03_normal | 1 | 2026-11-22 15:43 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 3 | 7 | 44.4 → 43.6 | 0.0 / 0.0 / 0.0 | 488 / 1473 / 264 |
| dev_N04_normal | 1 | 2026-11-22 15:44 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 9 | 14 | 42.6 → 46.1 | 11.1 / 0.0 / 0.0 | 520 / 1473 / 264 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

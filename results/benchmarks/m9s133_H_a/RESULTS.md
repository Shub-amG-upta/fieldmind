# Benchmark `m9s133_H_a`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-23 16:12 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 4548 | 162 | 77.2 → 83.4 | 161.7 / 182.1 / 0.0 | 551 / 1564 / 22 |
| dev_A04_strainer_choke | 1 | 2026-11-23 16:15 | 230 | 50 | 1 | 33,104 | – | – | – | 0.93 | – | – | – | 2967 | 142 | 80.7 → 83.8 | 168.6 / 8.1 / 0.0 | 547 / 1580 / 22 |
| dev_A05_fcv_caught | 1 | 2026-11-23 16:16 | 110 | 31 | 6 | 14,504 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 3328 | 73 | 80.7 → 84.6 | 74.4 / 50.6 / 0.0 | 532 / 1558 / 22 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-23 16:17 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2669 | 60 | 81.9 → 84.9 | 67.9 / 0.0 / 0.0 | 533 / 1488 / 22 |
| dev_B03_tube_leak_slow | 1 | 2026-11-23 16:23 | 290 | 117 | 9 | 74,086 | 0.67 | 0.38 | 0.67 | 1.00 | 0.36 / 1.00 | – | – | 3736 | 328 | 81.5 → 84.9 | 336.4 / 158.9 / 0.0 | 553 / 1583 / 22 |
| dev_B04_cbd_left_open | 1 | 2026-11-23 16:25 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 2838 | 90 | 81.9 → 84.2 | 96.7 / 0.0 / 0.0 | 533 / 1488 / 22 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-23 16:28 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 2925 | 174 | 81.9 → 84.6 | 187.4 / 8.3 / 0.0 | 539 / 1567 / 22 |
| dev_C03_wet_coal_mild | 1 | 2026-11-23 16:29 | 190 | 19 | 1 | 14,278 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 3332 | 64 | 83.4 → 83.4 | 73.3 / 0.0 / 0.0 | 537 / 1488 / 22 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-23 16:32 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 5395 | 170 | 81.5 → 85.7 | 194.5 / 26.7 / 0.0 | 538 / 1560 / 22 |
| dev_C05_low_cv_coal | 1 | 2026-11-23 16:37 | 210 | 82 | 2 | 56,213 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3580 | 242 | 82.2 → 85.3 | 259.1 / 67.7 / 0.0 | 549 / 1575 / 22 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-23 16:38 | 170 | 27 | 0 | 21,043 | 0.32 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 3288 | 91 | 82.6 → 85.3 | 104.0 / 0.1 / 0.0 | 534 / 1487 / 22 |
| dev_D02_low_primary_air | 1 | 2026-11-23 16:44 | 250 | 86 | 1 | 68,824 | – | – | – | 0.96 | – | – | – | 3683 | 288 | 70.7 → 84.6 | 336.9 / 0.1 / 0.0 | 551 / 1488 / 22 |
| dev_D04_low_pa_caught | 1 | 2026-11-23 16:45 | 160 | 17 | 1 | 12,180 | – | – | – | 0.92 | – | – | – | 2796 | 51 | 82.6 → 83.4 | 59.0 / 0.0 / 0.0 | 541 / 1487 / 22 |
| dev_E01_fouling_drift | 1 | 2026-11-23 16:45 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 3 | 81.1 → 74.6 | 0.0 / 0.0 / 0.0 | 500 / 1487 / 22 |
| dev_E02_fouling_drift | 1 | 2026-11-23 16:45 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 3 | 73.0 → 69.9 | 0.0 / 0.0 / 0.0 | 500 / 1487 / 22 |
| dev_E03_fouling_drift | 1 | 2026-11-23 16:46 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 5 | 6 | 69.9 → 68.8 | 2.9 / 0.0 / 0.0 | 522 / 1488 / 22 |
| dev_N03_normal | 1 | 2026-11-23 16:46 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 3 | 2 | 68.8 → 65.7 | 0.0 / 0.0 / 0.0 | 500 / 1487 / 22 |
| dev_N04_normal | 1 | 2026-11-23 16:46 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 5 | 8 | 65.3 → 68.8 | 7.4 / 0.0 / 0.0 | 530 / 1488 / 22 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

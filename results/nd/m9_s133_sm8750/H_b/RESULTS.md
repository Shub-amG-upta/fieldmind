# Benchmark `m9s133_H_b`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-23 16:49 | 110 | 70 | 2 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 4443 | 161 | 65.7 → 83.0 | 165.7 / 176.7 / 0.0 | 542 / 1582 / 22 |
| dev_A04_strainer_choke | 1 | 2026-11-23 16:52 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 2920 | 136 | 68.8 → 85.3 | 163.6 / 8.9 / 0.0 | 545 / 1555 / 22 |
| dev_A05_fcv_caught | 1 | 2026-11-23 16:54 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 3180 | 75 | 69.6 → 83.4 | 83.8 / 57.3 / 0.0 | 535 / 1564 / 22 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-23 16:55 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2473 | 57 | 68.4 → 84.2 | 68.2 / 0.0 / 0.0 | 538 / 1488 / 22 |
| dev_B03_tube_leak_slow | 1 | 2026-11-23 17:01 | 290 | 113 | 3 | 75,558 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 3704 | 318 | 67.6 → 86.5 | 337.4 / 147.8 / 0.0 | 554 / 1576 / 22 |
| dev_B04_cbd_left_open | 1 | 2026-11-23 17:03 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 2791 | 88 | 71.9 → 83.0 | 97.7 / 0.0 / 0.0 | 547 / 1488 / 22 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-23 17:06 | 170 | 63 | 1 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 2856 | 170 | 68.8 → 83.4 | 182.8 / 8.1 / 0.0 | 540 / 1558 / 22 |
| dev_C03_wet_coal_mild | 1 | 2026-11-23 17:08 | 190 | 20 | 1 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 3208 | 64 | 69.6 → 84.2 | 78.5 / 0.0 / 0.0 | 530 / 1487 / 22 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-23 17:11 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 5180 | 164 | 68.4 → 84.2 | 193.1 / 25.1 / 0.0 | 543 / 1557 / 22 |
| dev_C05_low_cv_coal | 1 | 2026-11-23 17:16 | 210 | 86 | 9 | 54,467 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3483 | 236 | 69.9 → 83.8 | 260.8 / 55.9 / 0.0 | 542 / 1583 / 22 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-23 17:17 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 3210 | 86 | 71.1 → 84.9 | 105.7 / 0.0 / 0.0 | 534 / 1487 / 22 |
| dev_D02_low_primary_air | 1 | 2026-11-23 17:23 | 250 | 91 | 12 | 63,947 | – | – | – | 0.96 | – | – | – | 3529 | 274 | 69.2 → 85.3 | 316.3 / 0.1 / 0.0 | 548 / 1487 / 22 |
| dev_D04_low_pa_caught | 1 | 2026-11-23 17:24 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 2702 | 50 | 70.3 → 81.5 | 61.7 / 0.0 / 0.0 | 530 / 1488 / 22 |
| dev_E01_fouling_drift | 1 | 2026-11-23 17:24 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 3 | 68.0 → 66.9 | 0.0 / 0.0 / 0.0 | 500 / 1487 / 22 |
| dev_E02_fouling_drift | 1 | 2026-11-23 17:25 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 2 | 3 | 65.7 → 64.9 | 0.0 / 0.0 / 0.0 | 501 / 1487 / 22 |
| dev_E03_fouling_drift | 1 | 2026-11-23 17:25 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 4 | 6 | 64.9 → 64.2 | 3.0 / 0.0 / 0.0 | 523 / 1488 / 22 |
| dev_N03_normal | 1 | 2026-11-23 17:25 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 3 | 2 | 63.8 → 62.6 | 0.0 / 0.0 / 0.0 | 501 / 1487 / 22 |
| dev_N04_normal | 1 | 2026-11-23 17:26 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 6 | 8 | 61.5 → 66.1 | 8.7 / 0.0 / 0.0 | 526 / 1487 / 22 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

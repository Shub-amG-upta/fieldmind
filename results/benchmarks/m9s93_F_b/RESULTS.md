# Benchmark `m9s93_F_b`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-20 06:28 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 7359 | 314 | 36.3 → 53.2 | 232.7 / 162.8 / 0.1 | 541 / 1556 / 264 |
| dev_A04_strainer_choke | 1 | 2026-11-20 06:36 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 6526 | 298 | 38.6 → 52.5 | 244.5 / 8.4 / 0.1 | 524 / 1537 / 257 |
| dev_A05_fcv_caught | 1 | 2026-11-20 06:42 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 7233 | 158 | 39.3 → 50.5 | 119.7 / 55.1 / 0.0 | 521 / 1546 / 14 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-20 06:46 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 5946 | 132 | 39.3 → 50.5 | 104.1 / 0.2 / 0.0 | 525 / 1469 / 14 |
| dev_B03_tube_leak_slow | 1 | 2026-11-20 06:58 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 7682 | 641 | 39.0 → 53.6 | 512.5 / 144.1 / 0.2 | 545 / 1565 / 14 |
| dev_B04_cbd_left_open | 1 | 2026-11-20 07:05 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 5900 | 189 | 39.0 → 51.7 | 146.2 / 0.2 / 0.1 | 524 / 1469 / 14 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-20 07:13 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 5852 | 357 | 39.1 → 50.9 | 276.6 / 9.1 / 0.1 | 530 / 1554 / 14 |
| dev_C03_wet_coal_mild | 1 | 2026-11-20 07:18 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 7515 | 146 | 39.3 → 46.7 | 116.0 / 0.2 / 0.0 | 519 / 1469 / 14 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-20 07:26 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 10706 | 350 | 38.7 → 53.2 | 283.4 / 23.2 / 0.1 | 529 / 1541 / 14 |
| dev_C05_low_cv_coal | 1 | 2026-11-20 07:36 | 210 | 80 | 0 | 56,588 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 7312 | 480 | 38.6 → 53.9 | 394.3 / 50.2 / 0.1 | 536 / 1562 / 14 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-20 07:43 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 7572 | 194 | 38.6 → 48.6 | 157.0 / 0.2 / 0.0 | 521 / 1469 / 14 |
| dev_D02_low_primary_air | 1 | 2026-11-20 07:55 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 7607 | 600 | 39.0 → 51.9 | 494.5 / 0.7 / 0.2 | 538 / 1469 / 14 |
| dev_D04_low_pa_caught | 1 | 2026-11-20 08:00 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 6655 | 110 | 38.6 → 47.1 | 87.0 / 0.1 / 0.0 | 519 / 1469 / 14 |
| dev_E01_fouling_drift | 1 | 2026-11-20 08:02 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 8 | 38.0 → 39.3 | 0.0 / 0.0 / 0.0 | 483 / 1469 / 14 |
| dev_E02_fouling_drift | 1 | 2026-11-20 08:03 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 7 | 38.6 → 39.1 | 0.0 / 0.0 / 0.0 | 484 / 1469 / 14 |
| dev_E03_fouling_drift | 1 | 2026-11-20 08:03 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 7 | 14 | 38.7 → 39.0 | 4.5 / 0.0 / 0.0 | 510 / 1469 / 14 |
| dev_N03_normal | 1 | 2026-11-20 08:04 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 4 | 7 | 38.7 → 38.7 | 0.0 / 0.0 / 0.0 | 483 / 1469 / 14 |
| dev_N04_normal | 1 | 2026-11-20 08:05 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 8 | 21 | 38.0 → 41.5 | 12.0 / 0.0 / 0.0 | 513 / 1469 / 14 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

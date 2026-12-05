# Benchmark `m9s93_D_b`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-20 11:26 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 4707 | 177 | 37.8 → 57.7 | 206.6 / 175.2 / 0.1 | 534 / 1552 / 260 |
| dev_A04_strainer_choke | 1 | 2026-11-20 11:31 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 3092 | 153 | 38.6 → 56.6 | 214.7 / 7.7 / 0.1 | 522 / 1551 / 257 |
| dev_A05_fcv_caught | 1 | 2026-11-20 11:36 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 3543 | 87 | 38.4 → 54.3 | 108.4 / 57.6 / 0.0 | 520 / 1542 / 257 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-20 11:39 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2828 | 69 | 38.2 → 90.3 | 91.2 / 0.1 / 0.0 | 530 / 1469 / 257 |
| dev_B03_tube_leak_slow | 1 | 2026-11-20 11:48 | 290 | 111 | 0 | 76,319 | 0.68 | 0.38 | 0.68 | 1.00 | 0.36 / 1.00 | – | – | 3993 | 349 | 38.6 → 59.0 | 442.6 / 153.6 / 0.1 | 547 / 1556 / 257 |
| dev_B04_cbd_left_open | 1 | 2026-11-20 11:53 | 110 | 32 | 0 | 24,253 | – | – | – | 1.00 | – | – | – | 2944 | 98 | 38.2 → 55.2 | 132.0 / 0.1 / 0.0 | 522 / 1469 / 257 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-20 11:59 | 170 | 62 | 0 | 46,842 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 2997 | 185 | 38.6 → 59.8 | 244.9 / 8.6 / 0.1 | 527 / 1542 / 257 |
| dev_C03_wet_coal_mild | 1 | 2026-11-20 12:04 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 3515 | 73 | 39.0 → 52.5 | 101.2 / 0.1 / 0.0 | 529 / 1469 / 257 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-20 12:10 | 110 | 58 | 0 | 40,725 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 5510 | 182 | 39.0 → 57.9 | 252.5 / 25.1 / 0.0 | 531 / 1569 / 257 |
| dev_C05_low_cv_coal | 1 | 2026-11-20 12:18 | 210 | 80 | 0 | 56,588 | 0.19 | 0.37 | – | 1.00 | 0.30 / 0.75 | – | – | 3761 | 255 | 38.6 → 59.8 | 345.4 / 54.4 / 0.1 | 534 / 1548 / 257 |
| dev_C06_wet_coal_repeat | 1 | 2026-11-20 12:23 | 170 | 27 | 0 | 21,043 | 0.30 | 0.81 | – | 0.97 | 0.33 / 0.75 | – | – | 3632 | 97 | 39.0 → 54.8 | 136.6 / 0.1 / 0.0 | 521 / 1468 / 257 |
| dev_D02_low_primary_air | 1 | 2026-11-20 12:31 | 250 | 85 | 0 | 68,824 | – | – | – | 0.96 | – | – | – | 3810 | 305 | 39.0 → 62.4 | 424.5 / 0.3 / 0.1 | 534 / 1469 / 257 |
| dev_D04_low_pa_caught | 1 | 2026-11-20 12:36 | 160 | 16 | 0 | 12,180 | – | – | – | 0.92 | – | – | – | 3056 | 56 | 38.2 → 51.2 | 76.2 / 0.1 / 0.0 | 518 / 1469 / 257 |
| dev_E01_fouling_drift | 1 | 2026-11-20 12:38 | 390 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 7 | 39.1 → 39.9 | 0.0 / 0.0 / 0.0 | 483 / 1468 / 257 |
| dev_E02_fouling_drift | 1 | 2026-11-20 12:39 | 350 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | – | 3 | 7 | 38.2 → 39.5 | 0.0 / 0.0 / 0.0 | 484 / 1468 / 257 |
| dev_E03_fouling_drift | 1 | 2026-11-20 12:40 | 310 | 1 | 0 | 707 | – | – | – | 1.00 | – | – | – | 8 | 12 | 37.4 → 40.3 | 4.0 / 0.0 / 0.0 | 510 / 1468 / 257 |
| dev_N03_normal | 1 | 2026-11-20 12:40 | 110 | 0 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 4 | 7 | 39.0 → 39.3 | 0.0 / 0.0 / 0.0 | 483 / 1468 / 257 |
| dev_N04_normal | 1 | 2026-11-20 12:41 | 170 | 2 | 0 | 1,520 | – | – | – | 1.00 | – | – | 1.41 | 9 | 13 | 37.4 → 41.7 | 10.0 / 0.0 / 0.0 | 512 / 1468 / 257 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

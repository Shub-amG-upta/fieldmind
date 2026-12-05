# Benchmark `m9s133_H_a`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-22 15:55 | 110 | 69 | 2 | 38,661 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 4432 | 162 | 74.6 → 82.6 | 156.7 / 182.8 / 0.0 | 539 / 1573 / 281 |
| dev_A04_strainer_choke | 1 | 2026-11-22 15:58 | 230 | 52 | 3 | 33,104 | – | – | – | 0.93 | – | – | – | 2954 | 142 | 80.7 → 84.6 | 162.7 / 9.3 / 0.0 | 551 / 1559 / 281 |
| dev_A05_fcv_caught | 1 | 2026-11-22 15:59 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 3298 | 79 | 82.6 → 84.6 | 80.6 / 65.8 / 0.0 | 536 / 1557 / 281 |
| dev_A06_fcv_seize_repeat | 1 | 2026-11-22 16:01 | 120 | 23 | 0 | 14,863 | 0.03 | 0.03 | 0.03 | 0.71 | 0.33 / 1.00 | – | – | 2618 | 59 | 81.9 → 84.2 | 68.3 / 0.0 / 0.0 | 537 / 1480 / 281 |
| dev_B03_tube_leak_slow | 1 | 2026-11-22 16:06 | 290 | 164 | 93 | 45,995 | 0.67 | 0.38 | 0.67 | 1.00 | 0.36 / 1.00 | – | – | 3236 | 320 | 82.2 → 83.4 | 247.5 / 136.7 / 0.0 | 561 / 1566 / 281 |
| dev_B04_cbd_left_open | 1 | 2026-11-22 16:08 | 110 | 39 | 14 | 19,226 | – | – | – | 1.00 | – | – | – | 2788 | 86 | 80.3 → 86.1 | 79.2 / 0.1 / 0.0 | 535 / 1480 / 281 |
| dev_B05_tube_leak_repeat | 1 | 2026-11-22 16:11 | 170 | 79 | 38 | 30,469 | 1.00 | 0.69 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 2760 | 155 | 81.5 → 83.8 | 129.6 / 8.2 / 0.0 | 542 / 1559 / 281 |
| dev_C03_wet_coal_mild | 1 | 2026-11-22 16:12 | 190 | 19 | 0 | 15,109 | 0.87 | 0.93 | – | 1.00 | 0.33 / 0.75 | – | – | 3293 | 64 | 80.7 → 84.2 | 77.7 / 0.0 / 0.0 | 529 / 1488 / 281 |
| dev_C04_feeder_trip_caught | 1 | 2026-11-22 16:15 | 110 | 58 | 2 | 39,249 | 0.77 | 0.60 | 0.77 | 0.96 | 0.23 / 1.00 | – | – | 5084 | 158 | 69.6 → 83.0 | 186.3 / 24.9 / 0.0 | 546 / 1557 / 281 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

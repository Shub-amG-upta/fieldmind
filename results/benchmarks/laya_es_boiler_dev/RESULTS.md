# Benchmark `laya_es_boiler_dev`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml,configs/laya_board.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `laya-7b928d8-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

bev ideas switches: `explain=on,clear_skip=on`. Laya on llama-server on npu. bev idea calls: answered by Laya on llama-server (failed = no answer, which makes the run invalid and is not kept; rejected = refused by the gate's check). used = an answer that changed what the agent did; shadow = asked and only logged. Decode tokens per tick: answer tokens written by every model per tick (bev writes none).

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | bev idea calls / failed / rejected | bev used / shadow | decode tokens per tick | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A01_fcv_seize | 1 | 2026-11-08 12:00 | 130 | 62 | 31 / 0 / 0 | 31 / 0 | 1.89 | 0 | 19,162 | 0.51 | 0.02 | 0.40 | 0.99 | 0.29 / 1.00 | – | – | 1589 | 53 | 44.0 → 53.9 | 33.1 / 0.1 / 14.0 | 523 / 1476 / 160 |
| dev_A02_fcv_seize_fast | 1 | 2026-11-08 12:02 | 80 | 83 | 36 / 0 / 0 | 40 / 0 | 6.99 | 0 | 26,089 | 0.62 | 0.47 | 0.03 | 1.00 | 0.29 / 1.00 | 5.7 | – | 3281 | 83 | 44.4 → 56.6 | 38.9 / 113.7 / 14.3 | 527 / 1560 / 196 |
| dev_B01_tube_leak | 1 | 2026-11-08 12:04 | 170 | 115 | 54 / 0 / 0 | 65 / 0 | 3.59 | 0 | 39,976 | 0.95 | 0.47 | 0.95 | 1.00 | 0.57 / 1.00 | – | – | 1717 | 104 | 46.7 → 57.5 | 59.8 / 65.5 / 13.9 | 529 / 1554 / 172 |
| dev_B02_tube_leak_fast | 1 | 2026-11-08 12:06 | 80 | 39 | 19 / 0 / 0 | 34 / 0 | 1.98 | 0 | 13,075 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 / 0.75 | – | – | 1355 | 33 | 46.7 → 54.0 | 21.2 / 0.1 / 2.6 | 522 / 1476 / 153 |
| dev_C01_wet_coal | 1 | 2026-11-08 12:07 | 170 | 50 | 25 / 0 / 0 | 27 / 0 | 1.18 | 0 | 17,325 | 0.55 | 0.72 | – | 0.91 | 0.40 / 1.00 | – | – | 1780 | 48 | 44.6 → 53.2 | 28.5 / 0.1 / 12.2 | 522 / 1476 / 173 |
| dev_C02_feeder_trip | 1 | 2026-11-08 12:10 | 100 | 96 | 42 / 0 / 0 | 42 / 0 | 6.38 | 0 | 32,308 | 0.60 | 0.91 | 0.13 | 0.93 | 0.27 / 1.00 | – | – | 3418 | 92 | 44.0 → 57.5 | 45.3 / 112.1 / 13.1 | 528 / 1555 / 184 |
| dev_D01_high_cv_coal | 1 | 2026-11-08 12:14 | 310 | 221 | 107 / 0 / 0 | 143 / 0 | 3.35 | 0 | 75,676 | 0.80 | 0.78 | 0.80 | 0.98 | 0.44 / 1.00 | 82.3 | – | 1985 | 222 | 46.7 → 61.0 | 122.5 / 72.2 / 54.5 | 540 / 1557 / 217 |
| dev_D03_high_cv_severe | 1 | 2026-11-08 12:16 | 150 | 90 | 45 / 0 / 0 | 76 / 0 | 2.40 | 0 | 29,557 | 0.94 | 0.94 | 0.94 | 0.92 | 0.57 / 1.00 | 43.2 | – | 1866 | 86 | 48.4 → 57.5 | 50.2 / 0.1 / 18.6 | 526 / 1476 / 203 |
| dev_N01_normal | 1 | 2026-11-08 12:17 | 80 | 0 | 0 / 0 / 0 | 0 / 0 | 0.00 | 0 | 0 | – | – | – | 1.00 | – | – | 0.00 | 3 | 7 | 46.9 → 46.7 | 0.0 / 0.0 / 0.0 | 490 / 1475 / 106 |
| dev_N02_normal | 1 | 2026-11-08 12:17 | 110 | 2 | 1 / 0 / 0 | 1 / 0 | 0.07 | 0 | 615 | – | – | – | 1.00 | – | – | 1.09 | 5 | 8 | 45.3 → 45.9 | 1.1 / 0.0 / 0.2 | 505 / 1475 / 136 |

## bev ideas per episode

| episode | run | idea | calls | failed | rejected | used | shadow | other counters |
|---|---|---|---|---|---|---|---|---|
| dev_A01_fcv_seize | 1 | explain | 31 | 0 | 0 | 31 | 0 | over_limit 0 |
| dev_A02_fcv_seize_fast | 1 | clear_skip | 0 | 0 | 0 | 4 | 0 | – |
| dev_A02_fcv_seize_fast | 1 | explain | 36 | 0 | 0 | 36 | 0 | over_limit 0 |
| dev_B01_tube_leak | 1 | clear_skip | 0 | 0 | 0 | 11 | 0 | – |
| dev_B01_tube_leak | 1 | explain | 54 | 0 | 0 | 54 | 0 | over_limit 0 |
| dev_B02_tube_leak_fast | 1 | clear_skip | 0 | 0 | 0 | 15 | 0 | – |
| dev_B02_tube_leak_fast | 1 | explain | 19 | 0 | 0 | 19 | 0 | over_limit 0 |
| dev_C01_wet_coal | 1 | clear_skip | 0 | 0 | 0 | 2 | 0 | – |
| dev_C01_wet_coal | 1 | explain | 25 | 0 | 0 | 25 | 0 | over_limit 0 |
| dev_C02_feeder_trip | 1 | explain | 42 | 0 | 0 | 42 | 0 | over_limit 0 |
| dev_D01_high_cv_coal | 1 | clear_skip | 0 | 0 | 0 | 36 | 0 | – |
| dev_D01_high_cv_coal | 1 | explain | 107 | 0 | 0 | 107 | 0 | over_limit 0 |
| dev_D03_high_cv_severe | 1 | clear_skip | 0 | 0 | 0 | 31 | 0 | – |
| dev_D03_high_cv_severe | 1 | explain | 45 | 0 | 0 | 45 | 0 | over_limit 0 |
| dev_N02_normal | 1 | explain | 1 | 0 | 0 | 1 | 0 | over_limit 0 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

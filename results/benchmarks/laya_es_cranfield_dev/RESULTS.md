# Benchmark `laya_es_cranfield_dev`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml,configs/cranfield.yaml,configs/laya_board.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `laya-7b928d8-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. Plant data: REAL rig data (Cranfield three-phase flow facility, Ruiz-Carcel et al. 2015).

bev ideas switches: `explain=on,clear_skip=on`. Laya on llama-server on npu. bev idea calls: answered by Laya on llama-server (failed = no answer, which makes the run invalid and is not kept; rejected = refused by the gate's check). used = an answer that changed what the agent did; shadow = asked and only logged. Decode tokens per tick: answer tokens written by every model per tick (bev writes none).

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | bev idea calls / failed / rejected | bev used / shadow | decode tokens per tick | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cf_F1_1.2_air_line_blockage | 1 | 2026-11-08 11:43 | 139 | 140 | 67 / 0 / 0 | 70 / 0 | 4.50 | 0 | 38,578 | 0.50 | 0.42 | 0.50 | 0.95 | – | – | – | 3284 | 109 | 38.7 → 53.2 | 66.1 / 54.2 / 21.3 | 534 / 1567 / 240 |
| cf_F2_2.2_water_line_blockage | 1 | 2026-11-08 11:45 | 107 | 69 | 29 / 0 / 0 | 29 / 0 | 3.44 | 0 | 17,243 | 0.32 | 0.32 | 0.32 | 1.00 | – | – | – | 2274 | 53 | 41.7 → 54.4 | 31.8 / 33.6 / 7.6 | 526 / 1559 / 181 |
| cf_F3_3.2_top_separator_input_blockage | 1 | 2026-11-08 11:48 | 200 | 182 | 78 / 0 / 0 | 106 / 0 | 4.58 | 0 | 46,282 | 0.04 | 0.00 | 0.04 | 0.96 | – | – | – | 2804 | 140 | 41.7 → 57.9 | 89.3 / 95.3 / 22.1 | 539 / 1574 / 218 |
| cf_F4_4.2_open_direct_bypass | 1 | 2026-11-08 11:52 | 139 | 147 | 66 / 0 / 0 | 68 / 0 | 5.91 | 0 | 40,551 | 0.05 | 0.00 | 0.05 | 1.00 | – | – | – | 3098 | 126 | 41.1 → 57.1 | 71.1 / 126.2 / 20.9 | 535 / 1556 / 218 |
| cf_F5_5.1_slugging_conditions | 1 | 2026-11-08 11:57 | 75 | 233 | 115 / 0 / 0 | 117 / 0 | 12.75 | 0 | 63,575 | 0.33 | 0.34 | 0.33 | 0.91 | – | – | – | 3693 | 188 | 42.8 → 57.9 | 120.2 / 34.0 / 45.2 | 540 / 1565 / 230 |
| cf_F6_6.1_pressurization_of_the_2in_line | 1 | 2026-11-08 11:58 | 84 | 37 | 18 / 0 / 0 | 22 / 0 | 1.60 | 0 | 7,998 | 0.94 | 0.97 | 0.94 | 1.00 | – | – | – | 1251 | 27 | 43.2 → 50.2 | 17.9 / 0.0 / 4.7 | 519 / 1476 / 181 |

## bev ideas per episode

| episode | run | idea | calls | failed | rejected | used | shadow | other counters |
|---|---|---|---|---|---|---|---|---|
| cf_F1_1.2_air_line_blockage | 1 | clear_skip | 0 | 0 | 0 | 3 | 0 | – |
| cf_F1_1.2_air_line_blockage | 1 | explain | 67 | 0 | 0 | 67 | 0 | over_limit 0 |
| cf_F2_2.2_water_line_blockage | 1 | explain | 29 | 0 | 0 | 29 | 0 | over_limit 0 |
| cf_F3_3.2_top_separator_input_blockage | 1 | clear_skip | 0 | 0 | 0 | 28 | 0 | – |
| cf_F3_3.2_top_separator_input_blockage | 1 | explain | 78 | 0 | 0 | 78 | 0 | over_limit 0 |
| cf_F4_4.2_open_direct_bypass | 1 | clear_skip | 0 | 0 | 0 | 2 | 0 | – |
| cf_F4_4.2_open_direct_bypass | 1 | explain | 66 | 0 | 0 | 66 | 0 | over_limit 0 |
| cf_F5_5.1_slugging_conditions | 1 | clear_skip | 0 | 0 | 0 | 2 | 0 | – |
| cf_F5_5.1_slugging_conditions | 1 | explain | 115 | 0 | 0 | 115 | 0 | over_limit 0 |
| cf_F6_6.1_pressurization_of_the_2in_line | 1 | clear_skip | 0 | 0 | 0 | 4 | 0 | – |
| cf_F6_6.1_pressurization_of_the_2in_line | 1 | explain | 18 | 0 | 0 | 18 | 0 | over_limit 0 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

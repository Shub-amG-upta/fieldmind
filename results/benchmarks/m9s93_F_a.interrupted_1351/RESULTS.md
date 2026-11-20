# Benchmark `m9s93_F_a`

Architecture **multi**, mode **lockstep**, overlay `configs/bev_ideas.yaml`, merge rule `hybrid`, models npu: `Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, cpu: `gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf`, bev: `bev-decider-0.4B-backbone-Q8_0.gguf`. Agent code ran on the laptop and only model calls on the board, so tick times are laptop times. Energy not measured. All plant data is synthetic.

Group top-1 is the share of scored ticks (fault onset onward) whose published rank-1 cause is in the true case's look-alike group; belief group top-1 is the same for the code-only ranking. A held-out true case has no exact top-1. Unusable = a model answer that was not used (wrong format, failed call, rejected note reading). Settings and every run, stopped ones included: `test.json`.

| episode | run | finished | ticks | model calls | unusable | tokens in | group top-1 | belief group top-1 | exact top-1 | faithfulness | actions P / R | lead time min | false alarms /h | tick p95 ms | wall s | chip C | server CPU s npu / cpu / bev | peak RSS MB npu / cpu / bev |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev_A03_bfp_suction | 1 | 2026-11-19 13:33 | 110 | 68 | 0 | 39,256 | 0.45 | 0.24 | 0.29 | 1.00 | 0.29 / 1.00 | 4.5 | – | 7345 | 315 | 32.5 → 51.7 | 239.6 / 159.2 / 0.1 | 532 / 1576 / 265 |
| dev_A04_strainer_choke | 1 | 2026-11-19 13:43 | 230 | 49 | 0 | 33,104 | – | – | – | 0.93 | – | – | – | 6593 | 300 | 35.5 → 50.9 | 248.7 / 5.6 / 0.1 | 535 / 1548 / 265 |
| dev_A05_fcv_caught | 1 | 2026-11-19 13:50 | 110 | 29 | 0 | 16,725 | 0.00 | 0.00 | 0.00 | 1.00 | 0.38 / 0.75 | – | – | 7253 | 159 | 35.6 → 50.0 | 124.7 / 54.7 / 0.1 | 526 / 1566 / 265 |

Board resources (on-board sampler, once a second, per episode): CPU seconds and peak memory of each model server. The NPU has no readable usage counter; its work shows as the NPU lane's call time. Supply power, if the board exposes it, is in each summary's `meta.resources`; energy is never estimated.

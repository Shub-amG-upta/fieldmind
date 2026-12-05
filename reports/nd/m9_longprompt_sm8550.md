# M9-S102 (7.5 on the phone: long prompts and multi-turn chats, Llama 3.2 1B, SM8550 / v73) — report

## Status
DONE (with one break). **Long prompts (L): registered reading 1, "the fix holds"** — the default varies in both D arms
(share 0.898 / 0.927; 4 and 2 of 27 prompts varying), the fix (`GGML_HEXAGON_NHVX=1`) is bit-identical in both F arms (share 1.000,
0 varying, 0 null, 0 failed). **Multi-turn chats (M): no fix reading** — the default does not vary (share 1.000 in both D arms),
so the set fails validity (registered: "a set whose D does not vary is reported but gives no fix reading").
Run 20 Nov 17:24–21:15 (laptop time), Gagan's unplug break 19:35–20:33.

## Results (Llama 3.2 1B Q4_0 e98128a5…, NPU lane, laptop port 8090, date pinned)

| arm | set | threads | share | prompts varying | odd | null | failed | median call s | prompt tokens (median) |
|---|---|---|---|---|---|---|---|---|---|
| D_a | L | 4 | 0.8981 | 4 / 27 | 4 | 0 | 0 | 4.719 | 2636 |
| D_a | M | 4 | 1.0000 | 0 / 20 | 0 | 0 | 0 | 1.587 | 780.5 |
| F_a | L | 1 | 1.0000 | 0 | 0 | 0 | 0 | 11.623 | 2636 |
| F_a | M | 1 | 1.0000 | 0 | 0 | 0 | 0 | 3.352 | 780.5 |
| F_b | L | 1 | 1.0000 | 0 | 0 | 0 | 0 | 11.656 | 2636 |
| F_b | M | 1 | 1.0000 | 0 | 0 | 0 | 0 | 3.454 | 780.5 |
| D_b | L | 4 | 0.9265 | 2 / 27 | 2 | 0 | 0 | 4.826 | 2636 |
| D_b | M | 4 | 1.0000 | 0 | 0 | 0 | 0 | 1.590 | 780.5 |

Cost of the 1-thread fix on long prompts: 11.64 / 4.77 = **2.4×** (the HMX-cap build was not used here; registered design).

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s102.sh` to "M9-S102 done" (21:15:00), resumed after the break; `bench.nd_probs analyse` per set |
| self-tests | `tests/test_nd_probs.py` + `tests/test_board_env.py`: 28 passed (20:2x, with the new cache-switch test) |
| independent re-derivation | prompts varying recounted from (token id, IEEE-754 bytes of the log-prob) tuples, first 2 calls set aside: 4 / 0 / 0 / 0 / 0 / 0 / 2 / 0 = the driver's figures, relative difference 0 |
| mutation check | `ND_HOST_PORT_OFFSET` ignored fails `test_host_port_offset_moves_only_the_laptop_side` (M9-S96; code unchanged) |

## Validity
`hwinfo: threads 4` in D, 1 in F; date check honoured (plain "20 Nov 2026", pinned "26 Jul 2024"), every row pinned. Phone cooled
≤ 45.0 °C before each arm. L: D share < 0.95 in both arms — valid. M: D share 1.000 — no reading.

## Direction checks
| claim | expected | measured | OK/FAIL |
|---|---|---|---|
| L: fix holds | 1 | 1 | OK |
| M: fix holds | 1 | no reading (D clean) | – |
| D varies more on long prompts than on agent prompts (not a reading) | yes | L 4 / 2 of 27 vs M9-S96 agent prompts 0 / 20 | OK |

## Constants introduced
None (phone cooling 45.0 °C as M9-S96).

## Numbers that changed
None registered. For the paper: **v73 shows the race on long prompts at the default, and the fix removes it** (with ST-1 on the
phone). Multi-turn chats (~780 tokens) are clean even at the default on this chip with the 1B.

## Disagreements recorded, not resolved
- **Break (Gagan unplugging, 19:35):** F_b's long set was complete (135 / 135) and kept; F_b's multi-turn set was cut at 31 / 100
  and set aside unscored (`F_b.interrupted_1935/`); F_b_M was rerun in full after the restart. G's error: the whole F_b was first
  moved aside, then the finished L half restored (logged in `m9_s102.out`). D_b ran after a 1 h gap instead of straight after F_b.
- 1B on v73 vs 3B on v75 / v79 (M9-S94 on the SM8650): not the same model; not compared.

## Blocked / needs a decision
None.

## What I could not verify
- Phone background services (consumer device). Board / phone clock not used; laptop times.

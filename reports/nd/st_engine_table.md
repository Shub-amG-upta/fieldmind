# Engine × stress table (TASKS 8.6) — S, 2026-11-20 14:35 (laptop clock)

Odd calls = calls that differ from the prompt's most common reply (`bench.nd_stress analyse`, first 2 calls set aside, as ST-1).
**Audit 21 Nov (`audit_2026-11-21.md` §1):** for llama.cpp rows "differ" means the **token record** (token ids + top-20
log-probabilities); Genie, LiteRT and Intel rows are reply text / token ids. Reply-text counts for llama.cpp are given in
brackets as **[text: …]**; compare runtimes on those. Every cell is from a finished run; "–" = not run. Each M9 / ST run was registered before its first call
(`reports/nd/m9_cause_prereg.md`). Chips: **v75** = SM8650 (8 Gen 3, ours), **v79** = SM8750 (8 Elite, G's QIDK), **v73** =
SM8550 (8 Gen 2, OnePlus Open). Llama 3.2 3B unless marked 1B; Gemma 3 1B for LiteRT. Synthetic / public prompts only.

## 1. Stress test ST-1 (12 long prompts, 1,400 / 1,900–2,500 tokens, 300 calls back to back; CPU / GPU 96 calls)

| engine, setting | v75 | v79 | v73 (1B) |
|---|---|---|---|
| llama.cpp NPU, default threads | **varies**: 12 / 12 prompts, 285 odd [text: 11 / 12, 42] | **varies**: 12 / 12, 265 odd, 45 garbage [text: 12 / 12, 91] | **varies**: 4 / 12, 5 odd (chip ≤ 65 °C) [text: 1 / 12, 1] |
| llama.cpp NPU, HMX-only cap 1 (the fix) | holds, 0 | holds, 0 | holds, 0 |
| llama.cpp NPU, fewest threads (v75 1, v79 3) | holds, 0 | holds, 0 | holds, 0 |
| llama.cpp board CPU | holds, 0 / 96 (22.9 s) | holds, 0 / 96 (20.9 s) | holds, 0 / 96 (15.4 s, rerun G2b) |
| llama.cpp board GPU | holds, 0 / 96 (15.4 s) | holds, 0 / 96 (8.9 s) | holds, 0 / 96 (56.8 s) |
| Genie (QNN HTP), n-threads 3 | 1 odd (call 251, ~95 °C) + 1 segfault (3B) | **varies**: 3 odd (calls 77 / 267 / 291, 87–95 °C) (1B) | not run (needs the v73 export) |
| LiteRT CPU (Gemma 3 1B) | – | holds, 0 / 94 | – |
| Mac Metal / Mac CPU (G6, G7: 3B and 8B) | holds, 0 / 300 Metal, 0 / 96 CPU (Mac M5) | | |
| **Apple Neural Engine, full Llama 3.2 1B (ST-1a, Core ML / ANEMLL)** | **holds: 0 odd in 2,100 calls at record, token-id and text level** (A 300, L 900, A2 300 with 200-token answers, B 300 with all CPU cores loaded) | | |
| **Intel Meteor Lake NPU, Llama 3.2 3B (ST-1i, OpenVINO)** | **holds: 0 / 1,800 by token ids** (a 300, b 300, L 900, A2 300) | | |

## 2. Harsher Genie stress ST-2 (one lever per arm; 1,400-token prompts for A2)

| lever | v75, Genie 3B | v79, Genie 1B |
|---|---|---|
| A2: answers up to 200 tokens (300 calls) | holds, 0 / 300 (median 12.2 s) | **varies**, 6 / 6 prompts, 36 odd (first call 57, 89 °C) |
| T: n-threads 8 (300) | holds, 0 / 300 | **varies**, 8 / 12, 13 odd |
| L: 900 calls, no cooling | 0 odd / 899 ok (1 segfault, call 18) | **late failures**, 12 / 12, 30 odd, all after call 194 |
| n-threads 1 (300; G5) | – | **varies**, 6 / 12, 7 odd |
| B: CPU lane loaded alongside | void: board rebooted 40 s in (cpu 98.8 °C) | dropped (safety) |
| **all Genie calls** | **1 odd in ~1,800** | **89 odd in ~2,100** |

Model size differs between the two columns (3B vs 1B), so chip and model are not separated (needs the Genie 1B export for v75).

## 3. Long sessions, long prompts, the agent (llama.cpp NPU, date pinned)

| run | default | the fix |
|---|---|---|
| M9-S99 v79 3B, agent prompts, 300 calls back to back × 2 | 214 / 217 odd [text: 25 / 18] | HMX cap 1: 0 / 0 (cost ~2 %) |
| M9-S97 v79 1B, 300 × 2 | 90 / 77 odd (3 in calls 1–100) [text: 10 / 4] | HMX cap 1: 0 / 0 |
| M9-S94 v75 long prompts (27 FaultExplainer prompts, ~2,640 tokens, × 5 × 2) | 27 / 27 prompts vary, 106 / 106 odd of 135 (D_a / D_b) [text: 13 / 16 prompts, 28 / 29] | 1 thread: 0 / 0 (cost 2.0×) |
| M9-S94 v75 multi-turn chats (20 × 5 × 2) | 20 / 20 vary, 72 / 66 odd of 100 (D_a / D_b) [text: 6 / 3 prompts, 6 / 3] | 1 thread: 0 / 0 |
| M9-S93 v75 the agent, 18 episodes, 3,560 ticks × 2 | replies differ 86, published top cause 4, actions 4, state / escalation 0 | 1 thread: 0 / 3,560 |
| M9-S95 v79 the agent | replies differ 73 / 3,555, top cause 0, top 3 5 | 0 / 3,560 |

## 4. The date (8.4)

- **Genie:** `bench/nd_genie.py` sends a fully rendered prompt (`raw`, chat template already in the text); the Genie dialog
  (`basic`) adds no template and reads no clock. Every ST-1 / ST-2 Genie prompt carries the same frozen line
  `Today Date: 23 Sep 2023` (12 / 12 in `nd_stress_genie.json`, 6 / 6 in `_1400`).
- **LiteRT:** the same 12 texts (12 / 12 `Today Date: 23 Sep 2023`); the runner's raw mode turns the model template off;
  Gemma 3's own template has no date line in any case.
- **So no Genie or LiteRT difference in these tables can come from a date change.** (Noted: LiteRT's Gemma reads
  Llama-3-formatted text; constant across calls, so it does not affect repeatability, only answer quality.)

## Reading across the tables

Only **Qualcomm** NPU paths change answers: the two other NPU makers tested, Intel (OpenVINO, 1,800 calls) and Apple (Core ML, a full LLM, 2,100 calls), repeat exactly. llama.cpp's NPU default varies on all three chips and the HMX-only cap removes it on all three
(1.06× on v75 / v79 short runs, ~2 % on v79 at 300 calls, 1.10× on v73). Qualcomm's Genie varies under every lever on v79
(1B) and almost never on v75 (3B). CPU, GPU and LiteRT CPU hold everywhere tested.

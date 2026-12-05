# M9-S101: LiteRT-LM on the SM8650 NPU, ordinary use (S, scored 21 Nov 22:04 laptop clock)

Registered `m9_cause_prereg.md` M9-S101 + notes 1–3 (all before any counted call): Java runner `NdLiteRtNpu` (litertlm-android
0.17.1), Gemma 3 1B sm8650 build (85d2ea51…), QNN runtime 2.50.0, Google Maven dispatch 2.3.2; 20 GSM8K questions × 15 reps per
arm, 60-piece answers, greedy, a fresh session per call, cool start per arm. Raw: `results/nd/m9_litert_npu_java_sm8650/`.

| arm | calls (after the first 2) | failed | prompts with > 1 reply text | median call | chip after |
|---|---|---|---|---|---|
| N_a | 298 | 0 | **0 / 20** | 0.857 s | 55.8 °C |
| N_b | 298 | 0 | **0 / 20** | 0.864 s | 54.6 °C |

**Reading: "LiteRT NPU holds"** (both arms hold). NPU use shown in both runner logs (note 3's check: NPU accelerator registered,
`libQnnHtp.so` loaded, dispatch delegate initialised, no dispatch failure).
**Second route (raw rows, not the scorer):** all 600 calls ok; every question has exactly one reply text in each arm, and the
same reply in N_a and N_b (separate sessions, 10 min apart).
**Limits:** reply text only (this API gives no scores, so probability-only changes are invisible); short prompts (≤ 123 tokens)
and answers (60 pieces), cool starts, one 1B model; QNN runtime newer than the model's compile SDK. The stress question is
M9-S117 (running on the SM8650 from 21:48).
**For the paper:** a third NPU engine on the same chip, Google's LiteRT-LM, repeats exactly in ordinary use, unlike llama.cpp
(and Genie on v79) under comparable short calls — pending M9-S117's stress tiers.

# 8 Limitations (DRAFT v1, S, 2026-11-22; replaces v0 of 13 Nov; from `reports/nd/full_review_2026-11-22.md` §5)

1. **Mostly Qualcomm.** Three Hexagon generations, two developer boards and one retail phone. The non-Qualcomm NPUs are Apple's
   Neural Engine and Intel's Meteor Lake NPU; MediaTek and Google Tensor [PENDING M9-S123, 30 Nov].
2. **The non-Qualcomm contrast is partly untested hot.** Intel repeated at a median 101 °C (ST-1i3 H); Apple's runs were not hot
   [PENDING ST-1a2]. The Snapdragon variation is largest when hot, so a fully matched contrast needs both.
3. **One model family carries most numbers** (Llama 3.2 3B). Six more models are covered at short prompts (M9-S46) and to 2,500
   tokens with the fix (M9-S53); the fix under stress for other models is [PENDING M9-S127].
4. **The mechanism is located, not proven.** HMX, the thread count and the prefill pass are established; the tile probe found no
   wrong copy, and per-layer delays are fragile. The fix is robust; the instruction-level cause is open.
5. **Heat is observed, not set.** Every heat result uses temperatures the runs reached; an independent heater did not work
   (M9-S98). [PENDING M9-S125: hot and cool blocks assigned at random in one session.] Perplexity was never measured on a hot chip.
6. **The LiteRT–llama.cpp comparison is confounded by content.** Given raw prompts, LiteRT's Gemma continues the filler while
   llama.cpp's answers the maths (different weight files: Google's q4 litertlm vs our Q4_0 GGUF of the QAT checkpoint); M9-S120's
   chat-marked prompts gave empty replies. [PENDING M9-S120b.]
7. **Hangs.** On the 8 Elite the NPU server twice stopped answering silently (health check fine, no tokens) right after a peak
   above 100 °C (M9-S115, M9-S118); runs now restart a hung lane, and hangs are reported.
8. **The prediction law is post hoc** in its current form (fitted after the registered M9-S116 test failed on the rate)
   [PENDING M9-S122]; it does not predict garbage runs, and a new prompt family needs its own calibration.
9. **Setting.** Synthetic plant data; the agent runs on a laptop with only model calls on the boards; small models (≤ 3.8 B);
   CPU-zone temperatures (NPU zones only where exposed).

# 8 Limitations (DRAFT v1.1, S, 2026-11-22: M9-S119–S129 results in; from `reports/nd/full_review_2026-11-22.md` §5)

1. **Mostly Qualcomm.** Three Hexagon generations, two developer boards and one retail phone. The non-Qualcomm NPUs are Apple's
   Neural Engine and Intel's Meteor Lake NPU; MediaTek and Google Tensor [PENDING M9-S123, 30 Nov].
2. **The non-Qualcomm contrast is matched for load, and for temperature only on Intel.** Intel repeated at a median 101 °C
   (ST-1i3 H); Apple repeated at maximum load (ST-1a2), but macOS gives no temperature without sudo, so Apple's "hot" is load,
   not a measured temperature.
3. **One model family carries most numbers** (Llama 3.2 3B). Six more models are covered at short prompts (M9-S46) and to 2,500
   tokens with the fix (M9-S53); the fix holds under stress for Qwen3-1.7B and Llama 3.2 1B on both chips (M9-S127).
4. **The mechanism is located, not proven** (§5.5). HMX, the thread count and the prefill pass are established; the timing race is
   inferred, because every probe that could show it moves it. Which HMX matmuls carry it is [PENDING M9-S135 / S136]; the
   instruction-level cause is open. The fix is robust.
5. **Heat is set by scheduling, not by a heater.** M9-S125 assigned hot and cool blocks at random (v79, p = 0.005), but "hot"
   means "no cooling wait", so heat and idle time differ together (an independent heater did not work, M9-S98). On v75 the effect
   is smaller and p = 0.042 (M9-S130); pooled over both chips (post hoc) OR 1.94, 95 % CI 1.30–2.90; a second v75 run is queued (M9-S150). Perplexity was never measured on a hot chip.
6. **LiteRT is compared on different weights and partly different content.** Google's q4 litertlm vs our Q4_0 GGUF of the QAT
   checkpoint; given raw filler prompts the two models do different things. On prompts both answer (M9-S120b) LiteRT still varies
   with two processes, so the confound does not explain it, but answer-level consequences are untested (10 % of replies finish),
   and M9-S120's chat-marked prompts gave empty replies. LiteRT's trigger needs a second process, a condition we argue is
   realistic (§4.4) but did not observe in deployed apps.
7. **Hangs.** On the 8 Elite the NPU server twice stopped answering silently (health check fine, no tokens) right after a peak
   above 100 °C (M9-S115, M9-S118); runs now restart a hung lane, and hangs are reported.
8. **The prediction law ranks, it does not measure.** Forward-tested (M9-S122 / S126) it orders settings correctly on both chips
   and flags risky replies on v75, but it misses the rate on 2 of 4 arms and the flag fails on v79's default, where garbage runs
   (not margin-driven) dominate. A new prompt family needs its own calibration.
9. **Setting.** Synthetic plant data; the agent runs on a laptop with only model calls on the boards; small models (≤ 3.8 B);
   CPU-zone temperatures (NPU zones only where exposed).

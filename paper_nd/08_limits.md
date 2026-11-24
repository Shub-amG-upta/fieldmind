# 8 Limitations (DRAFT v1.2, S, 2026-11-24: limitations 4, 5, 8, 9 brought up to M9-S173 pass a; 11.47)

1. **Mostly Qualcomm.** Three Hexagon generations, two developer boards and one retail phone. The non-Qualcomm NPUs are Apple's
   Neural Engine and Intel's Meteor Lake NPU; MediaTek and Google Tensor [PENDING M9-S123, 30 Nov].
2. **The non-Qualcomm contrast is matched for load, and for temperature only on Intel.** Intel repeated at a median 101 °C
   (ST-1i3 H); Apple repeated at maximum load (ST-1a2), but macOS gives no temperature without sudo, so Apple's "hot" is load,
   not a measured temperature.
3. **One model family carries most numbers** (Llama 3.2 3B). Six more models are covered at short prompts (M9-S46) and to 2,500
   tokens with the fix (M9-S53); the fix holds under stress for Qwen3-1.7B and Llama 3.2 1B on both chips (M9-S127).
4. **The mechanism is located and characterised, not proven at the instruction level** (§5.5). HMX, the thread count and the prompt pass are
   established; the race sits at the cross-thread hand-offs inside the HMX chunk loop (a 100 µs wait before the output copy removes it on both chips,
   M9-S165 / S166), and six specific causes are refuted (a task run twice, barriers on either side, the pipelined overlap, the HVX release, an HMX
   unlock). That it is a late-landing write whose margin heat erodes is inferred, not observed: every probe that could show it moves it. Which fence
   or completion wait the backend lacks is open. The fix is robust.
5. **Heat is set by scheduling, not by a heater.** M9-S125 assigned hot and cool blocks at random (v79, p = 0.005), but "hot" means "no cooling
   wait", so heat and idle time differ together (an independent heater did not work, M9-S98). On v75 the first run gave p = 0.042 (M9-S130) and the
   registered second run p = 0.116 (M9-S150, "no heat effect"). Post hoc, the cool blocks were cool for only ~4 long prompts; on those calls the
   contrast is strong in all three runs (p ≤ 0.0007), and the powered v75 run then confirmed it as its registered secondary (first 4 calls: hot 152 / 158 vs cool 103 / 160, p = 8 × 10⁻¹⁴; whole blocks p = 5 × 10⁻⁸, M9-S167). Perplexity was
   never measured on a hot chip (M9-S164's heat phase did not reach its target).
6. **LiteRT is compared on different weights and partly different content.** Google's q4 litertlm vs our Q4_0 GGUF of the QAT
   checkpoint; given raw filler prompts the two models do different things. On prompts both answer (M9-S120b) LiteRT still varies
   with two processes, so the confound does not explain it, but answer-level consequences are untested (10 % of replies finish),
   and M9-S120's chat-marked prompts gave empty replies. LiteRT's trigger needs a second process, a condition we argue is
   realistic (§4.4) but did not observe in deployed apps.
7. **Hangs.** On the 8 Elite the NPU server twice stopped answering silently (health check fine, no tokens) right after a peak
   above 100 °C (M9-S115, M9-S118); runs now restart a hung lane, and hangs are reported.
8. **Per-reply prediction does not transfer.** The per-token law failed both registered forward tests (M9-S139, S140), and the margin flag works on
   v75 but not on v79's default. The paper relies instead on detection at run time (registered "partial" on both chips: M9-S162, v75; M9-S170, v79) and on model-level and
   a margin-level law that held its registered forward test on both chips (M9-S172: temperature and wait predict the change rate of new runs) with different constants per chip: the 8 Gen 3 law applied unchanged to the 8 Elite reads "partly" (M9-S176). The size law failed its forward test on both chips (Granite below its band, M9-S168 / S169).
9. **Setting.** Synthetic plant data; the agent runs on a laptop with only model calls on the boards; models from 0.6 B to 8 B (the 8 B on the
   8 Elite only, M9-S141); CPU-zone temperatures (NPU zones only where exposed), sampled, not per call.
10. **A newer backend.** An open upstream rewrite of the backend (llama.cpp pull request #32582) replaces the HMX queue, the work queue
   and the HMX matrix-multiply kernels; we have not tested it, and it may fix, shift or hide the race. <!-- source: rw_part3 #32582 row and "Open, can change or hide our race" -->

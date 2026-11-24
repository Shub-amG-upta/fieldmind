# 2 Background and related work (DRAFT v1, S, 2026-11-22; replaces v0 of 13 Nov; the full related-work pass is task 11.40)

## 2.1 The Hexagon NPU and llama.cpp's backend
- **Hardware.** The Hexagon NPU combines HVX vector threads (llama.cpp's default: 4 on the 8 Gen 3 / v75, 6 on the 8 Elite /
  v79), the HMX matrix unit, a tightly coupled memory (VTCM) and a DMA engine.
- **An HMX matrix multiply in llama.cpp (pinned commit 99b95488c, `htp/matmul-ops.c`).** The DMA engine moves a chunk of 4-bit
  weights into VTCM; HVX threads dequantize it to fp16 tiles and convert the activations to fp16 tiles; a dedicated queue thread
  runs the HMX job; HVX threads copy the output back. Multiplies with at most 4 rows (token-by-token decoding) take an HVX-only
  path, so HMX is used in the prompt pass.
- **What the thread count changes.** Only how these element-wise stages are split across threads; HMX sums each output tile in a
  fixed order. With one thread the stages run inline on the calling thread; with more, they are handed to a worker pool.

## 2.2 Why greedy decoding can differ
- **Floating-point non-associativity** makes a different order of additions give different bits.
- **On GPUs**, the order changes with batch composition; a typical fixed-shape kernel is run-to-run deterministic (Thinking
  Machines, 2025). Yuan et al. (NeurIPS 2025, oral; "Understanding and Mitigating Numerical Sources of Nondeterminism in LLM
  Inference") show that in BF16 with greedy decoding, changing batch size, GPU count or GPU type changes generated outputs (FP32 is
  nearly reproducible); their spread is across configurations, not repeated runs of one configuration.
- **Cloud APIs** vary across identical temperature-0 requests, up to 15 % in accuracy, while one local GPU run (no details given) was deterministic
  (Atil et al., "Non-Determinism of 'Deterministic' LLM Settings", arXiv 2408.04667; v1 was titled "LLM Stability: A Detailed
  Analysis with Some Surprises"). Fu et al. (IEEE TC 2026) measure token-probability spread over 50 runs on server GPUs and an Ascend accelerator with batched requests.
- **What is different here:** one request, fixed shapes, one configuration, and the answer still changes; we show it is a race,
  not a different summation order.

## 2.3 Prior reports on this hardware and on phone NPUs
- **llama.cpp issue #26759** (v75): "nondeterministic wrong results" from the HMX flash-attention kernel in the operation checker,
  with a changing failing set; PR #27042 (queue ordering, merged 19 Aug) is in our pinned build. We add variation at the answer level after that fix, in full models, on three
  generations.
- **llama.cpp PR #29977** reported logits that "differ from run to run" on v81, traced to stale cache data after DMA buffer reuse
  in copies, and was closed in favour of PR #30067 (copies via DMA, merged 6 Oct, after our pin). On a build containing it the
  variation remains.
- **llama.cpp PR #29606** (28 Sep, closed unmerged) described a work-queue race in which a worker runs a task twice, letting the main
  thread return early or wait forever (abort 0x2e on a v79 phone); **PR #29785** (Qualcomm, merged 1 Oct, in our pin) superseded it
  by changing the futex word, not the publish path. Our laptop simulation of the post-#29785 code still runs tasks twice and hangs;
  the on-device test is M9-S152 / S153 [PENDING]. Neither PR mentions changed answers.
- **Hangs and 0x2e aborts** in the same DSP queue call are reported for larger models and long sessions (#26123 v73 4B+, #30309 v75,
  GenieX #1649), cause not established.
- **Phone NPU systems.** Cai et al. (SIGMETRICS 2027, arXiv 2607.05475) report perplexity above 1,000 for some 4-bit llama.cpp NPU
  configurations (numerical failures in its Hexagon path and, for two models, an out-of-bounds DMA read; v2 §6.3; their llama.cpp matrix multiply is HVX-only by their own description, ours also uses HMX) and up to 35 % performance variance from host thread placement; Li et al.
  (arXiv 2605.27435) analyse llama.cpp's NPU path by stage on an 8 Gen 3. Both repeat configurations for throughput, not for answer
  repeatability. No run of ours comes near those perplexities (§4.6).
- **Nothing we found** measures run-to-run repeatability of LLM answers on phone NPUs, or links chip temperature to it.

| already known | what this paper adds |
|---|---|
| GPU nondeterminism comes from batching; a typical fixed-shape kernel is deterministic | not on this NPU backend: fixed shape, one request, still varies, and it follows the HVX thread count (this contradicts the assumption that a forward pass is schedule-invariant at a fixed shape, not the GPU literature as a whole) |
| HMX race in the operation checker (#26759), partly fixed (#27042) | the race reaches answers in full models at default settings, on three generations; single operations never vary |
| v81 logits differ, "fixed" by #30067 | #30067 does not remove it |
| work-queue double run reported (#29606) and "fixed" (#29785) as a crash / hang | the post-#29785 code still double-runs (simulation); on-device effect on answers [PENDING M9-S152] |
| run-to-run variation of cloud APIs and GPU serving | a controlled, pre-registered phone-NPU measurement with CPU / GPU / Apple / Intel controls |
| – | a race, not reordering: the fix returns the race-free answer bit for bit; located mainly at dequantized-weight hand-off |
| – | a cheap fix with measured time cost (energy: [PENDING M9-S144 / S145]), holding under load, sampling, stress, other models, two processes |
| – | three runtimes, three triggers on the same NPU; heat shown causal by randomisation |

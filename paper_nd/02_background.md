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
- **On GPUs**, the order changes with batch composition; a fixed-shape kernel is run-to-run deterministic (Thinking Machines,
  2025). Yuan et al. (NeurIPS 2025) show that changing batch size, GPU count or GPU type changes generated outputs; their spread is
  across configurations, not repeated runs of one configuration.
- **Cloud APIs** vary across identical requests (Atil et al., 2024).
- **What is different here:** one request, fixed shapes, one configuration, and the answer still changes; we show it is a race,
  not a different summation order.

## 2.3 Prior reports on this hardware and on phone NPUs
- **llama.cpp issue #26759** (v75): the HMX fused-attention kernel failed the operation checker with a changing failing set; an
  ordering fix (PR #27042) is in our pinned build. We add variation at the answer level after that fix, in full models, on three
  generations.
- **llama.cpp PR #29977** reported logits that "differ from run to run" on v81, attributed to stale data in memory copies, and was
  closed by PR #30067 (DMA copies). In our measurements that change does not remove the variation.
- **Phone NPU systems.** Cai et al. (2026) report more than 1,000 perplexity failures in llama.cpp's Hexagon path traced to an
  out-of-bounds DMA read, and that the host CPU thread count changes NPU throughput and energy; they repeat configurations for
  throughput, not for repeatability. No run of ours comes near their failures (§4.6).
- **Nothing we found** measures run-to-run repeatability of LLM answers on phone NPUs, or links chip temperature to it.

| already known | what this paper adds |
|---|---|
| GPU nondeterminism comes from batching; fixed shape ⇒ deterministic | contradicted on the NPU: fixed shape, one request, still varies, and it follows the HVX thread count |
| HMX race in the operation checker (#26759), partly fixed (#27042) | the race reaches answers in full models at default settings, on three generations; single operations never vary |
| v81 logits differ, "fixed" by #30067 | #30067 does not remove it |
| run-to-run variation of cloud APIs and GPU serving | a controlled, pre-registered phone-NPU measurement with CPU / GPU / Apple / Intel controls |
| – | a race, not reordering: the fix returns the race-free answer bit for bit; located mainly at dequantized-weight hand-off |
| – | a cheap fix with measured time cost (energy: [PENDING M9-S144 / S145]), holding under load, sampling, stress, other models, two processes |
| – | three runtimes, three triggers on the same NPU; heat shown causal by randomisation |

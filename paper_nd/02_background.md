# 2 Background and related work (DRAFT v1.1, S, 2026-11-24: W7 merge of related-work notes parts 1-6; v1 of 2026-11-22 replaced v0 of 13 Nov)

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
- **On GPUs**, the order changes mainly with batch composition; a typical fixed-shape kernel is run-to-run deterministic (Thinking
  Machines, 2025). Variation at a fixed configuration is also documented: atomic accumulation (Cooper et al., arXiv 2609.25624),
  concurrent CUDA streams (cuBLAS documentation §2.1.4) and repeated runs on one A100 cluster (Hochlehnert et al., COLM 2025,
  arXiv 2504.07086). Yuan et al. (NeurIPS 2025; "Understanding and Mitigating Numerical Sources of Nondeterminism in LLM
  Inference") show that in BF16 with greedy decoding, changing batch size, GPU count or GPU type changes generated outputs (FP32 is
  nearly reproducible); their spread is across configurations, not repeated runs of one configuration.
  <!-- source (fixed-configuration sentence): rw_part5 Disagreements 1 (cuBLAS, Hochlehnert rows); rw_part1 R6 p.4, p.13 -->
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
  the on-device tests (registered M9-S152 / S153, work-queue arms) refute it as the cause of the answer changes (§5.5 row 12). Neither PR mentions changed answers.
- **Hangs and 0x2e aborts** in the same DSP queue call are reported for larger models and long sessions (#26123 v73 4B+, #30309 v75,
  GenieX #1649), cause not established.
- **#26759 residual.** The reporter wrote that the queue race "only caused part of the problem" ("The other issue which is causing the errors
  is still unknown"); nobody retested after #27042. <!-- source: rw_part3 #26759 row -->
- **llama.cpp PR #31203** (v79; independently reproduced on SM8750): "incorrect and non-deterministic results" from the REPEAT
  operation, stale cached data after DMA overwrites reused storage; closed unmerged on 24 Nov as superseded by #32582.
  <!-- source: rw_part3 #31203 row -->
- **Not found:** GitHub searches of 24 Nov 2026 found no upstream report of answers or logits changing run to run through the HMX
  matrix multiply. <!-- source: rw_part3 Scans, "What it means" #10 -->
- **Phone NPU systems.** Hexagon LLM systems synchronise by hand: Hao et al. (EuroSys '26, DOI 10.1145/3767295.3769382) note "only
  one-way coherence between the CPU and the NPU" and clear caches before the NPU polls; Chen et al. (SOSP '25) find that mobile SoCs
  "often lack coherent memory management across different processing units" and poll a flag bit. Neither repeats a call to test the
  answer. <!-- source: rw_part2 S3 p.9, S2 p.8, p.13 -->
  Cai et al. (SIGMETRICS 2027, arXiv 2607.05475) report perplexity above 1,000 for some 4-bit llama.cpp NPU
  configurations (numerical failures in its Hexagon path and, for two models, an out-of-bounds DMA read; v2 §6.3; their llama.cpp matrix multiply is HVX-only by their own description, ours also uses HMX); Li et al.
  (arXiv 2605.27435) analyse llama.cpp's NPU path by stage. Both repeat configurations for throughput only.
  No run of ours comes near those perplexities (§4.6). Murthy et al. ("Phase Matters", arXiv 2606.27906) track chip temperature
  over 100 runs of a vision-language model on the 8 Elite's NPU, for latency and throttling; they compare NPU and CPU outputs once.
  <!-- source: rw_part2 S4, S5, N1 -->
- **Not found:** our searches of 24 Nov 2026 found no measurement of run-to-run repeatability of LLM answers on phone NPUs, and none
  linking chip temperature to it. <!-- source: rw_part1 "What it means" 8; rw_part2 "What it means" 8 -->

## 2.4 Other related work (W7 merge, 2026-11-24)
- **Schedule-dependent reductions on GPUs** are the known exception to fixed-shape repeatability: atomic split-K gave 50 different
  results in 50 runs on 15 of 18 (shape, GPU) cells (Cooper et al., arXiv 2609.25624); in unmodified vLLM the only genuine run-to-run
  source found was atomic adds in specific integer dequantization kernels (Cankaya, arXiv 2606.00279). Both are legal reorderings of a
  sum. Our searches (24 Nov 2026) found no study of a phone NPU or a single unbatched request, and no report of LLM outputs changed by
  missing synchronisation. <!-- source: rw_part1 R6, R7, "What it means" 2, 8 -->
- **Agents and evaluations.** Even at temperature 0, single-run pass@1 of coding agents has a standard deviation above 1.5 points,
  and early divergence compounds into different strategies (Bjarnason et al., ICLR 2026 workshop, arXiv 2602.07150); consecutive runs
  on one A100 cluster also differ (Hochlehnert et al.). Neither isolates a hardware cause. <!-- source: rw_part1 R9; rw_part5 Hochlehnert row -->
- **Near-tie flips.** A flip needs a perturbation larger than the top-1/top-2 gap (Yuan et al.), and MarginGate (arXiv 2605.30218)
  already reads a small top-1/top-2 margin as divergence risk under GPU batching, so the idea of our margin flag (§4.7 appendix, M9-S126) is not ours; the
  cause, device and registered forward test are. <!-- source: rw_part5 Yuan and MarginGate rows; Disagreements 2 -->
- **Vendor documentation.** We found no Qualcomm or Apple documentation that promises or disclaims run-to-run repeatability (searches
  of 24 Nov 2026). Qualcomm's QNN HTP page attributes FP16 output differences between SM8550 and SM8650 to hardware that "changed the
  associativity of some of the computations", a cross-chip statement. <!-- source: rw_part4 Status (a), S3, S13 -->
- **Races and heat.** AccelSync (arXiv 2605.07881) describes the same class of hazard in Ascend and Cambricon NPU kernels whose DMA,
  vector, matrix and scalar units share on-chip buffers: "the scalar unit may read a stale value from the buffer before the VPU write
  lands"; its one hardware case is "observed but unconfirmed". We found no measurement linking chip temperature to the rate of a
  software race (searches of 24 Nov 2026), so that heat acts on our race through relative timing is our inference.
  <!-- source: rw_part6 R7, "What it means" 3, searches -->

| already known | what this paper adds |
|---|---|
| GPU nondeterminism comes from batching; a typical fixed-shape kernel is deterministic | not on this NPU backend: fixed shape, one request, still varies, and it follows the HVX thread count (this contradicts the assumption that a forward pass is schedule-invariant at a fixed shape, not the GPU literature as a whole) |
| HMX race in the operation checker (#26759), partly fixed (#27042) | the race reaches answers in full models at default settings, on three generations; single operations never vary |
| v81 logits differ, "fixed" by #30067 | #30067 does not remove it |
| work-queue double run reported (#29606) and "fixed" (#29785) as a crash / hang | the post-#29785 code still double-runs (simulation); on-device: refuted as the cause of the answer changes (registered M9-S152 / S153, §5.5 row 12) |
| run-to-run variation of cloud APIs and GPU serving | a controlled, pre-registered phone-NPU measurement with CPU / GPU / Apple / Intel controls |
| – | a race, not reordering: the fix returns the race-free answer bit for bit; located mainly at dequantized-weight hand-off |
| – | a cheap fix with measured time cost (time and energy in §5.3 and §6; M9-S144, M9-S145), holding under load, sampling, stress, other models, two processes |
| – | three runtimes, three triggers on the same NPU; heat shown causal by randomisation |

# 11.40 related-work pass — report

## Status
PARTIAL → DONE for the cited sources (2026-11-23 02:05 laptop clock). Every source the paper cites was read in full (web pages,
arXiv abstract + HTML / PDF, GitHub issue and PR pages with all comments, PR diffs), plus searches for missed work. Long arXiv HTML
pages were cut at ~40k characters by the reader; claims that rest only on the reader's summary of the rest are marked. Paper
updated (`paper_nd/latex/paper.tex` §2, §Related Work, bibliography; `paper_nd/02_background.md`).

## The finding that matters most
**The work-queue double run tested by M9-S152 was described upstream before us.**
- llama.cpp **PR #29606** (flyingdoog, opened 28 Sep 2026, closed unmerged 1 Oct): a worker reads seqn before a task is published,
  sees it through the indices, runs it again on the next pass; the extra barrier decrement lets the producer return early or miss
  zero and wait forever. Reproduced with a host shim (old code runs a task twice, exit 42) and on a OnePlus 13T (v79) with a
  wakeup-delay hook (abort, `dspqueue_read` 0x2e). Fix: a per-worker publication counter (our `ND_WQ_ONCE` is the same idea).
- **PR #29785** (Qualcomm, merged 1 Oct 2026, commit 3aa0ce9bc, an ancestor of our pin): "a better fix … the exact cause -- seqn
  out of sync with idx_read/write". Diff: `idx_write` atomic; workers sleep on `active` instead of `seqn`; wake-up no longer
  increments `seqn`. The publish path and the barrier code are unchanged.
- **Our laptop simulation runs the post-#29785 file unchanged and still double-runs and hangs** (M9-S152 amendment): the merged
  fix removed one way to get a stale seqn (wake-ups) but not the publish-time path #29606 described.
- **Neither PR mentions changed outputs or logits**; both treat it as duplicate execution / crash / hang.
- Recorded in the pre-registration as M9-S152 note 1 (before any call). The paper credits #29606.

## Source by source (what the paper may and may not say)
| source | verified | correction made |
|---|---|---|
| Thinking Machines, "Defeating Nondeterminism in LLM Inference" (H. He et al., blog, 10 Sep 2025) | cause = lack of batch invariance; typical fixed-shape kernels run-to-run deterministic ("not totally true, but most common matmul implementations"); Qwen3-235B-A22B, 1,000 completions → 80 unique, all identical with batch-invariant kernels; engine not named for that run | "a fixed-shape kernel is deterministic" → "a typical fixed-shape kernel"; numbers as above |
| Yuan et al., "Understanding and Mitigating Numerical Sources of Nondeterminism in LLM Inference", arXiv 2506.09501 | **NeurIPS 2025 (oral)** per the authors' project page (arXiv lists no venue); BF16 + greedy: batch size, GPU count, GPU version change outputs (up to 9 % accuracy, DeepSeek-R1-Distill-Qwen-7B); FP32 near-perfectly reproducible; **does not repeat one configuration** | full title and authors; "in BF16" added; FP32 note |
| Atil et al., arXiv 2408.04667 | **current title "Non-Determinism of 'Deterministic' LLM Settings"** (v5, 13 authors); v1 was "LLM Stability: A Detailed Analysis with Some Surprises"; 5 LLMs behind APIs, temperature 0, 10 runs, accuracy varies up to 15 %; local Llama-3-8B on GPUs deterministic | bibliography title fixed; "[title to verify]" removed |
| Cai et al., "Is Your NPU Ready for LLMs? …", arXiv 2607.05475 | **accepted at SIGMETRICS 2027 (POMACS)**; 4 Snapdragon phones (8 Gen 3, 8 Elite, 8 Elite Gen 5), 5 frameworks (llama.cpp eadc418, MNN, MLC-LLM, MLLM, Genie 2.39); perplexity shown as ">1000" for some NPU llama.cpp 4-bit entries (Qwen2.5-7B, Phi-3.5-mini), "numerical failures in llama.cpp's Hexagon execution path"; thread–core affinity → up to 35 % performance variance; host CPU up to 30 % of energy; ≥ 3 trials per configuration (throughput) | **"more than 1,000 perplexity failures" was wrong** (it is perplexity values above 1,000, not a failure count) → fixed. **"traced to an out-of-bounds DMA read" removed**: only in the reader's summary of §6.3, not seen verbatim |
| Li, Qi, Chen, "When NPUs Are Not Always Faster", arXiv 2605.27435 | one 8 Gen 3 phone, llama.cpp b7588, 4 models Q4_0, 10–15 runs per configuration (means); no output repeatability | added to related work |
| Tummalapalli et al., arXiv 2603.23640 | Hailo-10H / S24 Ultra (GPU, MLC) / iPhone (MLX, not the Neural Engine) / RTX; throughput CV only; greedy runs "bit-identical" in output length, text not compared | not cited (no NPU-answer content) |
| Fu et al., "Beyond Reproducibility: Token Probabilities Expose LLM Nondeterminism", IEEE TC 2026, arXiv 2601.06118 | 50 repeated runs, token-probability spread, A100 / A6000 / H200 / Ascend 910, batch sizes 2–16 with random co-batched prompts; ~90 % of values vary < 0.01 % | **new citation**: closest in method (repeated runs, probabilities); differs in hardware (server), batching (ours: one unbatched request) |
| LLM-42 (Gond et al., arXiv 2601.17768) | GPU dynamic batching; H100s, SGLang; no on-device content | not cited |
| llama.cpp #26759 | title says "nondeterministic wrong results on the HMX path (v75/SM8650)" for FLASH_ATTN_EXT; failing set changed between identical runs; closed by the stale bot | wording "nondeterministic wrong results" used |
| PR #27042 | "should fix the non-deterministic FLASH_ATTN_EXT results reported in #26759"; merged 19 Aug (990e3bf, in our pin) | "partly fixed" → "fixed its queue ordering" |
| PR #29977 | commit message: "Logits differ from run to run" on v81 (Qwen3.5-4B, ubatch 22: ten runs, ten perplexities); cause: stale cache data after DMA buffer reuse (CPY / CONCAT); closed unmerged, "Solved in #30067" | cause wording fixed |
| PR #30067 | CPY / CONCAT / CONT / DUP via DMA; merged 6 Oct (c479922, **after our pin**); does not claim a run-to-run fix | "on a build containing that change" (our newest-master check) |
| #26123 (v73, 0x2e, 4B+ models crash, 1B fine), #30309 (v75 QCS8275, hangs 14 / 898 with two sessions, retry patch), GenieX #1649 (hang in flush_pending after 1–3 h) | hangs / aborts in the same DSP queue call; no cause established; none mention outputs | one sentence, no cause attributed |

## Search for missed work
- Searches (extended) for run-to-run answer repeatability on phone or edge NPUs (Hexagon, MediaTek APU, Tensor, Neural Engine, Intel
  NPU) found **nothing that measures it**; GPU work only (Thinking Machines, Yuan, Atil, Fu, LLM-42, cross-GPU bit-exactness papers
  arXiv 2609.25624, 2606.00279, 2609.00363 — titles seen in search results, not read).
- Not read (leads): Xu et al. ASPLOS 2025 "Fast on-device LLM inference with NPUs"; Chen et al. SOSP 2025 "Characterizing mobile SoC
  for accelerating heterogeneous LLM inference"; Hao et al. arXiv 2509.23324; an MLX determinism blog post (HTTP 403); llama.cpp
  #30534, #31203.

## What it means for the paper
1. **Novelty of the measurement holds:** no prior work measures answer repeatability on phone NPUs, across runtimes, with heat
   randomised, or for agents.
2. **The llama.cpp mechanism, if M9-S152 confirms it, is credited to #29606.** What remains ours: that the race survives the merged
   fix (#29785) on the pinned and current code, that it changes answers silently (not only crashes), its rates by chip / model / heat,
   and the cheap HMX-only workaround.
3. **#26759 already used "nondeterministic" for an HMX kernel at op level**; our claim is answer-level variation after its fix.

## What I could not verify
- Cai et al.'s "out-of-bounds DMA read" (summary only); the remaining sections of long arXiv pages (summary only, marked above).
- The four unread leads above.
- That PR #29606's evidence branch reproduces on our boards (not fetched).

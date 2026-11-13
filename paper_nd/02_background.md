# 2 Background (draft)

`[check]` marks a statement about outside work that has to be read in full and confirmed before
submission. The descriptions below come from summaries, not full reads (`reports/nd/m0_repeat_tool.md`,
"What I could not verify").

## 2.1 Why temperature 0 is expected to be deterministic, and why it often is not

At temperature 0 the decoder takes the most likely token at every step, so a reply is a fixed function
of the logits. The logits are a fixed function of the weights and the prompt only if every floating-point
reduction in the forward pass runs in the same order on every call. Floating-point addition isn't
associative. A kernel that splits a dot product across threads and combines the partial sums in whatever
order they finish can return logits that differ in the last bits from call to call. A difference that
small changes the reply only where two candidate tokens are almost tied. After the first changed token,
the replies diverge completely, because every later step is conditioned on a different prefix.

## 2.2 Prior work: batching on data-centre accelerators

Recent work on reproducible LLM inference mostly places the cause in the serving system rather than in
the kernels themselves:

- Thinking Machines, "Defeating Nondeterminism in LLM Inference" (blog, Sep 2025): argues that typical
  kernels give the same result for the same input shape, and that replies vary because the server's
  batch size changes with load, which changes the reduction strategy. Proposes batch-invariant kernels.
  `[check]`
- LLM-42 (arXiv 2601.17768) `[check: scope and method]`
- arXiv 2609.25624 `[check: scope and method]`
- arXiv 2601.06118, which includes measurements on Huawei Ascend NPUs `[check: what is measured on Ascend]`

- **Yuan et al., arXiv 2506.09501 (NeurIPS 2025):** changing batch size, GPU count or GPU type changes the generated
  responses. `[check]`
- **Accuracy across identical runs:**
  - Atil et al., arXiv 2408.04667: accuracy varies by up to 15% across identical runs of cloud APIs. `[check]`
  - arXiv 2601.19934 and 2604.22411. `[check]`
- **Agents:**
  - arXiv 2605.28840: tool-calling consistency in the cloud, at temperature 1;
  - arXiv 2610.06255: a conceptual treatment (ID not found on 2026-11-13; confirm before citing).
- **Mobile NPU systems:** arXiv 2605.27435, 2607.05475 and 2603.23640 measure speed and energy, not repeatability.

**What these studies cover:** they target data-centre GPUs and NPUs serving many requests at once, or cloud APIs. They
measure reply text, accuracy or throughput, not what a system built on the model ends up deciding.

**What we did not find:** any study of reply nondeterminism on a mobile NPU (web searches on 2026-11-05, 2026-11-09 and
2026-11-12, including the llama.cpp issue tracker; to repeat on 2026-12-03). The full list is in `paper_nd/outline.md`.

## 2.3 Why batching should not apply here

Our server, llama.cpp `llama-server`, runs with one slot (`-np 1`), so it processes one request at a time
and there is no batch to vary. Prompt caching is off per request (`cache_prompt: false`) and the server's
host prompt cache is off (`--cache-ram 0`), so no earlier request's state is reused on purpose. The same
request therefore reaches the backend with the same shapes every time. If the reply still changes, the
cause must be inside a single forward pass or in state left over between calls, not in the scheduling of
concurrent requests. That is the sense in which this setting is a cleaner test than the data-centre case.

**Candidates consistent with that, and what Section 5 found:**

| candidate | finding |
|---|---|
| reductions or races in the Hexagon backend whose order depends on thread timing | **supported**: one or two HVX threads remove the variation on two generations |
| memory-coherency problems, where the NPU reads stale data (next subsection) | the upstream copy fix leaves Llama's variation unchanged |
| state that persists across calls or server restarts | a restart adds nothing |
| chip temperature and clocks | heat raises the default's variation, but two threads stay bit-identical on a hot chip |
| other processes using the NPU at the same time | not tested; the board ran nothing else |

## 2.4 The llama.cpp Hexagon backend and a known report

llama.cpp runs on the Snapdragon NPU through its Hexagon backend (`ggml-hexagon`, with an HTP library per
architecture: `libggml-htp-v75.so` on our chip). llama.cpp PR #29977 reported that logits "differ from run
to run" on a newer Hexagon generation (v81) with Qwen3.5-4B. The cause it gave was a cache problem in
memory copies, so the NPU could read stale data. It was closed as solved by PR #30067 (merged 2026-10-06,
commit `c479922`), which rewrote the copy operations to use DMA. `[check: read both PRs in full]`

Our pinned build, tag `b11371` (commit `99b95488c`, released 2026-10-03), predates that change. Whether the
problem affects v75 or a Llama 3.2 graph is not known. In this paper it is a hypothesis, tested in
Section 5 by building the commit before `c479922` and `c479922` itself.

A separate open PR, #31203, reports non-deterministic results of the REPEAT operation on v79 with a
synthetic DeltaNet graph. We mention it only if our Llama graph is shown to run REPEAT on the HTP
(not yet checked).

**Closest prior report: llama.cpp issue #26759** (Aug 2026, v75). It reported that the HMX fused-attention kernel
fails the operation checker with a failing set that changes between runs, and traced part of it to a queue race.
- **The fix:** an ordering fix followed (PR #27042) and is in our pinned build. We cite this as prior kernel-level evidence.
- **A caution:** the operation checker draws new random inputs on every run, so a changing failing set alone does not
  show run-to-run variation (Section 5).
- **What our results add:** variation at the answer level after that fix, on two generations, with the switch that
  removes it.

**The phone's broken NPU (Section 4.7)** matches llama.cpp #29473 (v73: multi-token matrix multiply returns infinite
values; a maintainer attributes it to missing FP16 support in some v73 HMX units) and #31645.

## 2.5 Decisions, not text

Agent pipelines rarely pass the model's text straight to a user. In the system studied here, the model's
answer is a short JSON list of line numbers. It is checked against the facts the code emitted, then merged
into a ranking that code maintains ("belief"), under one of several merge rules. A changed reply matters
only if it survives that chain. So we measure the chain level by level: reply text, the reply's rank-1
case, the published top cause, right vs wrong diagnosis, and plant state and escalation.

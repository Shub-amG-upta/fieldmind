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

These studies target data-centre GPUs and NPUs serving many requests at once. They measure reply text or
throughput, not what a system built on the model ends up deciding. We found no study of reply
nondeterminism on a mobile NPU (searches on 2026-11-05 and 2026-11-09; to repeat before submission).

## 2.3 Why batching should not apply here

Our server, llama.cpp `llama-server`, runs with one slot (`-np 1`), so it processes one request at a time
and there is no batch to vary. Prompt caching is off per request (`cache_prompt: false`) and the server's
host prompt cache is off (`--cache-ram 0`), so no earlier request's state is reused on purpose. The same
request therefore reaches the backend with the same shapes every time. If the reply still changes, the
cause must be inside a single forward pass or in state left over between calls, not in the scheduling of
concurrent requests. That is the sense in which this setting is a cleaner test than the data-centre case.

Candidates consistent with that, none of them tested yet (module 2 and 3 test them one at a time):
1. reductions in the Hexagon backend whose order depends on thread timing;
2. memory-coherency problems, where the NPU reads stale data (next subsection);
3. state that persists across calls or server restarts (for example buffers that aren't cleared);
4. the shared environment: chip temperature and clock changes, or other processes using the NPU at the
   same time.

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

## 2.5 Decisions, not text

Agent pipelines rarely pass the model's text straight to a user. In the system studied here, the model's
answer is a short JSON list of line numbers. It is checked against the facts the code emitted, then merged
into a ranking that code maintains ("belief"), under one of several merge rules. A changed reply matters
only if it survives that chain. So we measure the chain level by level: reply text, the reply's rank-1
case, the published top cause, right vs wrong diagnosis, and plant state and escalation.

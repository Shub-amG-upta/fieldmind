# 1 Introduction (DRAFT v1, S, 2026-11-22; replaces v0 of 13 Nov; numbers trace to `reports/nd/`)

Small language models now run on the NPUs of phones, and the agents built on them make a quiet assumption: at temperature 0, the
same prompt gives the same answer. Benchmarks assume it when they report one pass; agents assume it when they log, replay or
cross-check a decision; engineers assume it when they debug.

**On Qualcomm's Hexagon NPU the assumption fails, and nothing reports an error.** With llama.cpp's Hexagon backend at its
default settings on the Snapdragon 8 Elite, the model's numbers change on 90–94 of 100 agent prompts across three identical
calls and the reply text on 17–18; identical GSM8K passes score between 13 % and 63 %. In ordinary use about one agent reply in 40
changes on both the 8 Gen 3 and the 8 Elite; long prompts, long sessions, heat and a second process raise it 5–15×. Qualcomm's
own runtime (Genie) varies when the chip is hot and Google's LiteRT when two processes share the NPU, while the CPU and GPU of
every device, the Apple Neural Engine and Intel's NPU repeat exactly under the same stress.

**Why it matters.** The changes are silent: well-formed answers, no error code, no garbage on the 8 Gen 3. A single benchmark
pass can be off by ±0.2 in accuracy, and comparing two settings needs about 15 passes per side. In a monitoring agent the
changes reach the engineer's screen (the published top cause changed on 4 of 3,560 ticks), although checked, deterministic
layers absorb most of them. Averaged metrics hide it entirely: perplexity agrees within 0.01 % between runs whose per-chunk values
differ.

**Why it happens.** On GPUs, run-to-run variation is mostly explained by batching: a typical fixed-shape kernel is deterministic (not every kernel: those that accumulate with atomic adds are not). On the Hexagon
NPU it is not: one request, fixed shapes, and the answer still changes, controlled by the number of HVX threads around the HMX
matrix unit. We show that it is a data race, not legitimate reordering of floating-point sums: the fixed configuration returns the
default's own race-free answer bit for bit, every changed answer is a unique corruption of it, and running one stage of the
matrix multiply on a single thread locates most of it at the hand-off of dequantized weights.

**Contributions.**
1. **A controlled, pre-registered measurement** of run-to-run repeatability of LLMs on phone NPUs: three Hexagon generations
   (8 Gen 2, 8 Gen 3, 8 Elite), three runtimes on the same NPU (llama.cpp, Qualcomm Genie, Google LiteRT), and controls on the
   boards' CPU and GPU, Apple's GPU and Neural Engine, and Intel's NPU (§3, §4).
2. **The mechanism of the llama.cpp variation:** HMX, the HVX thread count and the prompt pass decide it; it is a data race that
   corrupts one well-defined answer; it sits mainly in the weight-dequantization stage, with the output copy second (§5).
3. **A one-line fix** (HMX matrix multiplies on one thread) that removes it on all three chips at 1.06–1.10×, returns the model's
   own answer bit for bit, and holds under CPU load, seeded sampling, long prompts, long sessions, heat, three models and a second
   NPU process (§5).
4. **What triggers it across runtimes:** heat is causal (randomised hot and cool blocks on both chips, pooled odds ratio 1.94);
   for LiteRT, a second process on the NPU (§4).
5. **Consequences** for benchmarks, silent answer changes and agent decisions, and design advice for agents (§6, §7).
6. **A released stress protocol and one-command phone checker** (§3, §7).

Section 2 gives background and related work, §3 the setup, §4 how often and where the answers change, §5 why and the fix, §6 how
far a changed answer travels in an agent, §7 advice, §8 limitations.

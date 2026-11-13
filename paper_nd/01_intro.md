# 1. Introduction (DRAFT v0, 2026-11-13; numbers trace to `reports/nd/`)

## The assumption
Language models now run on the NPUs of phones and embedded boards, close to the data and offline. Practitioners compare
models and settings on these devices by running a benchmark once at temperature 0, and they build agents that act on the
answers. Both habits rest on one assumption: **the same prompt gives the same answer.**

## What we find
On Qualcomm's Hexagon NPU, with llama.cpp's Hexagon backend and one request at a time, the assumption fails.
- **How often:** for Llama 3.2 3B, 18% of repeated calls with an identical prompt return different text (Section 4).
- **Benchmarks:** identical GSM8K runs score between 69% and 73%.
- **CPU:** the CPU is repeatable within a boot, but not across reboots.

## Why it happens
This is not the batching effect known from data-centre GPUs [Thinking Machines; Yuan et al.], because there is no
batching. It is not reduced precision either, because the number formats never change.

Changing one backend setting at a time on two NPU generations (Section 5):
- **One or two HVX threads** make every repeated call bit-identical. The variation comes from how the backend shares work
  on the matrix unit (HMX) between threads.
- **Not temperature:** two threads stay bit-identical on a hot chip.
- **The operation that carries it changes** with the chip generation and the model.
- **Prior kernel-level report:** a report against llama.cpp already noted nondeterministic HMX attention kernels on one
  generation [llama.cpp #26759]. We show that the variation survives the fix that followed, reaches answers and benchmark
  scores, and moves to the matrix multiply on the next generation.

## How far it travels (Section 6)
Inside a multi-agent industrial monitoring agent (synthetic plant data), the model's reply changed on 87 of 3,559 ticks
between identical runs. The top cause shown to the engineer changed on 7, and right-versus-wrong never. How much reaches the
engineer depends on the merge rule: letting the model's answer win lets the variation flip correctness, and bounded rules
remove it.

## Other failure modes
We also record two rarer failures, the more dangerous ones because they are silent:
- **Bursts of a degenerate token** on the newer NPU. With a long prompt, one server session stayed in this state for the
  rest of its calls.
- **A phone NPU** whose output is meaningless while the runtime reports full NPU offload.

## Contributions
1. **The measurement:** the first measurement of temperature-0 run-to-run variation on a mobile NPU: how often, on which
   models, and with which consequences for benchmarks (about 15 runs per configuration to resolve a one-point difference).
2. **The cause and the switch:** the cause narrowed to multithreaded HMX work, by one-setting-at-a-time experiments with
   pre-registered rules on two NPU generations and two models, with temperature controlled; and a switch that removes it,
   with its cost (two threads, 1.28×).
3. **The agent:** how far hardware variation reaches an agent's decisions, and which design keeps it out.
4. **The advice:** practical advice for benchmarking and deploying LLMs on mobile NPUs (Section 7), and released tools.

---
**To do:** citations; check every number against the reports before final; tighten to about 1 page.

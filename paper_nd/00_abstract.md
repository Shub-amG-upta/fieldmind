# Abstract (DRAFT v0, 2026-11-13, for advisor review; every number traces to `reports/nd/`)

**Same Prompt, Different Answer: Run-to-Run Nondeterminism of LLMs on a Mobile NPU, and How Far It Reaches an Agent's
Decisions**

Small language models now run on the neural processing units (NPUs) of phones. Practitioners assume that greedy decoding at
temperature 0 is repeatable. On two generations of Qualcomm Hexagon NPUs (Snapdragon 8 Gen 3 and 8 Elite), running
llama.cpp's Hexagon backend one request at a time, it is not.

- **How often:** for Llama 3.2 3B, 18% of repeated calls with an identical prompt return a different answer.
- **Benchmarks:** GSM8K accuracy moves between 69% and 73% across identical runs. Telling apart a one-point difference
  needs about 15 runs per configuration.
- **Not precision:** with the same weights and number formats, restricting the NPU to one hardware thread makes every call
  bit-identical. On the newer chip two threads suffice, at 1.28× the latency, for two models and for all 100 agent prompts
  tested. Chip temperature does not decide it: two threads stay bit-identical on a hot chip. The variation comes from how the
  backend shares work on the matrix unit (HMX) between threads. Which operation carries it differs between chip
  generations: fused attention on one, matrix multiplication on the other.
- **Not removed by upstream fixes:** it persists after a llama.cpp change that targeted one of its sources.
- **The CPU is not a safe reference:** its answers are fixed within a boot but can change after a reboot.
- **Agent decisions:** inside a multi-agent industrial monitoring agent on synthetic plant data, the variation changed
  the reported top cause on 7 of 3,559 ticks and right-versus-wrong never. A rule that lets only the deterministic layers
  decide was immune.

We release the measurement tools and give practical advice for benchmarking and deploying LLMs on mobile NPUs.

---
**Word count:** about 250 (MobiSys asks for at least 100 at registration).

**Numbers and sources:**
| number | source |
|---|---|
| 18% | m1 |
| 69–73% and about 15 runs | m8b, m10 (post hoc) |
| one thread / two threads, 1.26× | m9 SM8650 and SM8750 |
| HMX operation by chip | m9 |
| upstream change | m3, and llama.cpp #26759 / #27042 |
| CPU per boot | m1, m4 |
| 7 of 3,559 | m6 |

**To check before it is final:**
- the chip names: "8 Elite" for SM8750, "8 Gen 3" for SM8650;
- whether the Qwen3 replication (M9-2, running) holds, so the claim covers two models;
- that the prior kernel-level report (#26759) is cited in the introduction, so the novelty claim matches what was found
  first by others.

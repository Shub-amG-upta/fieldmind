# Same Prompt, Different Answer: Run-to-Run Nondeterminism of LLMs on a Mobile NPU, and How Far It Reaches an Agent's Decisions

Working outline. No result numbers here yet. Every number in the paper must name its results file
(`results/nd/m<k>_<name>/...`). All plant data is synthetic; say so wherever results are quoted.

## Question
On the QIDK (Snapdragon 8 Gen 3, Hexagon v75 NPU, llama.cpp b11371, commit 99b95488c), does an
identical request at temperature 0 give an identical reply? If not, why? And does the difference
change what the multi-agent system finally tells the engineer?

## Contributions
1. **How often** — same model, same prompts, NPU vs CPU, repeated runs and server restarts. (m1, m2)
2. **Why** — one setting changed at a time; does llama.cpp PR #30067 (merged 2026-10-06, c479922,
   after the pinned build) remove it? (m2, m3, m4)
3. **How far** — reply -> rank-1 case -> published top cause -> right/wrong group -> state, under
   the `model`, `hybrid` and belief-only merge rules. (m5, m6)
4. **Practical advice** — how to detect it, how many repeats a benchmark needs. (m1, m6)

## Sections
| # | section | content | source |
|---|---|---|---|
| 1 | Introduction | agents on edge NPUs; temperature 0 assumed deterministic; the three questions | — |
| 2 | Background | sources of nondeterminism (float non-associativity, batching, kernel choice); prior work is data-centre GPU / Ascend and measures text or speed, not decisions; why `-np 1` should rule out batching; the Hexagon backend and #29977/#30067 | related work list below |
| 3 | Setup | board, build, lanes and flags, models and quantisation recipe, request replay (`bench/nd_repeat.py`), the agent (hard path, gate, belief, merge rules), synthetic episodes, dev vs final split | `reports/nd/m0_repeat_tool.md`, `reports/phase0b_board_setup.md` |
| 4 | How often | Table 1: differing pairs and requests, NPU vs CPU, within and across sessions | `results/nd/m1_repeat/` |
| 5 | Why | Table 2: one-change comparisons; key result of the build test; Figure 1: near-ties at the first differing token | `results/nd/m2_*`, `m3_*`, `m4_*` |
| 6 | Decisions | Figure 2: how far a reply difference propagates under each merge rule; final test on new episodes | `results/nd/m5_*`, `m6_*` |
| 7 | Advice | detection (repeat a sample, compare within and across sessions); number of repeats needed | m1, m6 |
| 8 | Limits | one board, one chip generation, synthetic plant data, small models, no energy, laptop-side agent | — |

## Public-question baselines (decided 2026-11-10)
- MMLU (m8): one-letter answers. Llama NPU letter changes 0.38% of pairs; far below the system's 17.8%
  (`results/nd/m8_public/`).
- GSM8K (m8b, human OK 2026-11-10): long free-form working with a checkable final number. It tests whether
  reply length drives the rate (`bench/nd_gsm8k.py`, `reports/data/nd_gsm8k_requests.json`).
- Second device (A4, human OK 2026-11-10): the human's Snapdragon 8s Gen 4 (SM8735) phone, when it is connected.

## Related work to re-check before submitting
Search again before submission (last searches 2026-11-05/09 found no close mobile-NPU paper).
- Thinking Machines, "Defeating Nondeterminism in LLM Inference" (blog, Sep 2025)
- LLM-42, arXiv 2601.17768
- arXiv 2609.25624
- arXiv 2601.06118 (includes Huawei Ascend)
- llama.cpp PR #29977 (v81, Qwen3.5-4B, "logits differ from run to run"), closed by PR #30067 (c479922)
- llama.cpp PR #31203 (REPEAT op, v79, open) — mention only if our graph uses REPEAT on HTP
- arXiv 2603.23640 (Hailo NPU, speed variance; not reply text)

## Venue (human decision, 2026-11-09)
ACM MobiSys 2027. Dates from the official site (sigmobile.org/mobisys/2027, read through a search summary
on 2026-11-09; re-check the call for papers page itself):
- abstract registration: **2026-11-27 23:59 AoE** (title and abstract of at least 100 words; author list
  fixed at paper submission)
- full paper: **2026-12-04 23:59 AoE**
- main content at most 12 single-spaced pages including figures and tables, PDF; whether references count
  is not yet checked

## Open (human decisions)
- Non-pinned llama.cpp builds for m3: human OK 2026-11-10 to build in Docker on the Mac (revert if it fails)

## Related-work check (2026-11-12, web search; titles and abstracts read, two papers read in full)
**Nobody seems to cover:**
- run-to-run nondeterminism at temperature 0 **on a mobile NPU** (Hexagon or other);
- the **prompt-length driver** of it;
- a **per-boot CPU reply set**;
- tracing hardware nondeterminism into an **agent's published decisions under different merge rules**.

**Close work to cite and position against:**
- **Data-centre GPU numerics:**
  - Thinking Machines (blog, 2025): batch invariance;
  - Yuan et al., arXiv 2506.09501 ("Understanding and Mitigating Numerical Sources of Nondeterminism", NeurIPS 2025
    oral): GPU count, type and batch size; up to 9% accuracy and 9,000-token length variation; LayerCast;
  - Cooper et al., arXiv 2609.25624: cross-GPU deterministic GEMM;
  - Zhu et al., arXiv 2606.21023 (HEAL): downcast truncation at kernel boundaries, outlier features;
  - LLM-42, arXiv 2601.17768.
- **Token probabilities:** arXiv 2601.06118 (A100, A6000, H200, Ascend-910; temperature 1). Most tokens vary by < 0.01;
  variation is largest for mid-range probabilities. No divergence rates, prompt length, agents or mobile. **Closest to our
  m4, on other hardware.**
- **Cloud-API variance:**
  - Atil et al., arXiv 2408.04667: up to 15% accuracy variation, metrics TARr/TARa;
  - arXiv 2601.19934 (drift at temperature 0);
  - arXiv 2604.22411 ("background temperature").
- **Agents:**
  - arXiv 2605.28840: tool-calling consistency, cloud models at temperature 1, simulated tools; no hardware cause, no gates;
  - arXiv 2610.06255: conceptual "controlled variation space", no experiments.
- **Mobile NPU systems:** arXiv 2605.27435, 2607.05475 (SIGMETRICS 2027) and 2603.23640 (Hailo; reports identical output
  length across 19 greedy runs) are about speed and energy, not output correctness.
- **The v73 bug (phone) is already reported upstream, so it is not our discovery:**
  - llama.cpp #29473 (SM7750, opened 2026-09-26): HMX MUL_MAT returns inf for n ≥ 5, FLASH_ATTN_EXT fails, workaround
    `-fa off` plus HVX matmul. The maintainer confirmed some lower-end v73 parts lack FP16 HMX. Fix proposed in PR #29740
    (integer HMX), not merged.
  - llama.cpp #31645 (8s Gen 3, v73; a commenter reports the same on SM8735, our phone's chip).
  - Qualcomm GenieX #1429 ("output byte-identical regardless of the prompt").

  We reproduce it independently and measure it (4 models, 3 llama.cpp versions including today's upstream,
  test-backend-ops); the paper presents it as a measured case of silent wrong answers, with these issues cited.

### Addendum 2026-11-12 21:00: llama.cpp issue tracker (missed by the first check)
- **llama.cpp #26759** (2026-08-08, closed stale 2026-09-22, never confirmed): HMX FLASH_ATTN_EXT on SM8650 gives
  nondeterministic wrong results at kernel level (test-backend-ops). Root cause partly traced to an HMX queue race; the
  reporter says the rest is unknown.
- **PR #27042** (commit 990e3bfee, 2026-08-19): fixes the FA HMX queue ordering. It is in our pinned build.
- **Our relation:** we must cite this as prior kernel-level evidence. Ours is the model-level measurement after the fix,
  the switches with their costs, and the consequences. See `reports/nd/m9_cause.md` addendum.

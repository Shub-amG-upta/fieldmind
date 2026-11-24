# W7 related work, split into 6 independent parts (2026-11-24)

Starting point: `reports/nd/related_work_2026-11-23.md` (cited sources already read in full; 5 citation errors fixed) and
`paper_nd/NOVELTY_REVIEW.md`. What is left, by weakness: #10 related work thin, #2 "just a llama.cpp bug", #4 "so what".
Each part writes ONE notes file, `reports/nd/rw_part<N>_<topic>.md`, and touches nothing else. Merge into the paper's §2 afterwards (one session).

| part | topic | reads | answers | model* | time* |
|---|---|---|---|---|---|
| 1 | GPU nondeterminism anchors | Thinking Machines (He et al., 2025 blog), Yuan et al. 2506.09501, Atil et al. 2408.04667, Fu et al. 2601.06118, LLM-42 2601.17768, and the three cross-GPU bit-exactness papers seen only as titles: 2609.25624, 2606.00279, 2609.00363 | what is already known on GPUs (batch invariance, reduction order); what we add | Opus 5.5 high | 1.5-2 h |
| 2 | On-device NPU LLM systems | Xu et al. ASPLOS 2025 (llm.npu), Chen et al. SOSP 2025 (mobile SoC heterogeneous LLM), Hao et al. 2509.23324, Cai et al. 2607.05475 (re-read the ">1000" perplexity claim), Li et al. 2605.27435, plus a search for 2026 on-device NPU papers | does anyone report repeatability, quantisation error or scheduling effects on phone NPUs; the scheduling study (parked 5.2) | Opus 5.5 high | 1.5-2 h |
| 3 | llama.cpp / Hexagon upstream | GitHub issues and PRs with every comment: #30534, #31203, #26759, #27042, #29977, #30067, #29606, #29785, #26123, #30309, GenieX #1649; then a scan of Hexagon-related issues and PRs since 23 Nov and after our pin (b11371) that touch HMX, DMA, queues or barriers | #2: what upstream knows; anything merged after our pin that may fix our race (feeds the ~1 Dec master re-check) | Sonnet 5.5 high | 1-1.5 h |
| 4 | Vendor documentation | Hexagon SDK, QNN, Genie, LiteRT NPU delegate, MediaTek NeuroPilot, Google Tensor, Apple Core ML / Neural Engine: what they promise about repeatability, HMX / VTCM / DMA ordering, fences (`dmsyncht`); G's SDK reading is `11.49` in TASKS | "documented?" claims; prep for the 30 Nov phones | Sonnet 5.5 high | 1-1.5 h |
| 5 | Numerics, definitions and the "so what" | floating-point non-associativity and reduction order; determinism definitions (PyTorch, cuBLAS notes); argmax / near-tie stability; evaluation-run variance and leaderboard flips; agent-pipeline nondeterminism; silent data corruption (SDC) literature | §2 background and weakness #4 (consequences) | Sonnet 5.5 high | 1-1.5 h |
| 6 | Timing races, heat and hardware margins | data races and missing fences in accelerator / DSP kernels; memory models for GPUs and NPUs; temperature and timing margin in SoCs (guardbands, thermal effects on timing); thermal throttling and heat-aware mobile inference | the inferred mechanism "heat erodes the timing margin" (§5.5, limitation 4) and the heat result (§4) | Opus 5.5 high | 1.5-2 h |

*Estimates and model suggestions, not measurements.

## Rules for every part (paste this with the part's row)
1. Read each source IN FULL (PDF or all comments), not a summary. Anything not read in full is marked `summary only`. Long arXiv HTML is cut by the reader: use the PDF.
2. Every entry has an identifier (arXiv id, URL, issue number), the date you accessed it, and exact quoted sentences for every claim you may want the paper to make. Never write a citation you did not open.
3. "No one has done X" is only written with the search terms, the sources searched and the date. Otherwise write "not found by these searches".
4. Mark what each source does NOT show as clearly as what it does. Our results and theirs are never mixed in one sentence.
5. Our facts come only from `reports/nd/` and `paper_nd/*.md`; do not restate our numbers from memory. Do not edit any file except your notes file. No GitHub issue, PR or comment, and no posting anywhere (TASKS rule 9).
6. Notes file format: `# Part N` / `## Status` / `## Sources` (table: id | what it measures | what it claims | what it does not show | quotable sentence | read in full? ) / `## What it means for the paper` (max 8 bullets, each tied to a weakness number) / `## Not read or not verified`. Keep it under 3 pages.
7. If a source contradicts something the paper says, put it under `## Disagreements` and do not fix the paper.

## Suggested split between people and accounts
- **Gagan:** part 3 (he knows llama.cpp and the Hexagon backend) and part 4 (his build image has the SDK).
- **Shubham, own accounts:** parts 1 and 2 first (novelty claims for the 27 Nov abstract), then 6.
- **Any spare account:** part 5.
- Parts 1-3 matter before 27 Nov; parts 4-6 before 4 Dec.

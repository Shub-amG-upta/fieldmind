# Nondeterminism paper — run index

One row per run. All plant data is synthetic. Status is `kept`, or `rejected` with the reason.

| date (laptop) | module | folder | what changed | headline number | status |
|---|---|---|---|---|---|
| 2026-11-05 | m0 | saved runs `bevideas_A1, A2, A3, A_meas, A_soak` (no new run) | none: existing dev runs re-read by `bench/nd_repeat.py saved` | NPU Llama 3B: 595 / 4,060 reply pairs differ (uncontrolled saved runs; not a controlled test) | kept as motivation only |
| 2026-11-09 | m5 | `results/nd/m5_decisions/` | none: the 5 saved runs re-read by `bench/nd_decisions.py`, replayed under 6 merge rules | published top cause differs on 6 / 1,380 ticks (3 incidents); right vs wrong 4 / 809 scored; belief-only 0 | kept (descriptive; rule comparison waits for m6) |
| 2026-11-09 | m1 | `results/nd/m1_repeat/` | none: 100 dev requests × 5 reps, NPU 2 sessions, CPU 1 full + 2 partial (USB resets), pinned build, Llama 3B | NPU 800 / 4,500 pairs differ (47 / 100 requests); CPU 0 / 3,509 | kept (CPU arm partial) |
| 2026-11-10 | m1b | `results/nd/m1b_models/` | model: Qwen3-1.7B, gemma-3-1b-it-qat, Qwen2.5-0.5B (same 100 dev requests, both lanes, 2 sessions each) | NPU pairs differ: Qwen3 482 / 4,500, gemma 0, Qwen2.5 0; CPU 0 for all | kept |
| 2026-11-10 | m8 | `results/nd/m8_public/` | data: 300 MMLU questions (one-letter grammar) in place of the system's requests; Llama 3B both lanes, Qwen3-1.7B NPU and CPU s1 | Llama NPU letter differs 51 / 13,500 pairs (4 / 300 questions), CPU 0; Qwen3 answers "A" 299 / 300 (unusable format) | kept (partial: gemma, Qwen2.5 and Qwen3 CPU s2 not run) |
| 2026-11-10 | m3 | `results/nd/m3_builds/` | build: pinned rebuild, parent 5ad1c5d, fix c479922 (PR #30067); Llama 3B NPU, 100 dev requests | pairs differ 18.4% / 19.5% / 18.7%: the fix does not remove the variation | kept |

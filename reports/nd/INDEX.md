# Nondeterminism paper — run index

One row per run. All plant data is synthetic. Status is `kept`, or `rejected` with the reason.

| date (laptop) | module | folder | what changed | headline number | status |
|---|---|---|---|---|---|
| 2026-11-05 | m0 | saved runs `bevideas_A1, A2, A3, A_meas, A_soak` (no new run) | none: existing dev runs re-read by `bench/nd_repeat.py saved` | NPU Llama 3B: 595 / 4,060 reply pairs differ (uncontrolled saved runs; not a controlled test) | kept as motivation only |
| 2026-11-09 | m5 | `results/nd/m5_decisions/` | none: the 5 saved runs re-read by `bench/nd_decisions.py`, replayed under 6 merge rules | published top cause differs on 6 / 1,380 ticks (3 incidents); right vs wrong 4 / 809 scored; belief-only 0 | kept (descriptive; rule comparison waits for m6) |
| 2026-11-09 | m1 | `results/nd/m1_repeat/` | none: 100 dev requests × 5 reps, NPU 2 sessions, CPU 1 full + 2 partial (USB resets), pinned build, Llama 3B | NPU 800 / 4,500 pairs differ (47 / 100 requests); CPU 0 / 3,509 | kept (CPU arm partial) |
| 2026-11-10 | m1b | `results/nd/m1b_models/` | model: Qwen3-1.7B, gemma-3-1b-it-qat, Qwen2.5-0.5B (same 100 dev requests, both lanes, 2 sessions each) | NPU pairs differ: Qwen3 482 / 4,500, gemma 0, Qwen2.5 0; CPU 0 for all | kept |
| 2026-11-10/11 | m8 | `results/nd/m8_public/` | data: 300 MMLU questions (one-letter grammar) in place of the system's requests; 4 models, both lanes, 2 sessions | Llama NPU letter differs 51 / 13,500 pairs (4 / 300 questions); every other model and lane 0; Qwen3 answers "A" 299 / 300 (unusable); CPU and NPU disagree on 5–12 / 300 questions | kept |
| 2026-11-10 | m3 | `results/nd/m3_builds/` | build: pinned rebuild, parent 5ad1c5d, fix c479922 (PR #30067); Llama 3B NPU, 100 dev requests | Llama: pairs differ 18.4% / 19.5% / 18.7% (fix no effect); Qwen3: parent 11.3%, fix 5.3% (halved, not removed) | kept |
| 2026-11-10 | m4 | `results/nd/m4_probs/` | probe: per-token probabilities (top 20) on Llama 3B NPU; pinned, parent, fix builds | jitter about 0.01 nats on 99.8% of tokens; splits at near-ties (median 0.024–0.029 nats); 1.0–1.4% far-off calls; #30067 changes neither; CPU: 100% bit-identical | kept |
| 2026-11-11 | m1/m4 | `results/nd/m1_repeat/` (s4–s6, reboot test), `results/nd/m4_probs/` (cpu_s1, cpu_s2) | board reboots (boot 1: s1–s3; boot 2: s4–s5; boot 3: s6) | CPU: 0 differing pairs within any boot; boots 1 and 3 identical, boot 2 differs on 25 / 100; CPU log-probs bit-identical within a boot, differ by about 0.004 nats between boots | kept |
| 2026-11-12 | m2 | `results/nd/m2_settings/` | one change per arm: grammar off, short prompts, padded prompts (post hoc), 8-bit, cool/hot; baseline twice | short prompts nearly remove the NPU jitter (62% bit-identical, median 0.0004 vs 0.0101); grammar, 8-bit and heat do not move it; padding brings much of it back (length and content both) | kept |

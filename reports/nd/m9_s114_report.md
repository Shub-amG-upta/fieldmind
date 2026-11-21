# M9-S114: Cai et al.'s perplexity failure at 128-token windows, SM8650 (S, scored 21 Nov 18:43 laptop clock)

Registered in `m9_cause_prereg.md` (16:08, before any call). Raw: `results/nd/m9_ppl128_sm8650/` (one log per arm, `m9.log`).
`llama-perplexity -c 128 --chunks 200` (25,600 WikiText-2 tokens), stock package 99b95488c, cooling ≤ 35.1 °C and ≥ 10 min.

| model | D_a (default, 4 thr) | F_a (fix, 1 thr) | C (CPU, 6 thr) | F_b | D_b | non-finite chunks |
|---|---|---|---|---|---|---|
| Phi-3.5-mini Q4_0 | 8.8781 | 8.8781 | 8.8775 | 8.8781 | 8.8781 | 0 |
| Llama 3.2 3B Q4_0 | 16.4221 | 16.4221 | 16.4292 | 16.4221 | 16.4221 | 0 |

**Reading 2 for both models: "no failure at 128-token windows on our build"** (every NPU run within 5 % of C: Phi +0.007 %,
3B −0.04 %). Cai et al. report > 1000 for Phi-3.5 on llama.cpp commit eadc418 (5 Jan 2026), which they trace to an out-of-bounds
DMA read; our pin (99b95488c, 3 Oct 2026) is 126 Hexagon-backend commits later. Not tested here whether eadc418 reproduces it (the
B3 filler would).

**Second check (different route):** the running perplexity printed after each of the 200 chunks is identical in all four NPU runs
(default and fix, both passes) at every chunk, for both models; the CPU run differs from the NPU at 195 / 200 (Phi) and 200 / 200
(3B) chunks, in the fourth decimal. So under teacher forcing (no generation) the NPU repeats exactly here, at the default too.

**Limits:** one chip (the v79 twin is G's M9-S115); their 84-token stride and sample not reproduced; Qwen2.5-7B does not fit the
board; perplexity scores a fixed text, so it cannot show the generation-time changes the paper is about.

# The race-free answer and the corruption signature (post hoc, finished runs only) — report

## Status
DONE (analysis, 2026-11-22 14:16 laptop clock; no board calls). Post hoc throughout: nothing here was registered before the runs it reads.
Module `bench/nd_clean.py` (3 tests, 4 mutations caught). Synthetic plant data; public prompts.

## The question
llama.cpp's HMX-only thread cap (`pin-hmxcap`, `ND_HMX_NHVX=1`) never varies. Does it give **the same bits the default gives
when the race does not strike**, or a different answer of its own? And when a default call does differ, is it one of a few
recurring alternatives (as different code paths would give) or a one-off?

## Findings
**1. The fix returns the default's own race-free answer.** Share of default calls whose full record (token ids, log-probabilities,
top alternatives) is bit-identical to the cap's record for the same prompt:

| data set | chip | default calls | equal to the fix answer | fix answer is the modal default record | off-fix calls that recur |
|---|---|---|---|---|---|
| agent prompts, M9-S85 D_a / D_b | v75 | 196 | **75 (38 %)** | 39 / 40 prompt-passes | **0 / 121** |
| agent prompts, M9-S90 | v79 | 171 | **69 (40 %)** | 34 / 40 | **0 / 102** |
| seeded sampling, M9-S100 | v79 | 194 | 76 (39 %) | 34 / 40 | 0 / 118 |
| 300-call sessions, M9-S99 | v79 | 591 | 156 (26 %) | 36 / 40 | 0 / 435 |
| agent prompts, M9-S96 | v73 | 196 | 196 (100 %; did not vary) | 40 / 40 | – |
| ST-1 (1,400 / 2,500 tokens, back to back) | v75 | 298 | 5 (2 %) | 4 / 12 | 0 / 293 |
| ST-1 | v79 | 298 | 28 (9 %) | 8 / 12 | 2 / 270 (one record twice) |
| ST-1 | v73 | 298 | 293 (98 %) | 12 / 12 | 0 / 5 |

**1,342 of 1,344 calls that differ from the fix answer are one-offs** (never seen twice in their session). The default therefore
has exactly one stable answer per prompt, and it is the fix's; every change is a unique departure from it.

**2. The other fixes change the answer; the HMX cap does not.** The fewest-threads fixes are repeatable but give a *different*
record on every prompt: v75 1 thread 0 / 196 calls equal to the race-free answer (M9-S85 T), v79 3 threads 0 / 196 (M9-S90 T).
So thread counts of the *other* operations change the numbers deterministically (legitimately), while capping only the HMX
work leaves the default's numbers untouched. **For the paper's advice:** the HMX cap is the only fix that reproduces the default
model output exactly, at 1.06–1.10× (vs 1.6–2.1× for 1 thread on v75).

**3. Where and how large.** In M9-S85, 120 of 121 off-fix calls already differ at the first generated token (the prompt pass,
as `review_recheck_2026-11-19.md`'s 99.5 %), and the first difference is small: median |Δ log-prob| 0.0004 nats at that token.

**4. What the code says (llama.cpp 99b95488c, `htp/matmul-ops.c`, `hmx-queue.c`; read, not executed).** Inside an HMX matmul
the HVX thread count is used only by three stages: activation conversion to fp16 tiles (`transfer_activation_chunk_threaded`),
weight dequantization to fp16 tiles (`dequantize_tiled_weight_chunk_to_fp16_tiles`) and the output copy
(`transfer_output_chunk_threaded`). All three are element-wise; the HMX dot itself runs on one HMX unit through a separate
`hmx-queue` thread, and its accumulation over k does not depend on the m / n chunk sizes. **With one thread all three stages run
inline on the calling thread; with more they are handed to the worker pool.** An element-wise stage split across threads cannot
change the arithmetic, so a thread-dependent result can only come from a stage reading data before it is complete (or after it is
overwritten). Findings 1–3 are what such a race predicts: one correct answer, unique small departures, in the prompt pass.
This upgrades §5.5 step 7 ("timing race", inferred) with a second, independent line of evidence; it is still not an
instruction-level proof (the 29 → 58 extra `syncht` barriers of M9-16 did not help, unexplained).

**5. A per-token hazard (exploratory).** With "clean" defined by the fix answer, P(clean) per call fits exp(−λ · prompt tokens):
λ = 1.35 per 1,000 tokens (v75) and 1.28 (v79) on the agent prompts (630–815 tokens, cool start). Out of sample on ST-1:
v79 1,400 tokens predicted 0.168, observed 0.174; v79 2,500 tokens 0.041 vs 0.013; v75 1,400 0.152 vs 0.027; v75 2,500 0.034
vs 0.007. Within ST-1, clean calls fall with temperature (v75: 5 / 106 below 70 °C, 0 / 192 above; v79 1,400 tokens: 60 % below
70 °C, 28 % at 70–80, 14 % at 80–90 °C); a fit with λ doubling every 12 °C (v75) / 21 °C (v79) does not predict the agent runs
well (0.41–0.51 vs 0.38 observed on v75; 0.53–0.61 vs 0.40 on v79; those runs logged only start / end temperatures).
**Bigger models hit it more often** (mode proxy, a prompt's modal record counted clean only if seen ≥ 2 times; checked against the
fix answer: v79 ST-1 0.094 vs 0.094, v75 ST-1 0.007 vs 0.017, v75 agent 0.337 vs 0.388, i.e. conservative): under the same
back-to-back 1,400 / 2,500-token stress on v75, clean share Llama-3.2-1B 0.37, Qwen3-1.7B 0.27, Llama-3.2-3B 0.01–0.02 (hazard
~0.5, ~0.7, ~2–3 per 1k tokens; M9-S127 and ST-1, different sessions).

## Verification
| step | result |
|---|---|
| ran the module | `bench.nd_clean check` on 11 data sets (table above); full output in the session log |
| self-tests | 3 passed |
| independent re-derivation | clean calls in M9-S85 by a numeric route (token ids + log-prob arrays compared with `numpy.array_equal`, no hashing): 38 / 98 and 37 / 98, equal to the hash route; identical pairs among off-fix calls 0 by the numeric route too |
| mutation check | MIN_MODE 2 → 1 (caught by test_mode_proxy), SKIP 2 → 0 (2 tests), recurring count zeroed (test_clean_share), reference-varies guard removed (test_reference_must_not_vary) |
| other numbers re-derived today from raw rows | M9-S125 H 151 / 178, C 132 / 180, p = 0.0053 (exact); M9-S129 garbage 76 / 300 = 0.253 (G: 0.255, denominator 298), burst 1.27, R 0.030; M9-S124 D1 269, F2 0 (exact), D2 556 with pooled modes vs 549 by the registered per-file scorer; M9-S121 C 2 odd |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| a fix that only removes a race leaves the race-free output unchanged | fix answer = default's modal | 39 / 40, 34 / 40 … | OK |
| a race gives unique departures, not recurring variants | ~0 recurring | 2 / 1,344 | OK |
| longer prompts → fewer clean calls | down | 38 % (~720 tokens) → 2–9 % (1,400–2,500) | OK |
| hotter → fewer clean calls | down | ST-1 tables above | OK (heat and call order confounded within ST-1; M9-S125 makes heat causal on v79) |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| SKIP | 2 | as every m9 scorer | – | which calls count |
| MIN_MODE | 2 | DESIGN: a modal record seen once is not evidence of a stable answer | 2–3 | the mode proxy only (finding 5) |

## Disagreements recorded, not resolved
- The hazard law misses ST-1's long / hot cells by 3–6× and the agent runs by 1.1–1.5×; recorded, no refit.
- **v79 HMX cap 3 (M9-S83):** 0 / 180 calls equal the cap-1 answer, and 85 of its 180 calls fall in recurring records. By finding 4 a
  thread split should not change arithmetic, so either every cap-3 call is struck, or the cap-3 parameters (a 3-way split of the
  activation columns, `n_col_chunks = n_threads`) change something the code reading missed. **Unexplained.**
- Finding 2 attributes the fewest-threads arms' different answer to the *other* operations' thread count; not tested directly.

## Blocked / needs a decision
- New registered runs that would turn findings 4–5 into tests (proposed, not registered): (a) **per-stage inline build** — run only
  one of the three stages inline (activation / dequantization / output copy) at the default threads, to see which hand-off
  carries the race; (b) a **length × held-temperature grid** with the cap answer as reference, to test the hazard law forward;
  (c) an **answer-level 8B run with a predicted clean share** written before it (M9-S112 had the right D / F design, but its no-start time passed; correction, 22 Nov 14:3x: an earlier line here said it was perplexity only, which was wrong). All three were registered as M9-S137 to M9-S141 (Shubham: "queue it").
- **Framing (W1 cuts both ways):** finding 4 locates llama.cpp's variation in llama.cpp's own HVX / HMX orchestration, which makes
  it look more like a llama.cpp bug; Genie and LiteRT still vary by other triggers. Which framing to lead with is Shubham's and
  Gagan's call.

## What I could not verify
- The code reading is not executed: whether `hmx_queue_pop` returning implies the HMX writes are visible to other HVX threads is
  not documented in the source; I did not run the kernels.
- Genie and LiteRT give no token probabilities, so the same signature cannot be measured for them; at the text level every
  runtime shows recurring texts (expected: different corrupted records flip the same near-tie word), so text cannot tell
  mechanisms apart.
- Temperatures inside the agent runs (only start / end logged).

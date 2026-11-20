# Long-context and long-running behaviour across runtimes and chips: what we have, and the gaps (post hoc)

**Audit note (S, 21 Nov):** llama.cpp "varies" counts below are at the token-record level (log-probabilities included);
reply-text counts are 3–25× smaller (`audit_2026-11-21.md` §1). Genie rows are reply text.

## Status
PARTIAL. This is a descriptive, post hoc collation of existing registered runs; it makes no new registered reading.
Shubham asked (19 Nov 12:00) for a comparative analysis of long-context, long-running runs across all runtimes and chips.
- **Long context** = prompts of 1,400–2,500 tokens.
- **Long running** = at least 300 calls in one server session.

Most cells exist for llama.cpp's NPU path. Almost none exist for the other runtimes. A registered gap-filling study is
proposed at the end and needs Shubham's decisions before it is registered.

## The matrix (existing results)
Cells give the result and the report. "agent" = the 20 agent prompts (~720 tokens). "length sweep" = 6 FaultExplainer TEP
sources cut to 12 lengths from 50 to 2,500 tokens, 5 reps, 16 answer tokens.

| runtime, chip | short prompts, short session | long context | long running (≥ 300 calls) | long context **and** long running |
|---|---|---|---|---|
| llama.cpp NPU default, v75 (4 thr.) | varies: 20 / 20 (many runs) | **varies**: 30 / 30 long cells (M9-S50); from 700 tokens at 3 and 2 thr. (M9-S38, S45b) | **varies and grows**: 18 % of pairs over 2 × 500 calls (m1); agreement 0.61 → 0.36 within sessions (review) | not run |
| llama.cpp NPU default, v79 (6 thr.) | varies: 20 / 20 | **varies**: share 0 from 110 tokens (M9-46); 2,500-token prompts with 1,400-token answers 95 / 108 garbage (M9-25) | **varies and grows**: 94 / 90 of 100 prompts over 300 calls (M9-S76); agreement 0.51 → 0.24 | partly: M9-25's 108-call arms at 2.5 k tokens |
| llama.cpp NPU, 1 thread, v75 | repeatable | **holds**: 0 / 144 cells to 2,500 tokens (M9-S57) | holds over 300 calls (M9-S44 / S55 controls; one deterministic first-occurrence call) | not run |
| llama.cpp NPU, 100 µs wait, v75 | repeatable | **partial**: 4 / 1 of 30 long cells; clean only to ~1,400 tokens (M9-S50) | **holds**: 0 / 596 (M9-S55) | not run |
| llama.cpp NPU, HMX-only cap 1, v75 | repeatable, 1.06× (M9-S85) | not run | 300 calls per arm running now (M9-S92) | not run |
| llama.cpp NPU, 3 threads, v79 | repeatable | **holds**: 0 / 72 cells for each of 6 models (M9-S53, S45a) | **holds**: 0 odd of 1,998 in one session (M9-S54); 0 / 596 under CPU load (M9-49) | not run |
| llama.cpp NPU, 100 µs wait, v79 | partly | 0 / 108 garbage at 2.5 k (M9-25) | **fails**: 71 / 596 odd, all after call 100 (M9-44) | not run |
| llama.cpp board CPU, both chips | repeatable (M9-S64) | not run at 2,500 | v75: 0 differing pairs within each session over 500 calls (m1, GSM8K m8b; across days only the template date) | not run |
| llama.cpp board GPU (OpenCL), both | repeatable (M9-S64, 100 calls) | not run | not run | not run |
| Qualcomm Genie, v75 (3B export) | repeatable on agent prompts | **holds to 1,900**: 0 / 132 cells (M9-S52); 2,500 not run | not run | not run |
| Qualcomm Genie, v79 (1B export) | repeatable on agent prompts (0 / 20) | **small variation**: 3 and 6 of 71 cells, mostly 1,400–2,500; one 2,500 cell always fails (M9-48) | not run | not run |
| LiteRT CPU, v79 (Gemma 3 1B) | repeatable (M9-S66, 196 calls) | not run | not run | not run |
| LiteRT GPU / NPU | GPU crashes (shader compiler); NPU not reachable (no Qualcomm dispatch library) | – | – | – |
| llama.cpp Apple M5 GPU (Metal) | repeatable (M9-S70, 196 calls) | not run | not run | not run |
| Apple Neural Engine (Core ML) | repeatable on LLM-shaped graphs (M9-52), not a full model | – | – | – |
| llama.cpp Mac CPU | M9-S91 running (100 prompts × 3 passes) | not run | not run | not run |

## What the existing results already say
1. **Only llama.cpp's NPU path has been stressed on both axes, and it fails on both at default threads.**
   - Long prompts make it worse on v75; on v79 it is already at its worst from about 110 tokens.
   - Long sessions make it worse on both chips.
2. **The fixes behave differently on the two axes.**
   - Fewer threads hold on long prompts (v75, v79) and on long sessions (v79: 1,998 calls).
   - The 100 µs wait holds on long sessions only on v75, and on long prompts only up to about 1,400 tokens.
   - No fix has been run with long prompts **and** a long session together.
3. **Genie is the only other runtime tested on long prompts.**
   - Clean to 1,900 tokens on v75 (3B).
   - A small residual on v79 (1B), mostly at 1,400–2,500 tokens, and one 2,500-token prompt that always fails.
   - It was never run for a long session.
4. **The CPU, both GPUs, LiteRT and Metal were only tested on short prompts in short sessions** (100–196 calls), except the
   v75 board CPU's 500-call sessions. "Repeatable" for them is a short-test result.

## Gaps that matter for the paper
- **G1, most important:** long prompts × long session for the fix on each chip (3 threads v79; 1 thread or the HMX cap v75).
  This is the deployment case.
- **G2:** the same for the comparison runtimes: Genie (both chips), board CPU, board GPU, Metal, LiteRT CPU.
  It turns "repeatable in short tests" into a claim that holds where llama.cpp fails.
- **G3:** Genie at 2,500 tokens on v75, and the cause of Genie's failing 2,500-token cell on v79 (context limit or fault).

## Proposed study (not registered; needs Shubham's decisions)
- **Prompts:** the 6 length-sweep sources at 1,400 and 2,500 tokens (12 prompts), answers capped at 60 tokens.
  The date is pinned on llama.cpp; Genie and LiteRT render their own templates (to check).
- **Session:** one server start per arm, 300 calls (12 prompts × 25 reps). For slow paths (CPU, GPU) 100 calls,
  stated as such.
- **Measures:** prompts varying; odd calls and their call index (late failures); garbage; failed calls; chip temperature
  per call block; median call time.
- **Arms:**

  | machine | arms | estimated time |
  |---|---|---|
  | SM8650 | NPU default, NPU 1 thread, NPU HMX-only cap 1, CPU (100), GPU (100), Genie 3B | ~6 h with cooling |
  | SM8750 | NPU default, NPU 3 threads, CPU (100), GPU (100), Genie 1B, LiteRT CPU (Gemma 1B) | ~5 h (G) |
  | 24 GB Mac | Metal, Mac CPU | ~1 h (G) |

- **Readings (to fix at registration), per arm:**
  1. "holds": 0 prompts varying and 0 odd calls;
  2. "late failures": odd calls only after call 100;
  3. "varies".
- **Needs no build.** The Genie bundles, the LiteRT runner, the GPU lane and the length prompts all exist.

## Verification
| step | result |
|---|---|
| sources | every cell taken from the named report's registered reading or results table (`reports/nd/INDEX.md` rows checked against the reports' Status sections, 19 Nov ~12:05) |
| independent re-derivation | not applicable (collation; no new numbers) |

## What I could not verify
- Genie's own chat-template handling of dates (whether its prompt carries a date) was not checked.
- The v75 board CPU's 500-call sessions were on agent prompts, not long prompts.

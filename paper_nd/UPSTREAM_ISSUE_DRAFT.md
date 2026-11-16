<!-- ⛔ DO NOT FILE WITHOUT ASKING SHUBHAM FIRST (TASKS rule 9, 2026-11-16). This applies to every person and every
     Claude session: no issue, pull request or comment on llama.cpp (or anywhere outside this repo) until Shubham has
     said yes to this specific post, recorded as a line in paper_nd/TASKS.md.

     PRE-FILING SAFETY CHECK (all boxes, after Shubham's yes, before posting):
     [ ] Shubham said yes to this post (TASKS line, date and time) — and Gagan agrees
     [ ] it is the right place: issue vs PR, the right repo (ggml-org/llama.cpp), not a duplicate (search open and closed)
     [ ] no private data: no names or emails beyond the poster's own account, no laptop paths, no keys or tokens,
         no board serials, no plant or agent data, no unpublished paper text beyond what is below
     [ ] every number traces to a report in reports/nd/ and was re-read against it that day
     [ ] nothing in it is marked unverified, guessed or "post hoc" without saying so in the text
     [ ] links checked: #26759, #27042, #29977, #30067 open and say what the draft says they say
     [ ] this comment block, and every other HTML comment, is removed from the text that gets posted
     [ ] for a PR only: the patch builds at the stated commit, the change is the one tested, and the repo's
         CONTRIBUTING.md / AGENTS.md (AI-use disclosure) are followed
-->

<!-- DRAFT for a llama.cpp GitHub issue (task #10). Not posted. Gagan files it, and only after Shubham's yes (rule 9).
     Updated 2026-11-16 (S): M9-23/24/27/31 (fix attempts, no effect), M9-25 (garbage), M9-37 (HMX switch), M9-40 /
     M9-S6c3 (single op), the tuner (M9-35/39), and the related-work facts checked on GitHub the same day.
     Keep every number traceable to reports/nd/. -->

# Hexagon backend: run-to-run nondeterministic output at temperature 0 when HMX matrix-multiply output is copied out by more than one HVX thread

## Summary
- **The symptom:** with `--device HTP0`, the same request at temperature 0 gives different log-probabilities, and
  sometimes different replies, from call to call. At the default HVX thread count, about 0–21% of identical-prefix token
  positions are bit-identical across 5 repeat calls (Llama 3.2 3B Q4_0, 20 prompts). On v79 long prompts at the default
  thread count also give "@" (token 31) garbage replies.
- **Where it is:** it needs the HMX matrix-multiply path **and** more than one HVX thread **and** a full model graph:
  - one HVX thread, or matrix multiply off HMX, makes calls bit-identical;
  - with everything else fixed, a micro-batch of 4 rows (HVX only) is bit-identical and 5 rows (HMX) is not;
  - one HMX multiply run alone, 500 times, does not vary on v79 (and only rarely on v75).
- **A working fix exists but is not free:** a 100 µs wait at the entry of the HMX output copy
  (`transfer_output_chunk_threaded`) makes calls bit-identical on both chips and removes the "@" garbage, at +14–21% per
  call. Fixes aimed at HMX store completion (read-back, polling, no overlap with the next job) do not work, so **the exact
  mechanism is open.**
- **Where reproduced:** SM8750 (v79) and SM8650 (v75), at 99b95488c (which includes #27042) and on master adde94c11.

## Environment
| | |
|---|---|
| boards | Snapdragon SM8750 (Hexagon v79, 6 HVX threads, 1 HMX) and SM8650 (v75, 4 HVX threads, 1 HMX), Qualcomm dev kits |
| llama.cpp | 99b95488c (b11371), built with the `arm64-android-snapdragon-release` preset in `ghcr.io/snapdragon-toolchain/arm64-android` (digest `c012b817…`); also master adde94c11 |
| model | Llama 3.2 3B Instruct, Q4_0 (token embedding and output Q8_0); also Qwen3 1.7B Q4_0 |
| server | `llama-server -c 4096 -np 1 --device HTP0 -ngl 99 -fit off --cache-ram 0`; temperature 0, seed 0, `cache_prompt: false`, logprobs on |

## Reproduce
Send the same chat request (prompt about 700 tokens) 5 times. Compare the returned token log-probabilities bit for bit.
- **Default HVX threads:** most prompts give more than one sequence.
- **`GGML_HEXAGON_NHVX=1`:** all identical.
- **`-ub 4` against `-ub 5`** (6 threads, v79): identical against not identical.

`test-backend-ops` does not reproduce it reliably: a single Q4_0 4096 × 14336 multiply at 3, 4, 5 and 8 rows gave 0 of
4,000 differing runs on v79; on v75 single multiplies differed in 11 of 4,000 runs at the default thread count and 0 of
4,000 at one thread. The model-level request above is the reproduction.

## Evidence (each test pre-registered before it ran; 20 prompts × 5 calls per arm unless noted)
| test | result |
|---|---|
| HVX thread count 1…6 (v79), 1…4 (v75), two passes each | repeatable up to 3–4 threads on v79 and 1 on v75 (Llama); never better with more threads |
| `MM_SELECT=1` (matrix multiply off HMX), v79 | 100% bit-identical |
| **micro-batch `-ub 4` vs `-ub 5`, 6 threads, v79** (HMX is used only above 4 rows) | **4 rows: 100% and 100%; 5 rows: 0.4% and 0.0%** |
| one HMX multiply alone, 500 runs per case (v79 / v75) | 0 of 4,000 / 11 of 4,000 at default threads (0 at 1 thread) |
| op fusion off; op batch 1 (v79) | no effect |
| `syncht` at every HVX↔HMX hand-off (4 points) | no effect |
| one HVX thread for activation staging / weight dequantisation / **output copy**, each alone (2 arms each) | 0.8–12% / 7.6–11% / **100% and 93.8%** (pinned: 20.7%) |
| **100 µs busy-wait at the entry of `transfer_output_chunk_threaded`** (6 threads, the column split unchanged) | **100% and 100%** on v79; **100% and 99.85%** on v75 with fused attention on (pinned: 0–2%) |
| wait sweep 0 / 1 / 5 / 10 / 30 / 100 µs (v79, two passes) | 1–30 µs: no effect; 100 µs: 100% and 93.5% (one call in about 390 over all 100 µs arms still differed) |
| the output copy forced to the row split instead of the column split (6 threads) | 0.19% and 0.20%: the split pattern does not matter |
| reading back one word of each output tile on the HMX thread before the job returns | no effect (12.8% and 6.5%) |
| polling until HMX has overwritten a marker in every output vector before marking the job done | no effect (15.3% and 5.8%); costs about 0.1 s per call |
| the output copy no longer overlapping the next HMX job | no effect (53.9% and 30.9%) |
| "@" garbage, long prompts (about 2,500 tokens), v79 | pinned 95 of 108 replies; 100 µs wait 0 of 108 |

## What we know about the mechanism
- It needs HMX output, more than one HVX copy thread, and back-to-back work in a model graph.
- A delay at the start of the output copy removes it; a delay of 30 µs or less does not.
- **We first suspected that the HMX job is marked done before HMX has stored its output** (`hmx_queue_process` sets
  `d->done` when `d->func` returns; `core_dot_chunk_fp16` issues `mxmem` / `HMX_STORE_AFTER` and returns). Three fixes
  aimed at that (read-back, polling for store completion, no overlap with the next job) had no effect, so that
  explanation is at best incomplete. **We do not know the mechanism.** We could not find public documentation of HMX
  store-completion semantics; corrections are welcome.

## Workarounds (measured)
| workaround | repeatable? | cost per call |
|---|---|---|
| 100 µs wait at the entry of the output copy (patch) | yes, both chips (one rare tail call in about 390 on v79) | +14–18% (v75), +19–21% (v79) |
| fewer HVX threads (`GGML_HEXAGON_NHVX`) | yes at 3 threads on v79 (Llama and Qwen3, 800 calls each); 1 thread on v75 for Llama | v79: +7–10% at 3 threads; v75: about 2× at 1 thread |
| a load-time check that picks the largest thread count giving 300 identical calls | chose 3 on v79 for both models; 500 / 500 identical afterwards | 13–20 min once per chip and model |

## Related
- **#26759** (v75, Aug 2026): `FLASH_ATTN_EXT` gave nondeterministic wrong results on the HMX path in
  `test-backend-ops`; the reporter traced part of it to an HMX queue-ordering race in flash attention and said "the
  other issue … is still unknown". **#27042** ("hexagon: fix FA HMX queue ordering…", merged 2026-08-19, merge commit
  990e3bfe) says it should fix the nondeterministic results reported there. **99b95488c contains #27042** (849 commits
  after it), so the variation reported here persists with that fix, and it is in the matrix-multiply path (it switches
  on at 5 rows and stays with fused attention off on v79).
- #29977 / #30067 (CPY/CONCAT copies, L2 flushing): a build with #30067 does not remove this variation for Llama 3B
  (18.7% of reply pairs differ, against 19.5% at its parent); for Qwen3 1.7B it halves it (11.3% → 5.3%) without
  removing it.
- Qualcomm's Genie runtime on the same SM8650, same prompts: repeatable (0 of 396 reply pairs differ).

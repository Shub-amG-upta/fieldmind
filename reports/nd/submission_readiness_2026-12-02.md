# Submission readiness and full re-check, 2 Dec 2026 (evening) — report

## Status
PARTIAL. Laptop only, no board calls. Checked: the CFP rules against the built PDFs, every registered result family against the
v4 paper (body + appendix), Draft B (30 Nov) against v4 for dropped results, the abstract's numbers against their reports, and the
runs of 25 Nov - 2 Dec (after the last raw-data review, `rawdata_review_2026-11-24.md`). Not done: a sentence-level audit of every
number in v4 (the last one, `paper_nd/NUMBER_AUDIT.md`, is from 13 Nov and covers the old Markdown drafts only).
Synthetic plant data; no energy figures computed here.

## Summary (most important first)
1. **BLOCKER, format.** The CFP says "Font size no smaller than 10 points" and asks for `\documentclass[sigconf,10pt]{acmart}`.
   `paper.tex` uses `[sigconf]`, which is **9 pt** (measured: `\f@size` = 9 without the option, 10 with it).
2. **BLOCKER, length.** "Papers must not exceed twelve (12) ... pages for the main content". Even at 9 pt the body runs onto page 13
   (end of related work, conclusion, AI-use section; REFERENCES starts on page 13). At 10 pt (test build, not kept) REFERENCES starts
   on page 15: the body is about 14.3 pages, so **about 2.3 pages must be cut**. Over 12 pages = "will not be reviewed".
3. **Needed, packaging.** `paper.tex` sends readers to "the appendix of the full version", which a reviewer does not have. The CFP
   allows an appendix of any length after the references in the same PDF. Submit the full draft (body + references + appendix).
4. **Needed, artifact link.** The abstract and §11 say "We release the fixes, NDGuard, the stress protocol and the phone checker",
   but the paper gives no link. Single-blind, so a named repository is allowed; making one public needs Shubham's and Gagan's yes.
5. **A weakness the data already closes is not in the paper.** §6.1 says Fix A has "one case it does not cover": two clients on one
   two-slot server. **M9-S204 (registered, valid, 8 Gen 3)** admitted the same paired requests one at a time and read "serialized
   replies repeat": text odd calls 4 / 0 / 0 / 3 of 196 (O_a, Q_a, Q_b, O_b), at the same throughput (0.025-0.029 answered per s in
   every arm). Re-counted from the raw rows by prompt id (a route the scorer does not use): 4, 0, 0, 3; prompts varying in text per
   client [1, 2], [0, 0], [0, 0], [1, 2]. Equal. M9-S204b (8 Elite) was inconclusive (no overlap variation there with the cap).
6. **Two claims read stronger than the data.** (a) The 37 % misranking is a post hoc what-if (two hypothetical settings 10 points
   apart, each given the 8 Elite default's pass-to-pass spread, which includes the "@" garbage bursts), but §8 says "We compared two
   settings ... using one pass each", which reads as a measured comparison. (b) The abstract gives Fix A's cost as "6-10 %"; §6.2 says
   "up to about 20 % on cool 2,500-token prompts" and Table 4's energy column reaches 1.32x on v79.
7. **Stale cells.** The appendix model-file tables still say "reg." (registered, not yet run) for M9-S178 and M9-S179, which have
   run (`full/quantization_table.tex` lines 15 and 29, `full/quantization_summary.tex` line 14).

## Verification
| step | result |
|---|---|
| CFP read | sigmobile.org/mobisys/2027/call_for_papers/ (2 Dec): 12 pages main content incl. figures; appendix and references unlimited; font >= 10 pt, `[sigconf,10pt]`; US letter; single-blind; LLM text must be identified; deadline 4 Dec 23:59 AoE |
| font size | minimal acmart file: `[sigconf]` -> 9, `[sigconf,10pt]` -> 10 |
| page count | paper.pdf (9 pt): 14 pages, REFERENCES on page 13; 10 pt test build: 16 pages, REFERENCES on page 15 |
| placeholders | `pdftotext` of both PDFs: no "pending", TODO, "??"; one "reg. = registered, not yet run" legend with 3 stale cells |
| S204 re-derivation | text odd calls 4 / 0 / 0 / 3 by the scorer and by a by-prompt-id recount of the raw rows; relative difference 0 |

## Coverage: every registered result family against v4
Covered in v4 (body or appendix): the race on v73 / v75 / v79, the stress protocol, Genie (heat, overlap, GenieX), LiteRT (two
processes, newest stack 5 / 1,196), MediaTek, Apple, Intel, AMD, board CPU / GPU, Mac Metal, GSM8K, MMLU, the monitoring agent,
Fix A / Fix B / partial cap / wait / re-ask, heat (randomised, powered), session age, the risk model (held-out, forward, day 2),
cause tests (barriers, DMA, task-twice refuted, #30067), quantization (S226 / S230 / S231), sampling (S229), the prompt cache
(including S220's batch-shape explanation, appendix), two slots, the 8B, energy, NDGuard (S183 / S184 / S227r).

In Draft B or the registration file but **not in v4**:
| result | registered? | suggestion |
|---|---|---|
| M9-S204: one-at-a-time admission removes the two-client case, throughput unchanged | yes, valid | add one sentence after "one case it does not cover" (closes a stated limit) |
| AMD: two FastFlowLM processes fail (61 of 61 calls time out in the NPU command queue) | yes (ST-1amd2 P) | §4.1 says AMD held "under the same tests"; add "(two processes could not run: every call timed out)" |
| AMD call count: Figure 2 shows 0 / 1,100; ST-3amd (2,060) and ST-4amd (1,270) also held | yes | optional: larger count, same reading |
| Genie held below 80 C: odd calls 10 -> 2 of 300, not zero (M9-S121) | yes | optional (appendix) |
| a restart clears "@" garbage (M9-S160: 17 of 800 first tries garbage, 0 of 17 retries) | yes | optional (appendix, practical advice) |
| Cai et al.'s 128-token windows on our build (M9-S114 / S115) and Phi-3.5 | yes | §10 cites Cai; a one-line result would help the comparison if it is clean (not re-read here) |
| upstream ggml-hexagon 2.0 (S195, S209*, S228) | yes | left out by decision (30 Nov rule); B5 asks |

## New findings and hypotheses (post hoc unless marked)
1. **(verified, registered results combined post hoc) Serialising NPU work removes every overlap-triggered variation we measured,
   in all three runtimes:** llama.cpp two clients on one server (S204: 4 + 3 -> 0 + 0 odd), Genie overlapping processes (140 of 142 ->
   0 of 144 one after another), LiteRT two processes (65 + 49 of 1,196 -> 0 of 598 with one). Fix A itself serialises the HMX jobs inside a call.
   The one exception we know is Genie's heat-only changes (89 of ~2,100, one process at a time?). This is untested: we have not
   checked whether the Genie stress protocol ran calls one at a time. This answers the reviewer point "the three runtimes share
   only a symptom" with a shared *remedy*: one remedy works in front of all three. It also makes NDGuard's remedy (SerializeCalls)
   the same for every runtime. It does not claim a shared cause.
2. **(hypothesis, testable on the laptop tonight) The two-slot case may be batch-shape dependence, not the NPU race.** With Fix A, two
   separate NPU servers held (Draft B; claims table row 4) but two slots in one server varied (S186). Two slots batch both
   sequences together, so a reply depends on what it was batched with. That is the same mechanism as S220's prompt-cache effect, which
   also changed CPU replies. If two clients on a CPU-only server with `-np 2` also vary, the uncovered case is not NPU-specific, and
   Fix A covers every NPU-specific case we found. Proposed M9-S233 (registration before any call): laptop CPU, `-np 2`, S186 design,
   two clients at once vs one, `--cache-ram 0`. Needs Shubham's start.
3. **(verified, S227r) NDGuard is late on LiteRT because LiteRT's changes are sparse** (62 of 800 unguarded calls); predicted first
   switch 5.3 / 2.1 checks, observed 5.0 / 3.5. Already written as B8 (on hold until the NDGuard runs end).
4. **(open) M9-S227b (Genie NDGuard)** ends about 22:30; M9-S232 (trigger checks) not yet registered.

## Disagreements recorded, not resolved
- The abstract's "6-10 %" cost against §6.2's "up to about 20 %" on long prompts and 1.32x energy on v79. Both are measured; the
  abstract quotes only the short-prompt range.
- The abstract's "37 % of trials" is a what-if built on a spread that includes garbage bursts, the 8 Elite default only; on the
  8 Gen 3, 1- to 2-point gaps reverse in 6-32 % (also what-if, except the measured NPU vs CPU 6 of 100).
- `full/abstract_final_26nov.tex` is commented "verbatim, as registered on HotCRP", but its second paragraph now reads "model and
  decoding settings (quantization, temperature, truncation)" (A2, applied earlier). HotCRP must be updated to the final abstract.

## Blocked / needs a decision
1. **The 2.3-page cut at 10 pt** (blocker; your standing rule: cuts are made with the professor). Options: (a) move whole subsections
   to the appendix (candidates by size: §8 benchmarks, the energy paragraph, §7.3 NDGuard detail, Table 7 related-work matrix);
   (b) shrink figures; (c) both. Nothing cut yet.
2. **Which PDF is submitted:** the full draft (body + appendix) is recommended; then `\appx` must print "Appendix X".
3. **Artifact link:** public repository or "available on request"?
4. **S204 sentence, AMD wording, 37 % wording, abstract cost range, stale "reg." cells:** each needs your yes (before / after text in the chat reply).
5. **M9-S233 (two slots on the CPU):** register and run on the laptop?

## What I could not verify
- A sentence-level audit of all v4 numbers against their reports: not done since 13 Nov (old drafts). About 2 hours. Headline numbers checked here:
  13-63 % (leaderboard_flips: 0.13-0.63), 37 % (what-if table), 3,560 ticks (body: 0 of 3,560 with Fix A, 86 at the default), 6-10 % (Table 4).
- Whether the Genie stress calls (89 of ~2,100) ran one process at a time (matters for new finding 1's exception).
- The 10 pt line count per column (CFP: at most 55 lines per column) was not measured.

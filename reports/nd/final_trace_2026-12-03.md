# Final number trace and review, 3 Dec 2026 — report

## Status
DONE for the main text (every number-bearing sentence, 226, traced to a report or raw rows); PARTIAL for the appendix (every
distinctive number — decimals, thousands, 3+ digits — matched against all reports automatically, the 7 unmatched traced by hand;
small integers in appendix tables not traced one by one). Laptop only; no board calls. Synthetic plant data.

## Verification
| step | result |
|---|---|
| ran it | `pdftotext` of final_draft_paper.pdf; tracer `scratchpad/tr.py` over reports/; raw recomputations below |
| self-tests | build clean (no "??", no undefined refs); body 11.97 pages (REFERENCES p. 12 right column) |
| independent re-derivation | S144 Fix A energy from result.json: 1.074 / 1.114 (paper 1.07 / 1.11); S132 LiteRT v79 recount from rows: 16 / 14 (scorer 16 / 14); S113 v79 300-call cost 2,528 / 2,481 ms = 1.02; ST-1 cool 2,500-token cost 1.18 (v75) / 1.11 (v79); Intel H arm median 101 C; S86 heat bands recomputed (below) |
| mutation check | n/a (no code changed) |

## Corrections made (paper)
| where | before | after | source |
|---|---|---|---|
| §6.1 | about 2 % over 300-call sessions | ... on the 8 Elite | S113 1.02×; S92 (v75) 1.08× |
| §4.4 | at most ... 2 with the race | 4 with the race | quant_s226.dat top_race qwen05 = 4 |
| §5.2 | 100 µs wait removed it on both chips (0 of 20 in both passes) | 8 Gen 3 0 / 20; 8 Elite nearly (0 to 3) | M9-21 0/1, M9-42 0/3, ub4fix 0/0 |
| §7 | ALFWorld paths | + the agent solved no game either way | S203 / S203b limits |
| §7 | With the fix ... on either chip | With a fix ... | 8 Elite agent used Fix B (S95) |
| §4.5 | per-chunk values differed in 4 to 14 of 100 chunks | in some runs ... up to 38 of 100 | m9_ppl_* logs: 0–38 differing printed values |
| §6.3 | Appendix 11 (wrong ref) | Appendix (NDGuard, Block by Block) | label fix |
| App. F | heat bands 508/96/114/158/300, 17.3 % | 868/120/140/180/480, 18.5 % | S86 raw rows, pass-start CPU temp (= INDEX: 0/864, 89/480) |
| App. F | 372 splits, 16,944 positions | removed | not reproducible from m4 data; shares 90.6 % / 15.8 % trace |
Earlier the same day: Fig 3 caption (LiteRT hot tier), §4.4 S234 "four of the five files", 6 wording fixes, Fig 1/2b/5/11.

## Traced without change (main text, selection)
13–63 % / 0.72 (M9-41); 37 %, 26 passes (leaderboard_flips); 6–10 % (S96 1.10, S85 1.06, S90 1.06); up to 20 % (ST-1 raw);
3,560: 86 (S93), 81 / 0 Fix A (S193), 73 / 3,555 (S95); §4.1 all counts (ST-1, Genie, S213r, S212, S119, S132, S211c, S123+S215,
ANE, Intel ST-1i–i3, AMD 1,100+2,060+1,270+1,100); heat (S125, S130, S150, S167); onset (onset.dat); quantization (quant_s226.dat);
sampling (S113, S229); cause (op check 5,250, M9-16 29→58, M9-S42, M9-44, S137, S47 793,810, M9-37/S48); Table 3 and energy
(S144, S145, M9-36, energy_threads, S126); risk (S172, S176, rawdata_review_2026-11-24, S168/S169, S122); NDGuard (guard.dat,
S201 vs S183 1 vs 44, S227r, S227c); §7 (M9-S41/S51 20 of 54, silent_examples, m6_decisions, S203/S203b); §8 (S204, S233).

## Disagreements recorded, not resolved
- The agent table's "with the fix" mixes Fix A (8 Gen 3, S193) and Fix B (both chips, S93/S95); now worded "a fix".
- 8 Gen 3 300-call Fix A cost is 1.08× (S92, D arms only 100 calls); the paper quotes the 8 Elite's 1.02×.

## What I could not verify
- Small integers inside appendix tables were not traced one by one (the automated pass checks only distinctive numbers, and only
  that the number appears somewhere in the reports, not in the right context).
- Data before 23 Nov relied on rawdata_review_2026-11-23/24 (448 arms, 76,604 calls) rather than a fresh recount.

## Addition, 3 Dec evening: unbroken-reply accuracy (intro, §1)
Added: "the replies that did not break scored 0.72, the same as with the fix, so the fix restores the model's answers
rather than improving them." Source: recomputed from `results/nd/m9_gsm8k_sm8750/D_s1.jsonl` and `D_s2.jsonl` with
`bench.nd_gsm8k.final_number` and `bench.nd_stress.garbage`: default 1,000 calls, 514 broken (5 of them still had the
right final number), 486 not broken, 352 of those correct = 0.724; fix 720 / 1,000 = 0.720. A first estimate from the
appendix table (357 / 486 = 0.73) wrongly assumed every broken reply was scored wrong; it was replaced before commit.
Caveat: questions that break may not be a random sample, so this shows "about equal", not that the race leaves
unbroken replies untouched. Trim to keep length: "We sent the same 100 GSM8K questions ten times to the same model"
-> "We sent 100 GSM8K questions ten times to one model". Body still 11.97 pages; pages 3-12 unchanged.

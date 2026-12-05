# Abstract DRAFT v6 (S, 2026-11-24 ~16:00, bundle B1: heat causal on both chips, the cause sentence after M9-S174, warm-up, the bounded alternatives; ONE sentence picked tonight from P1 / P2 / P3; for Gagan and Shubham, not agreed yet; v5 kept below; `latex/paper.tex` unchanged until agreed)

**Title, option A:** **Same Prompt, Different Answer: Silent Run-to-Run Variation of LLMs on Phone NPUs**
**Title, option B:** Same Prompt, Different Answer, Hotter Chip: Silent Run-to-Run Variation of LLMs on Phone NPUs
**Title: Shubham decides.** v5 recommended A because heat was shown on one chip only. That reason is gone: heat is now causal on both chips
by registered tests (M9-S125 p = 0.005; M9-S167 p = 5 × 10⁻⁸), so B is now defensible. A is shorter; B names the trigger a reader can act on.

Agents built on small language models now run on phone NPUs and assume that greedy decoding repeats itself. On three Qualcomm
Hexagon generations (Snapdragon 8 Gen 2, 8 Gen 3, 8 Elite) it does not, and nothing reports an error. The variation is not one
runtime's bug: llama.cpp's Hexagon backend varies at its default settings, on both a pinned and a current master build; Qualcomm's
own Genie varies mostly when the chip is hot; and Google's LiteRT varies when two processes share the NPU. The CPU and GPU of every
device repeat exactly, and so do the Apple Neural Engine at maximum load and Intel's Meteor Lake NPU at a median 101 °C. It changes
conclusions: in llama.cpp on the 8 Elite, identical GSM8K runs score between 13 % and 63 %, and a single pass orders two
configurations 10 points apart the wrong way 37 % of the time. Averaged metrics hide it: perplexity agrees within 0.01 % across runs
whose per-chunk values differ. The changed answers are not random: they are a few alternatives that recur across days, several of
them shared with the other chip. Heat causes the variation on both chips in randomised hot and cool blocks (p = 0.005 and p = 5 ×
10⁻⁸), and a fresh session on a cool chip repeats itself for about its first 20 calls, so short tests miss it. We trace llama.cpp's
variation to a timing race at the cross-thread hand-offs of the HMX matrix unit's chunk loop: a short wait at the output hand-off
removes it in short sessions on both chips, but heat erodes the margin the wait buys, and a two-term law in chip temperature and wait, with constants fitted per chip,
predicts which calls change on data it was not fitted on, on both chips. [P1, chosen 24 Nov ~20:00 by the registered rule: M9-S175 holds, G's M9-S172 holds forward; the 8 Elite fresh-session twin still running] Running HMX matrix multiplies on
one thread removes it on all three chips at a 6–10 % cost, also under CPU load, long prompts and a second NPU process, and a
monitoring agent then repeats every decision (0 of 3,560 ticks). We release the stress protocol and a one-command phone checker.

**The one sentence still open (picked tonight, ~21:30, by registered results; the rule is fixed now, before the results):**
| if | then use | words |
|---|---|---|
| M9-S175 "holds" (SM8650, ~21:00) **and** G's M9-S172 "holds forward" on the SM8750 (~18:00) | **P1** "a two-term law in chip temperature and wait, with constants fitted per chip, predicts which calls change in sessions it was not fitted on, on both chips" | 351 |
| M9-S175 "holds", the SM8750 does not (its M9-S172 "fails" or "partly", or M9-S176 "fails") | **P2** "on the 8 Gen 3, a two-term law in chip temperature and wait predicts which calls change in a session it was not fitted on" | 349 |
| M9-S175 "fails" or "partly" | **P3**: nothing added; the sentence ends at "the margin the wait buys" (M9-S172's within-session forward test stays in §4.7) | 324 |
| M9-S175's S1 is "not repeatable" | also drop the sentence "The changed answers are not random: …" (it is post hoc until S1) | −23 |

**What changed from v5, and why:**
- **Heat (#6):** "Heat raises the variation … 8 Gen 3 two randomised runs agree in direction (p = 0.04 and 0.12)" → "Heat causes the
  variation on both chips … (p = 0.005 and p = 5 × 10⁻⁸)": M9-S167 (registered, powered, 80 blocks: hot 464 / 478 vs cool 423 / 480).
- **Cause (#1):** "a race in the multi-threaded hand-offs around the HMX matrix unit" → "a timing race at the cross-thread hand-offs of
  the HMX matrix unit's chunk loop: a short wait at the output hand-off removes it in short sessions on both chips, but heat erodes the
  margin the wait buys". Sources: M9-S165 / S166 (output wait 0 / 0 on both chips, 100 calls per arm), M9-S172 (margin law, registered,
  v75), W100 leaks over 300 warm calls (M9-S172 26–32 of 298 changed on v75; M9-44 and G's M9-S172 on v79). No instruction is named:
  the one documented candidate, `dmsyncht`, could not be tested (M9-S174, the server aborts on both chips). "removes it in short sessions"
  is deliberate: over long warm sessions the wait alone leaks.
- **Warm-up (new):** "a fresh session on a cool chip repeats itself for about its first 20 calls, so short tests miss it":
  `rawdata_review_2026-11-23.md` §1 (post hoc, 11 arms on both chips, 7 at the default: 75–100 % of the first 20 calls give the race-free answer) and
  M9-S167's registered secondary (first 4 calls of a block: hot 152 / 158 vs cool 103 / 160, p = 8 × 10⁻¹⁴).
- **Bounded alternatives (#4, new):** `rawdata_review_2026-11-24.md` §1 (post hoc: 379 changed answers on the 8 Gen 3 are 42 distinct,
  the top alternative recurs in 7–11 runs; 16 of the 42 also occur on the 8 Elite). Registered tonight by M9-S175 S1.
- **Cut to make room:** "the model's numbers change on 90–94 of 100 agent prompts" (stays in §4), the 8 Gen 3 leaderboard clause
  (6–32 % at 1–2 points; stays in §6), "seeded sampling" from the fix's list (stays in §5.3).
- **Not in the abstract, on purpose:** the post hoc AUC 0.918 (until M9-S175 gives a registered AUC); the size law (failed forward,
  M9-S168 / S169); detection (partial, M9-S162 / S170); the latency and size-shrink findings (mechanism hints, §5).
- **Unchanged:** cross-runtime sentence, conclusions sentence (8 Elite part), perplexity, the fix and the agent.
- **Length:** 351 / 349 / 324 words (P1 / P2 / P3), against 316 in v5. MobiSys registration asks for ≥ 100 and
  no placeholders; if a limit applies, cut "Averaged metrics hide it: …" first (−17, it stays in §4).

**Numbers and sources (v6, new or changed rows):**
| claim | source |
|---|---|
| heat causes it on both chips, p = 0.005 and 5 × 10⁻⁸ | M9-S125 (v79: H 151 / 178, C 132 / 180); M9-S167 (v75: H 464 / 478, C 423 / 480), both registered |
| a fresh cool session repeats for ~20 calls | `rawdata_review_2026-11-23.md` §1 (post hoc); M9-S167 secondary (registered) |
| a few alternatives recurring across days, several shared with the other chip | `rawdata_review_2026-11-24.md` §1 (post hoc); M9-S175 S1 (registered, tonight) |
| timing race at the hand-offs of the chunk loop | M9-S165 / S166 (placement), M9-S171 / S173 (refutations), M9-S172 (margin), §5.5 rows 11–14 |
| wait removes it in short sessions; heat erodes the margin | M9-S165 / S166 (0 / 0, both chips); M9-S172 (holds forward, v75); 300-call leak M9-S172, M9-44 |
| P1 / P2 law in temperature and wait | M9-S175 (v75, fresh session), M9-S172 v79 (G), M9-S176 (v75 law on v79) |

# Abstract DRAFT v5 (S, 2026-11-23 evening: weaknesses #4 "so what", #2 "just a llama.cpp bug", #6 heat statistics; for Gagan and Shubham, not agreed yet; v4.1 kept below; `latex/paper.tex` unchanged until agreed)

**Title, option A (recommended):** **Same Prompt, Different Answer: Silent Run-to-Run Variation of LLMs on Phone NPUs**
**Title, option B (v4.1, keeps heat):** Same Prompt, Different Answer, Hotter Chip: Silent Run-to-Run Variation of LLMs on Phone NPUs
(Why A: heat is shown at p < 0.05 on one chip and replicated only in direction on the other, so it should not lead the title; the
abstract still reports it.)

Agents built on small language models now run on phone NPUs and assume that greedy decoding repeats itself. On three Qualcomm
Hexagon generations (Snapdragon 8 Gen 2, 8 Gen 3, 8 Elite) it does not, and nothing reports an error. The variation is not one
runtime's bug: llama.cpp's Hexagon backend varies at its default settings, on both a pinned and a current master build; Qualcomm's
own Genie varies mostly when the chip is hot; and Google's LiteRT varies when two processes share the NPU. The CPU and GPU of every
device repeat exactly, and so do the Apple Neural Engine at maximum load and Intel's Meteor Lake NPU at a median 101 °C. It changes
conclusions: in llama.cpp on the 8 Elite, the model's numbers change on 90–94 of 100 agent prompts, identical GSM8K runs score
between 13 % and 63 %, and a single pass orders two configurations 10 points apart the wrong way 37 % of the time; on the 8 Gen 3,
gaps of 1–2 points, the usual size of a leaderboard gap, come out reversed in 6–32 % of comparisons. Averaged metrics hide it:
perplexity agrees within 0.01 % across runs whose per-chunk values differ. Heat raises the variation in randomised hot and cool
blocks on the 8 Elite (85 % vs 73 % of calls, p = 0.005); on the 8 Gen 3 two randomised runs agree in direction (p = 0.04 and
0.12), and a cool chip varies too. We trace llama.cpp's variation to a race in the multi-threaded hand-offs around the HMX matrix
unit: running HMX matrix multiplies on one thread removes it on all three chips at a 6–10 % cost, the fix holds under CPU load,
seeded sampling, long prompts and a second NPU process, and a monitoring agent then repeats every decision (0 of 3,560 ticks). We
release the stress protocol and a one-command phone checker.

**What changed from v4.1, and why:**
- **#6 heat:** "heat raises the variation on both chips (… 8 Gen 3 p = 0.04)" → 8 Elite p = 0.005 stated as before; 8 Gen 3 "two
  randomised runs agree in direction (p = 0.04 and 0.12)", because the registered replication M9-S150 read "no heat effect"
  (H 164 / 178, C 158 / 180, p = 0.116). The pooled test (MH OR 1.86, p = 0.0003) is post hoc, so it stays out of the abstract and
  goes in the body labelled post hoc. Title option A drops "Hotter Chip".
- **#4 so what:** added the leaderboard-flip numbers (`reports/nd/leaderboard_flips_2026-11-23.md`, post hoc on existing passes,
  verified by a Monte Carlo re-derivation 0.366 vs 0.3667): 8 Elite default, 10-point gap reversed 37 % of single passes; 8 Gen 3,
  1–2-point gaps reversed 6–32 %. The 17–18 reply-text count was dropped to make room (it stays in §4).
- **#2 not just llama.cpp:** the cross-runtime sentence moved up front as "not one runtime's bug"; "on both a pinned and a current
  master build" added (M9-S59, master a49db739f of 17 Nov, SM8750: "persists on the newest master"). **Before 27 Nov the wording
  says only what M9-S59 tested;** the 11.42 re-check (~1 Dec) is after registration, so if it disagrees the full paper changes.
- **Dropped:** the margin-based-law sentence (weakness #7: the per-token law failed both forward tests, M9-S139 / S140; the ranking
  result M9-S122 stays in §4.7). Restore it if you want it; it costs ~35 words.
- **Pending:** the cause sentence ("a race in the multi-threaded hand-offs around the HMX matrix unit") is updated after M9-S165 /
  S166 (tomorrow morning): if one hand-off reads, it becomes "at the hand-off between …".
316 words (MobiSys registration: ≥ 100, no placeholders).

**Numbers and sources (v5, new or changed rows):**
| claim | source |
|---|---|
| reversed 37 % at 10 points (8 Elite default); 6–32 % at 1–2 points (8 Gen 3) | `leaderboard_flips_2026-11-23.md` (M9-41, M9-36, m8b passes; post hoc) |
| current master build also varies | M9-S59 (#46, SM8750, a49db739f, 17 Nov): default 18 and 19 of 20 prompts varying in its two passes |
| 8 Gen 3 two randomised runs, p = 0.04 and 0.12 | M9-S130 (160 / 178 vs 147 / 177, p = 0.042); M9-S150 (164 / 178 vs 158 / 180, p = 0.116) |
| 8 Elite randomised, p = 0.005 | M9-S125 (151 / 178 vs 132 / 180) |

# Abstract DRAFT v4.1 (S, 2026-11-22 16:5x: heat sentence now both chips, M9-S130 "heat causes it" on the 8 Gen 3, re-derived from raw rows; v4 (S, 2026-11-22 evening; v3 with its three [CHECK]s resolved by M9-S119–S129 and ST-1a2; for Gagan and Shubham, not agreed yet; v3 kept below)

**Same Prompt, Different Answer, Hotter Chip: Silent Run-to-Run Variation of LLMs on Phone NPUs**

Agents built on small language models now run on phone NPUs and assume that greedy decoding repeats itself. On three Qualcomm
Hexagon generations (Snapdragon 8 Gen 2, 8 Gen 3, 8 Elite) it does not, and nothing reports an error. Three runtimes on the
Qualcomm NPU change answers: llama.cpp's Hexagon backend at its default settings, Qualcomm's own Genie mostly when the chip is
hot, and Google's LiteRT when two processes share the NPU. In llama.cpp on the 8 Elite, the model's numbers change on 90–94 of
100 agent prompts and the reply text on 17–18; identical GSM8K runs score between 13 % and 63 %, and long prompts decay into
garbage tokens that arrive in bursts. The CPU and GPU of every device repeat exactly, and so do the Apple Neural Engine at
maximum load and Intel's Meteor Lake NPU at a median 101 °C. In randomised hot and cool blocks, heat raises the variation on
both chips tested (8 Elite 85 % vs 73 % of calls, p = 0.005; 8 Gen 3 90 % vs 83 %, p = 0.04), but a cool chip varies too;
averaged metrics hide it, with perplexity agreeing
within 0.01 % across runs whose per-chunk values differ. We trace llama.cpp's variation to a race in multi-threaded work around
the HMX matrix unit: running HMX matrix multiplies on one thread removes it on all three chips at a 6–10 % cost, the fixes hold
under CPU load, seeded sampling, long prompts and a second NPU process, and a monitoring agent then repeats every decision
(0 of 3,560 ticks). A margin-based law, tested on prompts it had not seen, ranks settings correctly and flags the replies likely
to change where garbage runs do not dominate. We release the stress protocol and a one-command phone checker.

**What changed from v3, and why:** Genie "mostly when hot" (M9-S121: 10 / 300 back to back, 2 / 300 held below 80 °C); LiteRT
"when two processes share the NPU" (M9-S119 registered reading: one process 0 / 598 hot and 0 / 598 cool, two processes 65 and
49 / 598); Apple "at maximum load" (ST-1a2, 0 / 5,972; no temperature on macOS); heat "raises" with the randomised numbers
(M9-S125, 8 Elite only until M9-S130); "restarting the server does not help" dropped (it does not lower the rate, M9-S84, but it
breaks garbage bursts, M9-S129: 0.255 → 0.030); fixes "hold … a second NPU process" (M9-S124: two servers with the 3-thread fix,
0 / 600, 8 Elite) and "long prompts" (M9-S53, M9-S127); the prediction sentence from the forward test (M9-S122 P4 both chips,
P5 3 / 4 arms; M9-S126 flag works on the 8 Gen 3, fails on the 8 Elite's default). 300 words in v4.1 (MobiSys: ≥ 100, no placeholders).
**Still to check before 27 Nov:** M9-S132's one-process arm (LiteRT on the 8 Elite), M9-S123 (phones, 30 Nov: if MediaTek or Tensor vary, the "only
Qualcomm" framing changes).

**Numbers and sources (v4, new or changed rows):**
| claim | source |
|---|---|
| Genie mostly when hot | M9-S121 (v79: B 10 / 300 all above 90 °C; C 2 / 300); ST-1 / ST-2 88 of 89 above 85 °C |
| LiteRT when two processes share the NPU | M9-S119 (v75), M9-S117 (both chips, two processes); M9-S120b (also on plain GSM8K prompts); [PENDING M9-S132 v79] |
| Apple Neural Engine at maximum load | ST-1a (2,100), ST-1a2 (5,972; all cores + Metal server) |
| heat raises it, randomised | M9-S125 (v79: H 151 / 178, C 132 / 180, p = 0.005); M9-S130 (v75: H 160 / 178, C 147 / 177, p = 0.042; 3 calls lost to a power cut, same p without the blocks after it) |
| fixes hold with a second NPU process | M9-S124 (v79 F2 0 odd, 2 × 300; v75 no valid reading) |
| fixes hold on long prompts | M9-S53 (6 models to 2,500 tokens, 3 threads, v79), M9-S57 (v75, 1 thread), M9-S127 (two more models under stress, v79) |
| law ranks settings, flags replies where garbage does not dominate | M9-S122 (P4 pass both chips; P5 3 / 4), M9-S126 (v75 42 % / 91 %; v79 25 % / 35 %, fails) |

# Abstract DRAFT v3 (S, 2026-11-22; from v2.1 with the corrections of `reports/nd/full_review_2026-11-22.md`; for Gagan and Shubham, not agreed yet; v2.1 and v0 kept below)

**Same Prompt, Different Answer, Hotter Chip: Silent Run-to-Run Variation of LLMs on Phone NPUs**

Agents built on small language models now run on phone NPUs and assume that greedy decoding repeats itself. On three Qualcomm
Hexagon generations (Snapdragon 8 Gen 2, 8 Gen 3, 8 Elite) it does not, and nothing reports an error. Three runtimes on the
Qualcomm NPU change answers under stress: llama.cpp's Hexagon backend at its default settings, Qualcomm's own Genie, and Google's
LiteRT. In llama.cpp on the 8 Elite, the model's numbers change on 90–94 of 100 agent prompts and the reply text on 17–18;
identical GSM8K runs score between 13 % and 63 %, and long prompts decay into garbage tokens that arrive in bursts. The CPU and GPU
of every device repeat exactly, and so do the Apple Neural Engine and Intel's Meteor Lake NPU (Intel's also at a median
101 °C) [CHECK: Apple hot after ST-1a2]. Heat amplifies
the variation (odds double every 13 °C on the 8 Elite) but does not start it, and restarting the server does not help; averaged
metrics hide it, with perplexity agreeing within 0.01 % across runs whose per-chunk values differ. We trace llama.cpp's
variation to a race in multi-threaded work around the HMX matrix unit: running HMX matrix multiplies on one thread removes it
on all three chips at a 6–10 % cost, and a monitoring agent then repeats every decision (0 of 3,560 ticks), also under CPU load
and seeded sampling. A fitted law predicts which settings and which replies change [CHECK after M9-S122]. We release the stress
protocol and a one-command phone checker.

**What changed from v2.1, and why (each verified, `full_review_2026-11-22.md` §2):** chip named for the 90–94 / GSM8K / garbage
numbers (all SM8750); "the trigger is heat" → "heat amplifies it but does not start it" (the stock default varies on a cool chip;
LiteRT's variation does not follow heat); "every non-Qualcomm path" → "the CPU and GPU of every device, and the Apple and Intel
NPUs" (the boards' CPU / GPU are Qualcomm's); perplexity "identical to four decimals" → "within 0.01 %"; LiteRT added on the
Qualcomm side (M9-S117, both chips); Intel "including when hot" (ST-1i3 arm H, median 101 °C, 0 / 300); "no fix covers two
requests" moved to the paper body until M9-S124 (it rests on one chip). **Placeholders before 27 Nov:** M9-S119 / M9-S124 (if
concurrency is the shared trigger, say "under concurrent load"), M9-S122 (the prediction sentence), ST-1a2 (Apple hot).

**Numbers and sources (v3):**
| claim | source |
|---|---|
| three runtimes on the Qualcomm NPU vary under stress | llama.cpp ST-1 (all chips), Genie ST-1 / ST-2 (v79), LiteRT M9-S117 (v75, v79) |
| 90–94 of 100 prompts (record), 17–18 (text), 8 Elite | M9-S76; text recount `audit_2026-11-21.md` §1 |
| GSM8K 13–63 %, 8 Elite | M9-41 |
| garbage in bursts, 8 Elite | M9-25, ST-1; P(next garbage \| garbage) 0.74–0.89 (`prediction_formulas_v2_2026-11-22.md` §3) |
| CPU / GPU / Metal / LiteRT CPU repeat | ST-1, M9-S70 / S107, M9-S66 |
| Apple Neural Engine repeats | ST-1a (2,100 calls); ST-1a2 pending |
| Intel NPU repeats, also hot | ST-1i (1,800), ST-1i2 (900), ST-1i3 H (300 at median 101 °C) |
| heat amplifies, does not start; restarts do not help | M9-S103 (×2 per 13 °C; 0.23–0.27 odd at 35–38 °C), M9-5, M9-S84 |
| perplexity within 0.01 % | M9-S108 (five models v79; SM8650; phone), M9-S112 |
| HMX on one thread, 6–10 %, three chips | M9-S85 (1.06×), M9-S90 (1.06×), M9-S96 (1.10×) |
| agent 0 / 3,560; CPU load; seeded sampling | M9-S93 / S95; M9-49, M9-S87, M9-S109; M9-S100, M9-S113 |

---

# Abstract DRAFT v2.1 (S, 2026-11-21; v2 corrected by the audit: "answers" vs numbers, fix cost by prompt length; proposal for Gagan and Shubham; not agreed yet; v0 kept below)

**Same Prompt, Different Answer, Hotter Chip: Silent Run-to-Run Variation of LLMs on Phone NPUs**

Small language models now run on phone NPUs, and agents built on them assume that greedy decoding at temperature 0 repeats
itself. We test this on three Qualcomm Hexagon generations (Snapdragon 8 Gen 2, 8 Gen 3, 8 Elite) under stress: long prompts,
long sessions, sustained load. It does not hold, and nothing reports an error. In llama.cpp's Hexagon backend at default
settings, the model's numbers change on 90–94 of 100 agent prompts and the reply text on 17–18 of them; the longer the
answer, the more it changes: identical GSM8K runs score between 13 % and 63 %, and long prompts turn into garbage tokens. Qualcomm's own runtime, Genie, also changes answers once the chip passes about 85 °C. Every
non-Qualcomm path we tested repeats exactly: the boards' CPU and GPU, Apple's GPU and Neural Engine, Google's LiteRT on CPU,
and Intel's Meteor Lake NPU. The trigger is heat, not session age: restarting the server does not help, a fresh session on
a hot chip varies as much as an old one, and cooling pauses cut the variation by two thirds to all of it. Averaged metrics
hide it: perplexity is identical to four decimals across runs whose per-chunk values differ. We trace llama.cpp's variation
to a race in the threaded hand-off around the HMX matrix unit. Fewer threads remove it; the cheapest variant, HMX matrix
multiplies on one thread, costs 6–10 % on short prompts on all three chips (about 20 % on 2,500-token prompts on a cool chip,
about nothing once it is hot). With these fixes a full monitoring agent repeats every decision
(0 of 3,560 ticks), also under CPU load and with seeded sampling; no fix covers two requests served at once. We release the
stress protocol and tools.

**Numbers and sources (v2):**
| claim | source |
|---|---|
| 90–94 of 100 prompts (record: token + log-probability); 17–18 by reply text | M9-S76; text recount `audit_2026-11-21.md` §1 |
| GSM8K 13–63 % | M9-41 |
| garbage on long prompts | M9-25, ST-1 |
| Genie above ~85 °C | ST-1 G3, ST-2 G4 / G5; temperature split post hoc (`review_2026-11-21.md` B) |
| non-Qualcomm paths repeat | ST-1 (CPU, GPU), M9-S70 / S107 / G7 (Metal), M9-52 (ANE, LLM-shaped graphs), M9-S66 (LiteRT CPU), ST-1i (Intel NPU, 1,800 calls) |
| restarts do not help; fresh hot session | M9-S84, M9-S103 (registered); position split post hoc (`review_2026-11-21.md` A) |
| cooling ⅔ to all | M9-S103 (stock v79, −65 %), M9-S84 (v75, 75 µs build, 0 / 600), M9-S86 |
| perplexity identical, chunks differ | M9-S108 (SM8650 Phi-3.5, phone 1B) |
| HMX on one thread 6–10 % (short prompts); ~20 % cool / ~0 % hot on 2,500 tokens | M9-S85 (v75 1.06×), M9-S90 (v79 1.06×), M9-S96 (v73 1.10×), M9-S99 (300 calls ~2 %); ST-1 by temperature band (`audit_2026-11-21.md` §4) |
| agent 0 of 3,560 | M9-S93 (v75, 1 thread), M9-S95 (v79, 3 threads) |
| CPU load, seeded sampling | M9-49, M9-S87; M9-S100 |
| two requests at once | M9-S101g (v79); M9-S106 (v75) running |

**What changed from v0, and why:** "chip temperature does not decide it" is withdrawn (true for safe thread counts, M9-5;
false at the default, M9-S84 / S86 / S103); "the CPU is not a safe reference" is withdrawn (F12 was the template date, now
pinned; cited to Sanz-Guerrero et al.); "two Snapdragon generations" → three; Genie and Intel's NPU added; the agent result
now reports the fixed agent (0 / 3,560) alongside the default (top cause changed on 4 / 3,560 ticks on v75, 0 on v79).

**Open before it is final:** Gagan's agreement; the M9-S106 reading (two requests on v75); whether "about 85 °C" for Genie
survives the Genie 3B export on v79 (model size not separated); the heat wording if a reviewer asks for independent heating
(we observe temperature; we do not set it).

---

# Abstract (DRAFT v0, 2026-11-13, for advisor review; every number traces to `reports/nd/`)

**Same Prompt, Different Answer: Run-to-Run Nondeterminism of LLMs on a Mobile NPU, and How Far It Reaches an Agent's
Decisions**

Small language models now run on the neural processing units (NPUs) of phones. Practitioners assume that greedy decoding at
temperature 0 is repeatable. On two generations of Qualcomm Hexagon NPUs (Snapdragon 8 Gen 3 and 8 Elite), running
llama.cpp's Hexagon backend one request at a time, it is not.

- **How often:** for Llama 3.2 3B, 18% of repeated calls with an identical prompt return a different answer.
- **Benchmarks:** GSM8K accuracy moves between 69% and 73% across identical runs. Telling apart a one-point difference
  needs about 15 runs per configuration.
- **Not precision:** with the same weights and number formats, restricting the NPU to one hardware thread makes every call
  bit-identical. On the newer chip two threads suffice, at 1.28× the latency, for two models and for all 100 agent prompts
  tested. Chip temperature does not decide it: two threads stay bit-identical on a hot chip. The variation comes from how the
  backend shares work on the matrix unit (HMX) between threads. Which operation carries it differs between chip
  generations: fused attention on one, matrix multiplication on the other.
- **Not removed by upstream fixes:** it persists after a llama.cpp change that targeted one of its sources.
- **The CPU is not a safe reference:** its answers are fixed within a boot but can change after a reboot.
- **Agent decisions:** inside a multi-agent industrial monitoring agent on synthetic plant data, the variation changed
  the reported top cause on 7 of 3,559 ticks and right-versus-wrong never. A rule that lets only the deterministic layers
  decide was immune.

We release the measurement tools and give practical advice for benchmarking and deploying LLMs on mobile NPUs.

---
**Word count:** about 250 (MobiSys asks for at least 100 at registration).

**Numbers and sources:**
| number | source |
|---|---|
| 18% | m1 |
| 69–73% and about 15 runs | m8b, m10 (post hoc) |
| one thread / two threads, 1.26× | m9 SM8650 and SM8750 |
| HMX operation by chip | m9 |
| upstream change | m3, and llama.cpp #26759 / #27042 |
| CPU per boot | m1, m4 |
| 7 of 3,559 | m6 |

**To check before it is final:**
- the chip names: "8 Elite" for SM8750, "8 Gen 3" for SM8650;
- whether the Qwen3 replication (M9-2, running) holds, so the claim covers two models;
- that the prior kernel-level report (#26759) is cited in the introduction, so the novelty claim matches what was found
  first by others.

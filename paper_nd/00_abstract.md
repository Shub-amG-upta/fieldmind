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

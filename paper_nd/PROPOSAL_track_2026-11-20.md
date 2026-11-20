# Proposal: the paper's main track (G, 20 Nov 2026, for Shubham, Prof. Shukla and the TA)

Status: **proposal, not decided.** Needs Shubham's agreement (and ideally Prof. Shukla's) before any draft changes.

## Thesis (one sentence)
On phone NPUs, an LLM's answer depends on hidden device state — thread timing and the chip's heat — which short, cool
lab tests under-report; it silently corrupts accuracy benchmarks and agent decisions, and a fix costing 6–10 % removes it
on three chip generations.

This keeps the TA's core ("NPU inference is not reliably repeatable under stress, across runtimes"; 19 Nov 12:08) and makes
**heat** the clearest, measured form of "stress".

## Sections and the data behind each

| # | section | data we have | still needed |
|---|---|---|---|
| 1 | The problem: same prompt, different answer on phone NPUs | default varies on 90–94 / 100 agent prompts by token record, 17–18 by reply text (M9-S76; S audit 21 Nov); ~10 models (M9-S46); v73 / v75 / v79 (M9-S96, ST-1); MMLU, GSM8K | – |
| 2 | **Stress makes it worse (idea 1: heat)** | M9-S86 (100 µs build): odd calls by °C at pass start, < 75 °C 0 / 864, > 85 °C 89 / 480; cooling pauses 0 / 596; the "fragile" delay fixes (M9-S78, M9-S82) clean only in the cooler pass; long prompts / long sessions (ST-1) | **two short heat tests** (below); the same dose-response at the plain default (post hoc on ST-1 / M9-S97 temperatures) |
| 3 | Across runtimes | llama.cpp NPU varies almost always; Genie rarely, long prompts only on v79 (M9-48), 0 on v75 (M9-S52); CPU, GPU, LiteRT CPU, Mac Metal repeatable | Genie under heat / long sessions (ST-1 8.2–8.3) |
| 4 | What it costs | GSM8K 13–63 % at the default vs 72 % every pass with the fix (M9-41); MMLU repeatable with the fix (#62); agent decision changes (m6; M9-S93 / M9-S95 running) | a CPU baseline for the same GSM8K questions (~1 h) |
| 5 | **The fix (idea 4): HMX phase on one HVX thread** | v75 1.06× (S's M9-S85), v79 1.06× (M9-S90), v73 1.10× (M9-S96); holds on 300 long-prompt calls (ST-1 C arms, v79 and v73); the thread fix holds to 108 °C (M9-49) | 300-call agent-prompt arms (S's M9-S92 on v75; v79 twin) |
| 6 | Limits | closed vendor runtime; one board per chip; exact line not found (M9-S88 vs M9-S90 puzzle on v79) | – |

**One paper, not two:** a heat-only paper would rest on one runtime's race and look thin; inside this paper it is the
strongest evidence that the problem matters in real use. Splitting overlapping runs over two submissions also risks a
duplicate-publication flag. A deeper standalone heat study (controlled heating, more runtimes) can follow after MobiSys,
only with new data.

## Novelty check (G's searches, 19–20 Nov; not exhaustive — please re-check on Google Scholar)

**Already published (cite, do not claim):**
- Date in the chat template changes answers: Sanz-Guerrero et al., "Dating the Model", AACL 2026 (arXiv 2609.36931). Our
  date finding (3.1) is a replication on device, not a contribution.
- Same model, different outputs across devices: Cidon et al., MLSys 2021 (arXiv 2010.09028); "Mind the Gap", 2025
  (arXiv 2511.11601).
- Phones slow down when hot: arXiv 2603.23640 (sustained load; speed only).
- llama.cpp vs Genie speed / energy and thread counts on phone NPUs: Cai et al., "Is Your NPU Ready for LLMs?",
  **SIGMETRICS 2027** (arXiv 2607.05475) — the closest paper; speed and energy only. We must position against it.
- Silent data corruption on defective CPUs depends on frequency / voltage / temperature: Hochschild et al., HotOS 2021;
  Meta, arXiv 2203.08989. Different: defective hardware; ours is healthy chips with a software race.
- GPU LLM nondeterminism (batch size, reduction order): Thinking Machines 2025; Hawkeye (arXiv 2603.20421); LLM-42
  (arXiv 2601.17768). None involves temperature; Thinking Machines argues the forward pass is run-to-run deterministic,
  which our NPU data contradicts (a hook).

**Not found anywhere:** a measurement showing that a phone's heat changes an LLM's (or any DNN's) **output** on healthy
hardware; a mobile-NPU determinism fix; "NPU accuracy loss" separated into quantization vs a run-to-run race; on-device
agent decision divergence at temperature 0 (a 2026 replay paper, arXiv 2606.08275, says local single-stream models replay
exactly — our data contradicts it on NPUs).

## Runs this needs (no new builds; ~4–6 h of board time)
1. **Heat without session age:** pre-heat the SM8750 to ~85 °C with a CPU load (as M9-49), then a fresh server: do odd
   calls appear from the first calls?
2. **Pauses without cooling:** M9-S86's P condition with a CPU load holding the chip hot during the pauses: does the race
   persist? (separates heat from rest; M9-S86's registered reading was 3, "both help")
3. **GSM8K CPU baseline** on the same 100 questions (accuracy-corruption claim).
4. Genie hot / long (ST-1 8.2–8.3, partly queued).
Each registered before any run.

## Risks
- "Mostly one runtime's bug" (Genie varies rarely). - No root cause line. - Heat vs idle not yet separated. - Two weeks
of writing for 90+ runs: the story must stay on the thesis sentence. - Positioning against the SIGMETRICS 2027 paper.

## Odds (G's judgement, not statistics)
MobiSys main track ~30–40 % if well written (was ~20–30 % before heat + the cheap fix + three chips); a good-fit workshop
~80–85 %. Tests 1–3 and Genie under heat would push the main-track estimate up; a similar paper appearing, or tests 1–2
pointing to idle time rather than heat, would pull it down.

## Update 20 Nov 22:30 (G): a new headline result — "the NPU accuracy cost is partly a race" (Gagan: "yes please")

**Literature found today.** Cai et al. (SIGMETRICS 2027, arXiv 2607.05475; the closest paper) measured llama.cpp NPU perplexity on
v75 / v79 phones: **> 1000 for Phi-3.5-mini and Qwen2.5-7B** ("numerical failures in llama.cpp's Hexagon execution path",
attributed to an out-of-bounds DMA read) and **+10 to +42 % for the NPU over the CPU** otherwise, read as the NPU's accuracy cost.
They never repeat an input or vary HVX threads. Our race plants NaN in the prompt pass, which perplexity runs in full. If the fix
pulls their failing cells back to normal, a **published NPU accuracy cost is partly a software race**, not quantization. Still
nothing found on heat changing outputs on real hardware (ThermalGuardian, arXiv 2509.15815, simulates GPU temperature) or on
mobile-NPU determinism (GPU work only, e.g. arXiv 2609.25624). MobiSys 2026 took NPU LLM papers (ShadowNPU, KVSwap, Agent-X), all
on speed / power.

**Run:** M9-S108 (registered 22:2x): `llama-perplexity`, wikitext-2, NPU default vs thread fix vs CPU, D_a F_a C F_b D_b; SM8750 3B + 1B
(after M9-S105), phone 1B. **Asked of S:** the SM8650 cell, **including Phi-3.5-mini** (Cai et al.'s > 1000 model; it maps at
`-c 512`?), and Qwen2.5-7B if memory allows.

**Ideas ranked (G's judgement, not statistics; MobiSys accepts about one paper in five):**

| idea | extra work | odds alone | where |
|---|---|---|---|
| 1. NPU accuracy cost partly a race (perplexity D / F / C; Phi-3.5 cell) | 4–6 h board | not alone (~20 %) | **this paper, headline** |
| 2. This track as is (race, heat, cheap fix, 3 chips, agent / benchmark damage) | runs in progress | 30–35 % | this paper |
| 3. 2 + 1 + a bug the llama.cpp developers confirm (posting needs Shubham's yes, rule 9) | idea 1 + an upstream report | **~40–45 %** | this paper |
| 4. Heat-only paper | controlled heating, more runtimes | 10–15 % | later, separate, new data only |
| 5. Determinism-aware scheduling runtime for on-device agents (FieldMind: cap only the reading pass, only when hot; fingerprint and re-run only differing calls) | weeks | 5–10 % by 4 Dec; 25–35 % later | **separate paper after MobiSys** (MobiCom / SenSys 2027) |
| 6. Stress-testing method for NPU engines (repeat under heat, threads, long prompts, parallel slots, cache) | packaging | ~20 % | this paper's method section |

**Recommendation:** one MobiSys paper (this track, idea 1 as the headline: problem → why benchmarks miss it (accuracy cost, heat, short
cool tests) → across runtimes / chips → the 6 % fix); idea 5 as the second paper with its own data. **Risks for idea 1:** Cai et al.'s
build is newer than ours and their DMA bug may be real and separate; perplexity averages many tokens, so a "no effect" reading is
possible (still useful: the race changes answers without moving average scores). A preprint would protect priority against a
follow-up by Cai et al., but posting needs Shubham's yes.

# The nondeterminism paper: where we are (2026-11-14, 12:45)

> **Update 14 Nov (new since 13 Nov 21:50), in short:**
> 1. **The thread relation is complete: four curves, all pre-registered, two passes each.**
>
>    | model, chip | bit-identical share by HVX thread count (pass A / pass B) | repeatable up to | registered reading |
>    |---|---|---|---|
>    | Llama 3B, SM8650 (v75) | 1: 100/100 · 2: 86/84 · 3: 46/33 · 4: 0/0 | 1 | threshold at 1 |
>    | Qwen3 1.7B, SM8650 | 1: 97\*/97\* · 2: 100/100 · 3: 100/100 · 4: 89/77 | 3 (post hoc) | none |
>    | Llama 3B, SM8750 (v79) | 1–3: 100/100 · 4: 96/100 · 5: 67/57 · 6: 0.5/0.0 | 3 (4 borderline) | graded (tau-b −0.81) |
>    | Qwen3 1.7B, SM8750 | 1–4: 100/100 · 5: 76/89 · 6: 12/6 | 4 | threshold at 4 |
>
>    - **Adding a thread never made answers more repeatable,** on any chip or model.
>    - **The safe count depends on chip and model:** higher on v79 than on v75, and one higher for Qwen3 than for Llama on
>      both chips.
>    - **On the SM8750, a deterministic setting is nearly free:** Qwen3 at 4 threads is as fast as the default (1.44 s
>      against 1.43 s); Llama at 3 threads costs 1.1×.
>    - Reports: `m9_threads_sm8750.md`, `m9_threads_qwen3_sm8750.md` (and the SM8650 pair below).
> 2. **Current llama.cpp still varies** (M9-14, `m9_master_sm8750.md`).
>    - **The build:** master `adde94c11` (11 Nov), 54 Hexagon commits after our pin, including rewrites of the matrix
>      multiply and the thread pool.
>    - **SM8750:** the default gives 5.7% / 1.7% bit-identical. 1 and 3 threads give 100%, 6 threads 10% / 6%.
>    - **SM8650:** the first master arm gives 0.0% at the default. The other 7 arms (M9-13) wait for that board.
>    - **So the effect is not tied to an old version.**
> 3. **Cause search: two candidates ruled out, one test queued.**
>    - **Ruled out, M9-9 (`m9_loop_sm8750.md`): the overlap of HVX threads and the HMX unit.** The variation is just as
>      present in HMX's synchronous loop as in its pipelined one. It goes away only when the matrix multiply leaves HMX.
>      The registered control read 94.5%, so the run's main points stay unread. Post hoc: the control's whole residual is
>      the cold-start effect (finding 4).
>    - **Ruled out, M9-16 (`m9_p1_sm8750.md`): plain missing memory ordering at the HVX↔HMX hand-offs.**
>      - Patch P1 puts a full `syncht` memory sync at 4 hand-off points. The binary has 29 → 58 `syncht` instructions.
>      - Still varies: 0.19% and 7.7%, against 0.38% unpatched. Speed is unchanged.
>    - **Queued, M9-17: the stage-by-stage test.** Three patched builds each force one multithreaded HVX stage to a
>      single thread (activation staging, weight dequantisation, output copy). 7 arms, with the pinned build as control.
>      - **Builds:** 1 of 3 done at 12:40.
>      - **Results:** about 16:00.
>      - **What it shows:** whether one HVX stage carries the variation, or whether it sits in the HMX unit or its
>        firmware.
> 4. **The cold-start effect, now seen on both chips.** The first one or two calls after a server start can differ from
>    all later calls, deterministically, and on the SM8750 the reply can differ too.
>    - **Rule since M9-16:** the primary measure sets aside 2 warm-up calls per server start.
>    - **Under test, M9-18:** 5 fresh sessions on the SM8750, to see how often it happens. Sessions 1–2 are done; session
>      1 had no outlier. It ends about 13:10.
> 5. **Energy: the on-board gauge fails, measured anyway on your instruction.**
>    - **Shubham's power probe (TA's fuel-gauge method) on the SM8750: FAIL.** Full load on 8 CPU cores moves the reading
>      by only +0.030 W. Idle noise is 0.024 W, and the battery is an emulated "Debug_Board".
>    - **Perfetto can't help:** the board has no `IPowerStats` service, so there are no power rails, and its battery
>      counters are the same gauge.
>    - **HUMAN DECISION (14 Nov): measure with the TA's method anyway.** Pre-registered in
>      `reports/nd/energy_fuelgauge_prereg.md` (`436a431`).
>      - **The arms:** NPU at 6 threads, CPU lane, NPU at 3 threads; 20 calls each.
>      - **The outputs:** energy per call, and the NPU/CPU and 3-vs-6-thread ratios.
>      - **The label:** every number is "fuel-gauge reading (failed validity probe)". A ratio counts only if both arms move
>        the gauge by ≥ 0.5 W and ≥ 5× its idle noise.
>    - **Timing:** runs after M9-18, about 13:15–13:55.
> 6. **Shubham's work on this Mac and the boards:**
>    - his SM8650 8-bit arm, redone in one session after a board reboot: 400/400;
>    - the reading test on TEP: all 5 arms done, not scored;
>    - the reading test on Cranfield: running, on its last model at 12:40;
>    - his power probe: done on the SM8750 (FAIL, above).
>
> \* Only one call: the first call after each server start (the cold-start effect).

> **Update 13 Nov evening (new since 11:30), in short:**
> 1. **The thread count is a relation, not just a switch.** Repeatability never improved when a thread was added, on any
>    chip or model tested, but where it starts to fall depends on the chip *and* the model:
>
>    | bit-identical share (pass A / pass B) | 1 thread | 2 | 3 | 4 | 5 | 6 | report |
>    |---|---|---|---|---|---|---|---|
>    | Llama 3B, SM8650 (v75) | 100 / 100 | 86 / 84 | 46 / 33 | 0 / 0 | – | – | `m9_threads_sm8650.md` |
>    | Qwen3 1.7B, SM8650 | 97\* / 97\* | 100 / 100 | 100 / 100 | 89 / 77 | – | – | `m9_threads_qwen3_sm8650.md` |
>    | Llama 3B, SM8750 (v79) | 100 / – | 100 / – | 100 / – | 96 / – | 67 / – | 0.5 / – | pass B pending (board with Shubham) |
>
>    \* Only one call: the first call after each server start (finding 2).
>    - **Pre-registered readings:** Llama on the SM8650, "threshold at 1"; Qwen3 on the SM8650, "none".
>    - **Post hoc for Qwen3,** with the first call set aside: "threshold at 3".
>    - **"2 threads fixes it" holds only on the SM8750.** 1 thread is the setting that is safe on both chips today (cost
>      2.0–2.1×).
> 2. **New effect: the first call after a server start can be different but fixed** (bit-identical across sessions). Seen
>    on the SM8650 for Qwen3 at 1 thread and once in m9 (`NHMX=0`). Rule: discard one warm-up call per server start.
> 3. **gemma and Qwen2.5 on the SM8750** (`m9_small_sm8750.md`):
>    - **gemma:** its arithmetic varies at the default (84.8% bit-identical) but its replies never change (big gaps between
>      top choices); 100% with 2 threads.
>    - **Qwen2.5-0.5B:** 100% even at the default 6 threads. Not explained.
> 4. **Honest novelty review against published work** (`paper_nd/NOVELTY_REVIEW.md`):
>    - **Known:** the symptom (llama.cpp #29977, #26759) and the near-tie mechanism are already published.
>    - **New:** the controlled answer-level measurement, the thread relation at a fixed shape and one request (which
>      contradicts the GPU literature's "fixed shape = repeatable"), and the decision-level trace.
>    - **Verdict:** today a workshop paper or a borderline MobiSys one. A root cause with a fix, and a second runtime,
>      would make it strong.
> 5. **First kernel-source reading** (`NOVELTY_REVIEW.md` §6b):
>    - In the HMX matrix multiply, the order of additions does not depend on the thread count. So the likely cause is a
>      **synchronisation race** between HVX threads and the HMX unit, not summation order. Not shown yet.
>    - One specific lead (missing scatter release) fits only v75's attention, not v79's Q4_0 matrix multiply.
>    - The batch-size test (M9-9: pipelined vs synchronous HMX loop) is pre-registered and waits for the SM8750.
> 6. **Shubham's work:**
>    - **The SM8750 is with him;** he runs his QIDK runs A (4-bit vs 8-bit) and B (FaultExplainer 8-bit) from his
>      laptop.
>    - **His 13-arm laptop run (4-bit confirmation) is running on this Mac:** 6 of 13 arms done at 21:20, about 01:30 to
>      finish.
>    - **His 8-bit models** are copied from USB and checked by sha256.
>    - **S3:** cell 1 done, cell 2 partial; paused.

**Paper:** *Same Prompt, Different Answer: Run-to-Run Nondeterminism of LLMs on a Mobile NPU, and How Far It Reaches an
Agent's Decisions.*

- **Venue:** ACM MobiSys 2027.
- **Abstract registration:** 27 November 2026, 23:59 AoE. **Full paper:** 4 December 2026, 23:59 AoE, 12 pages.
- **Branch:** `nd-paper`. One report per module in `reports/nd/`; every run listed in `reports/nd/INDEX.md`.

All plant data is synthetic. In the agent runs, the agent runs on the laptop and only the model calls run on the board. No
energy is measured validly (fuel-gauge readings from a failed gauge are labelled as such, update 14 Nov item 5).

**Contents:**
1. The paper in one paragraph
2. The modules, in plain words
3. Main findings
4. Every run on the QIDK board
5. The llama.cpp bug on the phone
6. Related work
7. Honest assessment
8. Current limitations
9. What would make it stronger
10. Timeline
11. Where things are

---

## 1. The paper in one paragraph

We expected a language model at temperature 0 to give exactly the same answer every time it sees the same prompt. **On
the Snapdragon NPU it does not.** The paper measures three things:

1. **How often** the answer changes.
2. **Why** it changes.
3. **How far** a changed answer travels inside our multi-agent boiler agent: does it change the diagnosis an engineer
   sees?

It then gives practical advice for anyone running or benchmarking LLMs on phone NPUs.

## 2. The modules, in plain words

| module | what it is | status |
|---|---|---|
| m0 | Old saved board runs: did the same prompt ever get different answers? | done: yes |
| m1 | **Repeat test:** the same 100 agent prompts, 5 times each, 2 server starts, NPU and CPU (Llama 3B); later, CPU sessions across board reboots | done |
| m1b (A1) | The same repeat test on 3 more models | done |
| m1c (A4) | **Second device:** an iQOO phone (SM8735, NPU v73) | done (found a known bug, section 5) |
| m2 | **What drives it:** change one setting at a time (grammar, prompt length, 8-bit model, heat), plus llama.cpp's operation checker on the board | done |
| m3 | **Does the upstream llama.cpp fix help?** The commit before and after the fix, built in Docker and run on the board | done |
| m4 | **Look inside:** record every word's probability, to see how close the choices are where answers split | done |
| m5 | **Does it change the agent's decisions?** Using 5 old saved runs | done |
| m6 | The same question as m5, as a **controlled** rerun: 3 runs × 18 new episodes | **done**: `reports/nd/m6_decisions.md`. The top cause changed on 7 of 3,559 ticks, right vs wrong never; belief-only immune |
| m9 | **Find the cause:** change one llama.cpp NPU setting at a time (threads, matrix unit, attention) | SM8650: **done** 12 Nov 18:17–20:29 (6 of 7 arms), `reports/nd/m9_cause.md`. **SM8750: done** 21:16–23:50 (8 of 8 arms), `reports/nd/m9_cause_sm8750.md` |
| m8 (A2/A3) | Public test 1: MMLU (multiple choice, one-letter answers), 4 models | done |
| m8b | Public test 2: GSM8K (long maths answers), Llama | done |
| m9 follow-ups (SM8750, 13 Nov night) | **Qwen3** (M9-2), **all 100 agent prompts** (M9-3), **temperature control** (M9-5) | **done**: `reports/nd/m9_qwen3_sm8750.md`, `m9_llama100_sm8750.md`, `m9_temp_sm8750.md` |
| m10 | **Benchmark reliability** (post hoc, existing GSM8K data) | **done**: `reports/nd/m10_bench_reliability.md` |
| m9 M9-7 B (SM8750, 13 Nov) | gemma and Qwen2.5 at the default and 2 threads | **done**: `reports/nd/m9_small_sm8750.md` |
| m9 M9-8 (SM8750) | **thread sweep 1–6**, Llama, two passes | **done** (pass B 13 Nov 23:59 – 14 Nov 01:30): graded, `m9_threads_sm8750.md` |
| m9 M9-9 (SM8750) | **batch-size test:** which HMX loop carries it | **done** 14 Nov 01:30–03:30: control 94.5% so not read; post hoc both loops vary, `m9_loop_sm8750.md` |
| m9 M9-13 / M9-14 | **current llama.cpp master** on both chips | SM8750 **done** (persists), `m9_master_sm8750.md`; SM8650 1 of 8 arms (0.0%), rest wait for the board |
| m9 M9-15 (SM8750) | thread sweep 1–6, Qwen3, two passes | **done**: threshold at 4, `m9_threads_qwen3_sm8750.md` |
| m9 M9-16 (SM8750) | patch P1: memory sync at every HVX↔HMX hand-off | **done**: does not remove it, `m9_p1_sm8750.md` |
| m9 M9-17 (SM8750) | stage-by-stage single-thread patches | builds running; results about 16:00 |
| m9 M9-18 (SM8750) | cold-start check, 5 fresh sessions | running; ends about 13:10 |
| energy (SM8750) | fuel-gauge readings, TA's method (gauge failed its probe) | pre-registered; runs about 13:15–13:55 |
| m9 M9-11 / M9-12 (SM8650) | **thread sweep 1–4**, Llama and Qwen3, two passes | **done** 17:34–21:43: `m9_threads_sm8650.md`, `m9_threads_qwen3_sm8650.md` |
| novelty review | what published work already has, and what is new | **done**: `paper_nd/NOVELTY_REVIEW.md` (with the first kernel-source reading) |
| m7 | Writing the paper, and the related-work check | drafts: `paper_nd/00_abstract.md`, `05_why.md`, `06_how_far.md`, `07_advice.md` |

## 3. The main findings, in plain words

1. **On the NPU, the same prompt gives different answers.** Llama 3.2 3B: about 18% of repeat pairs differ, and 47 of
   100 prompts gave more than one answer (m1).
2. **It depends on the model.** Qwen3-1.7B varies (11%); gemma-3-1b and Qwen2.5-0.5B never varied on the NPU (m1b).
3. **Restarting the server makes no difference.** The variation happens call by call (m1).
4. **The cause is tiny arithmetic noise.** The NPU's numbers wobble by about 0.01 nats on almost every word. That only
   matters when two words are almost tied, which is where answers split: median gap 0.024 nats (m4).
   - **NEW (m9, 12 Nov): it is not precision but the NPU's multithreaded work on its HMX matrix unit, on two chip
     generations.** Same model, prompts and precision, one setting changed per test, 20 agent prompts × 5 calls:

     | setting | SM8650 (v75, 4 threads): prompts varying / bit-identical / cost | SM8750 (v79, 6 threads) |
     |---|---|---|
     | baseline (twice) | 20 and 20 of 20 / 0.2% and 0.0% / 2.9 s | 20 and 18 of 20 / 0.2% and 11.9% / 2.3 s |
     | **one NPU thread** | **0 of 20 / 100% / 2.1×** | **0 of 20 / 100% / 2.1×** |
     | fused attention off (`-fa off`) | 2 of 20 / 94% / 1.6× | **20 of 20 / 5.7% / 1.6× (no effect)** |
     | matrix multiply off HMX (`MM_SELECT=1`) | not run (deadline) | **0 of 20 / 100% / 5.4×** |
     | **two NPU threads (`NHVX=2`)** | not run | **0 of 20 / 100% / 1.26×** |
     | HMX off entirely | 1 of 20 / 97% / 7.5× | 0 of 20 / 100% / 6.7× |
     | fused attention off HMX (`FA_SELECT=1`) | 2 of 20 / 89.5% / 2.7× | 18 of 20 / 11.7% / 2.3× (no effect) |

     - **On both chips, one thread makes every call identical**, at the same cost (2.1×). **On the SM8750, two threads are
       enough, at 1.26×**: a cheap deterministic mode. Not yet tested on the SM8650.
     - **Confirmed on 13 Nov (SM8750):**

       | test | result |
       |---|---|
       | **Qwen3-1.7B** | the default varies; 1 and 2 threads 100% bit-identical (2.2×, 1.36×) |
       | **all 100 agent prompts** (Llama, 500 calls per arm) | 2 threads and 1 thread: **0 of 1,000 reply pairs differ**, 100% bit-identical (1.28×, 1.95×); default: 104–160 pairs differ |
       | **temperature control** | 2 threads stay 100% bit-identical on a hot chip (76–80 °C). The default kept cool is 67.8% bit-identical, against about 0–12% hot. **The thread setting is the switch; heat only raises the default's variation.** |
     - **Where it lives differs by chip:** on v75 mainly the HMX fused-attention kernel; on v79 the HMX matrix multiply
       (attention off has no effect there). The general claim is "multithreaded HMX work", not "attention".
     - Varying reduction order or a data race on shared NPU memory: not yet known.
     - **Chip temperature** looked like a confound (identical arms ended cooler). The temperature-control test above
       resolved it: the thread setting decides.
     - **Model dependence:** for Qwen3, fused attention off also removes it; for Llama on the same chip it does not.
     - **Prior report (must cite):** llama.cpp issue #26759 (Aug 2026, same chip) already reported that the HMX
       fused-attention kernel is nondeterministic at kernel level. A race fix (#27042) is in our build. Our result is that
       it persists after that fix, measured at the answer level, with switches and their costs. See the m9 report addendum.
5. **A second, rarer NPU problem: badly wrong calls.**
   - **SM8650:** about 1 call in 100 comes out badly wrong. Sometimes the agent then says "no case fits" for no reason (m4).
   - **NEW (SM8750, 13 Nov): bursts of a garbage token, "@" (id 31).**
     - With the default 6 threads on the 100 agent prompts, **42 of 1,000 calls** failed this way, in bursts of 4–8
       consecutive calls.
     - With 2 or 1 threads: **0 of 1,000**.
     - On Shubham's long FaultExplainer prompts (about 2,600 tokens), the server got stuck after 4 good calls: **104 of
       108** replies were "@" to the length cap. That made his F3 run invalid.
     - The grammar turns "@" into an error, but without a grammar it is silent garbage.
     - Cause not tested; it looks tied to the same multithreaded path.
6. **The prompt drives the noise.** Short prompts nearly remove it: 62% of word probabilities are exactly identical,
   against 0.25% for the agent's prompts, and only 32 of 1,000 answer pairs differ, against 345 (m2).
   - Padding the same short questions to full length brings much of it back (180 pairs), so length matters, and content
     too.
   - Turning the grammar off, an 8-bit model, or a hot chip don't change the noise.
   - The grammar changes how often the noise flips an answer (195 vs 345 pairs), not the noise itself.
7. **Long answers vary more than short ones.**
   - Multiple-choice letters (MMLU): 0.4% of pairs.
   - Long maths working (GSM8K): 12% of pairs, and the final answer on 3.5%.
   - On identical runs, GSM8K accuracy moved between 69% and 73% (m8, m8b).
8. **The CPU is exactly repeatable within one board boot, but after a reboot it can give a different, equally fixed, set
   of answers.** 25 of 100 prompts changed, and a third boot came back to the first boot's answers. Its numbers shift by
   about 0.004 between boots, enough to flip near-ties (m1, m4).
9. **The CPU and NPU disagree with each other,** even for models stable on both (5 to 12 of 300 MMLU questions).
10. **The upstream llama.cpp fix (#30067) does not remove the NPU variation.** No change for Llama; Qwen3 halved, but not
    to zero (m3).
11. **The board's NPU computes correctly, but attention is slightly inexact in a few cases.** llama.cpp's operation checker
    on v75 passes all 790 matrix-multiply cases. 53 of about 2,600 attention cases are just outside tolerance (error
    0.0007–0.0010 against 0.0005). Attention is a plausible link to finding 6, but that link is not tested (m2 addendum).
12. **The agent absorbs most of it.** In saved runs, a changed model answer changed the published top cause on only 6 of
    1,380 ticks, right vs wrong on 4 of 809, and the plant state never. The belief-only rule never changed at all (m5;
    m6 confirms it on 18 new episodes: replies differ on 87 of 3,559 ticks, the published top cause on 7, right vs wrong on 0,
    state and escalation never; under the model-wins rule, 13 ticks and 4 right-wrong).
13. **On the phone (older NPU v73), llama.cpp's NPU gives nonsense for every model and every llama.cpp version,** while
    reporting that everything runs on the NPU. This bug is already known upstream, so we cite it rather than claim it
    (section 5).

## 4. Every run on the QIDK board

Board: QIDK, Snapdragon 8 Gen 3 (SM8650), NPU Hexagon v75, llama.cpp b11371 (commit 99b95488c) unless stated. "Pairs"
means two answers to the same prompt.

| when (laptop time) | module | what we ran | result | folder |
|---|---|---|---|---|
| before 9 Nov | m0, m5 | no new run: re-read the saved multi-agent board runs | same prompts gave different NPU answers (595 / 4,060 pairs); 6 / 1,380 ticks changed the published top cause | `results/nd/m5_decisions/` |
| 9 Nov | m1 | Llama 3B, 100 agent prompts × 5 × 2 server starts, NPU and CPU | NPU 800 / 4,500 pairs differ (17.8%); CPU 0 | `results/nd/m1_repeat/` |
| 9–10 Nov night | m1b | the same on Qwen3-1.7B, gemma-3-1b, Qwen2.5-0.5B | Qwen3 10.7%; gemma, Qwen2.5 0%; CPU 0 | `results/nd/m1b_models/` |
| 10–11 Nov | m8 | MMLU, 300 questions, 4 models × NPU/CPU × 2 starts | only Llama on the NPU changes a letter (51 / 13,500); Qwen3 answers "A" to everything (unusable) | `results/nd/m8_public/` |
| 10–11 Nov | m8b | GSM8K, 100 questions, Llama, NPU and CPU × 2 starts | NPU 11.8% text, 3.5% final answer; CPU: one 8-minute burst in one session, otherwise identical | `results/nd/m8b_gsm8k/` |
| 10 Nov | m4 | word probabilities, Llama NPU, 3 llama.cpp builds | jitter about 0.01 on 99.8% of words; about 1% badly wrong calls | `results/nd/m4_probs/` |
| 10–11 Nov | m3 | llama.cpp before and after the upstream fix (Docker on the Mac), both on the board | Llama 18.4 / 19.5 / 18.7% (no effect); Qwen3 11.3% → 5.3% | `results/nd/m3_builds/` |
| 11 Nov | m1 + m4 | extra CPU sessions, then a **board reboot** | CPU fixed within a boot, different across boots; boot 3 = boot 1 | `results/nd/m1_repeat/`, `m4_probs/` |
| 11–12 Nov night | m2 | one change at a time with word probabilities | prompt drives it; grammar, 8-bit and heat don't; padding brings much of it back | `results/nd/m2_settings/` |
| 12 Nov | m2 addendum | llama.cpp's operation checker on the v75 NPU | matrix multiply all pass; 53 attention cases slightly off | `results/nd/m2_settings/` |
| 12 Nov | m6 | the full agent (same setup as the saved runs), 3 runs × 18 new dev episodes | runs done 17:55; analysis pending | `results/benchmarks/m6_new_r*` |
| 12 Nov evening | m9 | one NPU setting per test, 20 agent prompts × 5 | **1 thread: 100% bit-identical (2.1×)**; HMX off 97% (7.5×); `-fa off` 94% (1.6×); attention on vector units 89.5% (2.7×); baselines 0.2% / 0% | `results/nd/m9_cause/` |

**SM8750 board** (serial `1d9c8f40`, SM8750P, Hexagon v79, 6 HVX threads; connected 12 Nov about 20:50):
- **Setup:** the pinned build 99b95488c (the Docker rebuild, which has the v79 library) and Llama 3B Q4_0, both checked by
  sha256, with 29/29 layers on HTP0.
- **Disk:** the board holds other users' Genie and QAIRT files; nothing was deleted. About 1 GB is free, so only Llama 3B
  fits.

| when | module | what we ran | result | folder |
|---|---|---|---|---|
| 12 Nov 21:16–23:50 | m9 replication (amendment M9-1) | the same 20 prompts × 5, 8 arms incl. new `NHVX=2` | **1 thread 100% (2.1×), 2 threads 100% (1.26×)**, `MM_SELECT=1` 100%, HMX off 100%; `-fa off` and `FA_SELECT=1` no effect; baselines 0.2% / 11.9% | `results/nd/m9_cause_sm8750/` |
| 13 Nov 15:21–15:56 | M9-7 B | gemma and Qwen2.5, default and 2 threads | gemma 84.8% → 100% at 2 threads, replies never change; Qwen2.5 100% at the default | `results/nd/m9_small_sm8750/` |
| 13 Nov 15:56–17:29 | M9-8 pass A | Llama, 1–6 threads | 100 / 100 / 100 / 96.0 / 66.9 / 0.5% | `results/nd/m9_threads_sm8750/` |
| 13 Nov 23:59 – 14 Nov 01:30 | M9-8 pass B | Llama, 1–6 threads (after the board came back rebooted) | 100 / 100 / 100 / 100 / 57.3 / 0.0%; reading: graded | `results/nd/m9_threads_sm8750/` |
| 14 Nov 01:30–03:30 | M9-9 | batch size: HMX pipelined vs synchronous loop vs HVX | both HMX loops vary (0.2–8.3%); HVX 94.5% (100% without the first 2 calls) | `results/nd/m9_loop_sm8750/` |
| 14 Nov 03:30–05:33 | M9-14 | llama.cpp master `adde94c11`: default, 1, 3, 6 threads | 5.7 / 1.7% at the default; 1 and 3 threads 100% | `results/nd/m9_master_sm8750/` |
| 14 Nov 05:33–08:12 | M9-15 | Qwen3, 1–6 threads, two passes | 100% up to 4, 76–89% at 5, 6–12% at 6; threshold at 4 | `results/nd/m9_threads_qwen3_sm8750/` |
| 14 Nov 09:43–10:26 | M9-16 | patch P1 (`syncht` at the hand-offs) | 0.19% / 7.7% against 0.38%: no effect | `results/nd/m9_p1_sm8750/` |
| 14 Nov 11:27 | Shubham's power probe | fuel gauge: 30 s idle / 30 s full CPU load / 30 s idle | FAIL: step +0.030 W | `fieldmind-bc: results/power_probe/` |
| 14 Nov 12:06 – | M9-18 | cold start: 5 fresh sessions, 3 prompts × 3 | running | `results/nd/m9_coldstart_sm8750/` |

**SM8650 again** (`ab8f6592`, connected 13 Nov 17:34 after the SM8750 went to Shubham):

| when | module | what we ran | result | folder |
|---|---|---|---|---|
| 13 Nov 17:34–19:45 | M9-11 | Llama, 1–4 threads, two passes | 100 / 85 / 33–46 / 0%; reading: threshold at 1 | `results/nd/m9_threads_sm8650/` |
| 13 Nov 19:46–21:43 | M9-12 | Qwen3, 1–4 threads, two passes | 97\* / 100 / 100 / 77–89%; reading: none (post hoc: threshold at 3) | `results/nd/m9_threads_qwen3_sm8650/` |

Also run, not part of this paper:
- **Shubham's scheduling study** ran on the board (10–11 Nov night).
- **Shubham's echo test** ran on the Mac (11–12 Nov night). The 3B model copies the first option at every precision; bigger
  models stop copying but are not more often right. The report is `reports/echo_replay.md`; both are on `sched-study`.

**Files we added to the board** (about 4 GB in all; the board has about 0.9 GB free):
- the 8-bit Llama 3B (`Llama-3.2-3B-Instruct-Q8_0-pure.gguf`, sha256 `d91f61ab…`);
- three llama.cpp builds in `/data/local/tmp/llm/nd_m3/`.

Delete them before the board goes back, **only with your OK**.

**Problems we hit**, each written up in its folder's README:
- the Mac slept twice (on battery `caffeinate` cannot stop it; runs now use `caffeinate -dimsu` with the charger in);
- the board's USB link dropped twice, cause unknown;
- the CPU lane reaches 95 °C, which once-per-pass temperature readings miss;
- the m2 "cool chip" heated from 39.5 to 64 °C within one pass.

## 5. The llama.cpp bug on the phone (second device)

- **The phone:** iQOO I2405, Snapdragon 8s Gen 4 (SM8735), NPU Hexagon **v73**, one generation older than the board's v75.
- **What we saw:**
  - llama.cpp loads all layers onto the NPU and reports no error, yet every answer is nonsense, for all 4 models;
  - the model rates its own output as nearly impossible: log-probability −7 to −18, where normal is about 0;
  - the JSON still looks valid, but only because the grammar forces it.
- **Versions tested:** every llama.cpp version tested fails (pinned, fix, and today's upstream with toolchain v0.8). The
  phone's CPU answers correctly.
- **Cause:** llama.cpp's operation checker shows that matrix multiply and attention return infinite values whenever they
  process more than one word at once. The prompt is read many words at a time, so it turns into garbage.
- **Workaround:** reading the prompt one word at a time (`-ub 1 -fa off`) fixes it: 7 of 10 answers match the board.
- **Already known upstream:**
  - llama.cpp **#29473**: the same failure on SM7750. A maintainer says some lower-end v73 chips lack FP16 support in the
    NPU's matrix unit (HMX). The fix, PR #29740, is not merged.
  - **#31645**: a commenter has our phone's chip, SM8735.
  - Qualcomm **GenieX #1429**.

  Our earlier "DMA64 disabled" guess was probably wrong.
- **Why it matters:** it is the clearest *silent wrong answer*. The runtime says the NPU is working while the output is
  meaningless, which backs the advice "check NPU answers against the CPU on every new device". The board's rare badly
  wrong calls have a similar −14 signature; whether they are a milder form of the same fault is not tested.

## 6. Related work (checked 2026-11-12; full list with links in `paper_nd/outline.md`)

**As far as we can find, nobody covers our core:**
- run-to-run nondeterminism on a **mobile NPU**;
- the **prompt-length driver**;
- the **per-boot CPU** answer sets;
- how far hardware nondeterminism reaches an **agent's decisions**.

| topic | closest work | how ours differs |
|---|---|---|
| numerical nondeterminism | Thinking Machines blog (2025); Yuan et al. arXiv 2506.09501 (NeurIPS 2025 oral); 2609.25624; HEAL 2606.21023; LLM-42 2601.17768 | all on data-centre GPUs, mostly batch effects; ours is one request at a time on a phone NPU |
| token-probability view | arXiv 2601.06118 (A100, H200, Ascend) | closest to our m4, but no mobile chip, no divergence rates, no prompt-length effect, no agents |
| accuracy varies between identical runs | Atil et al. 2408.04667 (up to 15%, cloud APIs); 2601.19934; 2604.22411 | cloud APIs; ours is on-device with the cause measured |
| agents | arXiv 2605.28840 (tool-calling consistency, cloud, temperature 1); 2610.06255 (concept only) | no hardware cause, no safety layers, no merge rules |
| mobile NPU systems | 2605.27435; 2607.05475; 2603.23640 (Hailo) | speed and energy only, never repeatability |
| the phone's v73 bug | llama.cpp #29473, #31645; GenieX #1429 | already known: we cite it, and add an independent measurement across 4 models and 3 llama.cpp versions |

**Caveat:** this is a web search. Only titles, abstracts and a few full papers were read. Re-run it on 3 December.

## 7. Honest assessment

**Update, 13 Nov evening:** see `paper_nd/NOVELTY_REVIEW.md` for the full comparison with published work.
- **Today:** a solid workshop paper, a borderline MobiSys one.
- **Improved tonight:** the thread *relation* on two chips and two models is a much stronger result than the switch. It
  partly answers "you turned a knob".
- **Still missing for a strong paper** (status 14 Nov):
  1. the code-level cause, with a fix. Two candidates are ruled out (pipeline overlap, hand-off memory ordering); the
     stage test M9-17 is running. A cheap fix exists already in practice: 3–4 threads on the SM8750 at 1.0–1.1×.
  2. evidence beyond llama.cpp: **current master done** (still varies, SM8750); Qualcomm's own runtime (2–3 days) not
     started.
  3. ~~the SM8750's pass B~~ **done** (graded).
- **Energy:** deferred. A power meter may be available in about 2 weeks.
- **Correction to the advice below:** "2 threads is cheap and deterministic" holds on the SM8750 only. On the SM8650 only
  1 thread is safe for Llama.

**Now (13 Nov):** stronger than on 12 Nov. The cause and a cheap switch hold on 2 chips, 2 models and 100 prompts, and
temperature is ruled out as the switch. My estimate: **"reasonable to solid"** if the writing lands. Still one runtime,
still no mechanism.

**Strengths:**
- a problem nobody has measured;
- concrete, surprising results:
  - the prompt-length driver;
  - per-boot CPU answer sets;
  - the upstream fix doesn't help;
  - a 4-point accuracy swing on identical GSM8K runs;
- the agent-decision angle, which no one else has;
- clean methods: pre-registered claims, faithful replay, restart and reboot controls.

**What a reviewer will say:**
1. *"One device and one experimental runtime: is this the NPU, or llama.cpp's Hexagon backend?"* **Partly answered:** the
   effect and the thread switch replicate on a second NPU generation, two models and 100 prompts. It is still one runtime.
7. *"Isn't it just thermal throttling?"* **Answered (M9-5):** two threads stay bit-identical on a hot chip; cooling only
   reduces the default's variation.
2. *"Which operation varies, and how do I switch it off?"* **Largely answered on 12 Nov (m9):** multithreaded HMX work
   (attention on v75, matrix multiply on v79). One thread removes it on both chips at 2.1×; two threads remove it on v79
   at 1.26×. Open: the exact mechanism, and whether two threads suffice on v75.
6. *"This kernel bug was already reported."* llama.cpp #26759 reported HMX attention nondeterminism at kernel level on
   v75. We must cite it. Ours: it persists after the fix (#27042), it reaches answers and benchmarks, it moves to the matrix
   multiply on v79, and we give the switch and its cost.
5. *"Everyone knows NPU answers change because of precision."* (the TA's point) m9 answers it: same precision, one thread,
   bit-identical. Precision explains NPU ≠ CPU, not NPU ≠ NPU.
3. *"The agent absorbs it, so why care?"* The benchmark-reliability consequence (accuracy swings, how many repeats are
   needed) is the stronger story and is not yet quantified.
4. *"Why do only some models vary, and why only small models?"*

Additions 1 to 3 in section 9 answer reviewer points 1 and 2. They move the paper from "borderline" to "solid".

## 8. Current limitations

1. **Two NPU generations, one runtime:** the SM8650 (v75) for everything, and the SM8750 (v79) for m9 so far, both with
   llama.cpp's Hexagon backend, which llama.cpp itself calls experimental. No vendor runtime (Qualcomm Genie/QNN), no GPU
   comparison, no other NPU brand. On the SM8750, the previous user's gemma-4 and Qwen3.5 folders were deleted on the
   human's instruction; all four of our models are on it now.
2. **SM8650 access is by arrangement:** the board is being exchanged for an SM8750, but SM8650 time can be arranged on
   request (human, 12 Nov).
3. **The second device gives no nondeterminism data:** the phone's NPU is broken (the known bug). The workaround works,
   but no repeat test was run with it, and `-ub 1` and `-fa off` were not separated.
4. **Small models only:** 0.5–3B, Q4_0 (plus one Q8_0 arm). Why two models vary and two don't is not explained.
5. **The cause is located, but its mechanism is not known** (m9: multithreaded HMX work; attention on v75, matrix multiply
   on v79). Varying reduction order or a race on shared memory are both untested.
   - **Coverage on the SM8750:** 2 models, 100 prompts, one boot; on the SM8650, 20 prompts and one model.
   - **Temperature:** controlled (M9-5).
   - **Cheapest fix found:** two threads (1.26–1.36×, v79 only; not tested on v75).
   - **Prior work:** a llama.cpp issue (#26759) reported the v75 attention part at kernel level first.
6. **The decision results rest on synthetic plant data and small episode sets:** 10 saved-run episodes (uncontrolled), and
   18 new ones in m6 (`reports/nd/m6_decisions.md`).
7. **The agent runs on the laptop** in the decision runs; only model calls run on the board. Laptop timings are not board
   timings.
8. **No valid energy measurements.** The SM8750's battery gauge is an emulation ("Debug_Board") and does not follow load:
   Shubham's probe FAILed, +0.030 W step under full CPU load. There is no `IPowerStats` service, so Perfetto has no power
   rails either. Fuel-gauge readings are being taken on the human's instruction (14 Nov) and are labelled as from a
   failed gauge. Real energy still needs an external power meter.
9. **The CPU's per-boot effect:** only 3 boots seen, cause unknown. One unexplained CPU burst in a GSM8K session.
10. **Heat:** the m2 heat test on the SM8650 was weak; on the SM8750, M9-5 controlled for it. In M9-5 the hot two-thread
    arm started at 75.7 °C, not above 80 °C.
11. **One unusable arm:** Qwen3 cannot answer MMLU in the one-letter format.
12. **Interrupted sessions:** two USB drops and two Mac sleeps cut sessions short. They are labelled, and no result depends
    on them alone.
13. **Related work** comes from web search, not a full reading of every paper.

## 9. What would make it stronger (ranked by value for the time)

| # | addition | why it matters | where | time |
|---|---|---|---|---|
| **1** | **Find the cause and switch it off.** **Done on both chips (m9, 12 Nov):** one thread gives 100% bit-identical results at 2.1× on the SM8650 and the SM8750, and two threads on the SM8750 at 1.26×; the HMX operation that carries it differs by chip. **Next:** `NHVX=2` on the SM8650; a matched-temperature arm. **Next:** a patched build that fixes the thread combine order (or adds a barrier) in the HMX attention and matrix-multiply kernels, to get a cheap fix and the mechanism; Qwen3; more prompts; `MM_SELECT=1` on the SM8650. | turns "why" into "here is the switch and its price"; a cheap patch would be a real systems contribution | SM8650 (by arrangement) and SM8750 | 1–2 days |
| **2** | **Repeat the core tests on the SM8750** (NPU v79). **m9 done**, incl. Qwen3, 100 prompts and temperature. Still to do: m1 repeats on gemma and Qwen2.5 (both on the board now), the m4 probe, the operation checker. | a second NPU generation answers "is it one chip?" | SM8750 | 1 day |
| **3** | **Another runtime or accelerator on the same chip:** llama.cpp's Adreno GPU backend, and Qualcomm Genie/QNN if pre-built models exist for the chip (Qualcomm AI Hub). | answers "NPU or llama.cpp?"; either answer is a strong result | SM8750 | GPU: hours; Genie: 1–2 days |
| ~~4~~ | ~~Benchmark-reliability numbers~~ **done 13 Nov** (m10): identical runs differ by up to 4 points; about 15 runs per side to resolve 1 point. | | | |
| **5** | **Explain the model dependence:** probe gemma and Qwen2.5. If they wobble too but have no near-ties, that explains why they never vary. | closes an obvious question | SM8750 | 1–2 hours |
| ~~6~~ | ~~Analyse m6~~ **done 13 Nov** (`reports/nd/m6_decisions.md`). | | | |
| 7 | One 7–8B model on the NPU, if it fits in memory. | model-size coverage | SM8750 | a few hours |

**Not worth the time before the deadline:**
- more synthetic episodes;
- more multiple-choice benchmarks;
- a properly cool chip test;
- energy (we have no way to measure it).

**Re-ranked 13 Nov evening** (details in `NOVELTY_REVIEW.md` §5):
1. Code-level cause and fix. Next step: the batch-size test M9-9 on the SM8750, then patched builds.
2. The current llama.cpp `master` on the board: is the variation fixed upstream?
3. Qualcomm QNN/Genie on the same chip.
4. The SM8750 thread sweep's pass B (about 1.7 h).
5. Merge rules applied to public MMLU/GSM8K answers, which answers "is the agent built to absorb it?" (laptop).
6. Energy against thread count (power meter, about 2 weeks).

## 10. Timeline (to the deadlines)

| when | board | laptop / writing |
|---|---|---|
| **Thu 12 Nov** | **done:** m6 runs (to 18:01) and m9 (18:17–20:29) on the SM8650. SM8750 set up (20:50); m9 replication done (21:16–23:50) | related-work check, incl. llama.cpp issues (done); m8b and m9 reports (done); pushes (done at about 22:30) |
| **Fri 13 Nov** | **done overnight:** Qwen3, 100 prompts, temperature control (SM8750); Shubham's S1, S2 and F3. **Done in the day:** gemma and Qwen2.5 (SM8750); thread sweep pass A (SM8750); thread sweeps for Llama and Qwen3 (SM8650). S3 paused at 11:24 | **done:** m6, m10 and m1c reports; abstract and sections 5–7 drafts; citations checked; novelty review; first kernel reading |
| **Sat 14 Nov** | **done:** M9-8 pass B, M9-9, M9-14 (master), M9-15 (Qwen3 sweep), M9-16 (patch P1), Shubham's power probe. **Running:** M9-18 (to about 13:10), fuel-gauge run (about 13:15–13:55), M9-17 stage test (to about 16:00) | done: reports for each run; pin-vs-master code reading (`NOVELTY_REVIEW.md` §6c). Shubham's reading test: TEP done, Cranfield running |
| **Sun 15 – Tue 17 Nov** | **#1**, root cause and deterministic mode, one setting at a time | update section 4 (How often); start section 5 (Why) |
| **Wed 18 – Thu 19 Nov** | **#3**, Adreno GPU, and Genie if models are available; **#5**, model dependence; **#7** if time | figures: Figure 1 (near-tie gaps where answers split), Figure 2 (how far a change travels in the agent) |
| **Fri 20 – Tue 24 Nov** | spare board time for re-runs | draft sections 1, 6, 7, 8; **abstract draft by Tue 24 Nov**; advisor review |
| **Wed 25 Nov** | – | final abstract |
| **Fri 27 Nov** | – | **abstract registration** (23:59 AoE) |
| **Sat 28 Nov – Wed 2 Dec** | final checks only | full draft, internal review, every number checked against its results file |
| **Thu 3 Dec** | – | re-run the related-work search; polish |
| **Fri 4 Dec** | – | **paper submission** (23:59 AoE) |

**Risk:** the SM8750 has arrived and runs llama.cpp's NPU backend. The main remaining risks are:
- board space for the other models;
- whether a cheap patch exists (#1);
- writing time.

**Housekeeping:**
- push `nd-paper` and `bc-runs` after each batch. The network blocks GitHub's port 22, so use
  `git push --progress ssh://git@ssh.github.com:443/Gagan-453/field-mind.git <branch>`;
- free space on the SM8750 (about 1 GB free; other users' Genie and QAIRT folders, which we did not touch);
- delete the phone's scratch files (`/data/local/tmp/nd_a4/`, about 5 GB) when done;
- delete our board files (section 4) before the board goes back, with your OK.

## 11. Where things are

| what | where |
|---|---|
| reports per module | `reports/nd/` (`m0` … `m8_public.md`, `m2_settings.md`, `m3_builds.md`, `m4_probs.md`, `m5_decisions.md`) |
| pre-registrations | `reports/nd/m2_settings_prereg.md`, `reports/nd/m6_decisions_prereg.md` |
| run index | `reports/nd/INDEX.md` |
| raw data, with a README per run | `results/nd/<module>/` |
| the phone | `results/nd/m1c_phone/README.md` |
| tools | `bench/nd_repeat.py`, `nd_probs.py`, `nd_public.py`, `nd_gsm8k.py`, `nd_decisions.py`, `nd_queue.sh`, `nd_build_m3.sh` |
| paper drafts | `paper_nd/` (outline with the related-work list, background, setup, section 4, and this file) |
| explainer for teammates | `paper_nd/README.md` |

# Findings map: everything we have, how strong it is, how new, and what would make the paper very strong

*As of 2026-11-14 22:55, branch `nd-paper`. Updated since 18:45: C10, C12, X5, X6 (M9-21 sweep, M9-22 SM8650, M9-23 F1 under way).*

**The paper:** "Same Prompt, Different Answer" (MobiSys 2027). Abstract registration is 27 Nov, the full paper 4 Dec.

Every row points to the report that holds its numbers. All plant data is synthetic. There are no energy numbers (M1).

---

## 0. How to read this

**Type**

| type | meaning |
|---|---|
| **Finding** | what happens (the effect and its consequences) |
| **Cause** | why it happens, including causes ruled out |
| **Fix** | how to switch it off, and at what cost |
| **Method** | how to measure it correctly (rules, tools, negative results about tools) |
| **Hypothesis** | an explanation not yet tested. It may go in the paper only as "we suspect", or not at all |

**Strength**

| label | meaning |
|---|---|
| **Strong** | pre-registered, and repeated (two passes, two chips, or two models) |
| **Moderate** | pre-registered once, or a post hoc result that is consistent |
| **Weak** | one observation, or post hoc only |
| **Not known** | not tested, or the evidence cannot decide |

**Novelty** is judged against the published work and llama.cpp issues in `paper_nd/NOVELTY_REVIEW.md`:

| label | meaning |
|---|---|
| **New** | we found no prior report |
| **Partly known** | the symptom or setting was reported before, but not what we add |
| **Known** | already published. We cite it and do not claim it |

**Importance:** how much the row matters for the paper's main claim. High, Medium or Low.

---

## 1. The story in four lines

1. On a Snapdragon NPU (llama.cpp's Hexagon backend), **the same prompt at temperature 0 gives different answers**.
2. **The cause is a timing race:** the HVX threads that copy the HMX matrix unit's results out of on-chip memory start
   reading **before HMX has finished storing them**. More threads means some thread reaches the last-written tiles sooner.
3. **A 100 µs wait before that copy makes every call bit-identical.** Using fewer threads (3–4 on the SM8750) does too,
   at almost no cost.
4. **An agent built with a safety layer absorbs most of the variation,** but benchmarks run on the NPU are unreliable.

---

## 2. The cause chain: the paper's core

| # | claim | type | strength | novelty | importance | evidence |
|---|---|---|---|---|---|---|
| C1 | **Not precision.** Same precision, 1 HVX thread: bit-identical on both chips | Cause (ruled out) | **Strong** | Partly known as an idea; new as a measurement | Medium: answers the most common objection | `m9_cause.md`, `m9_cause_sm8750.md` |
| C2 | **The HVX thread count decides it, and adding a thread never helps.** 4 curves, pre-registered, 2 passes each (table below) | Finding / cause | **Strong** | **New**: contradicts "fixed shape = deterministic" (Thinking Machines blog) and Schlögl et al.'s "race conditions ruled out" | **High** | `m9_threads_sm8650.md`, `m9_threads_qwen3_sm8650.md`, `m9_threads_sm8750.md`, `m9_threads_qwen3_sm8750.md` |
| C3 | **Not heat.** 2 threads stay bit-identical on a hot chip (76–80 °C); a cool chip only lowers the default's variation | Cause (ruled out) | Moderate (SM8750 only) | New, minor | Low | `m9_temp_sm8750.md` |
| C4 | **It sits on the HMX path.** On v79, moving the matrix multiply off HMX gives 100%. On v75 the carrier is mostly HMX fused attention | Cause (location) | **Strong** (v79), Moderate (v75) | v75: **known** (llama.cpp #26759); v79: **new** | Medium | `m9_cause.md`, `m9_cause_sm8750.md` |
| C5 | **Not the overlap of HVX and HMX work.** The synchronous HMX loop varies as much as the pipelined one | Cause (ruled out) | Moderate (the registered control failed, so this is post hoc) | New | Low–Medium | `m9_loop_sm8750.md` |
| C6 | **Not missing CPU-side memory ordering.** A full `syncht` at every hand-off (patch P1, 29 → 58 instructions in the binary) changes nothing | Cause (ruled out) | Moderate–Strong | New | Medium: explains why the obvious fix fails | `m9_p1_sm8750.md` |
| C7 | **Not activation staging, not weight dequantisation.** Forcing either to 1 thread leaves 0.8–12% bit-identical (2 arms each) | Cause (ruled out) | **Strong** | New | Medium | `m9_stage_sm8750.md` |
| C8 | **The output copy (VTCM → DDR, fp16 → fp32) carries almost all of it.** One copy thread gives 100% and 93.8% (one slightly-off call in 98) | Cause | Moderate (registered "partial") | New | Medium (C9 supersedes it) | `m9_stage_sm8750.md` |
| C9 | **Store timing.** A 100 µs wait before the copy, everything else unchanged (6 threads, the same column split), gives 100% / 100% and 0 of 384 reply pairs differing. Splitting the copy by rows instead gives 0.19% / 0.20%; the pinned control 2.2% | **Cause** | **Strong** (pre-registered, palindromic, a direct intervention) | **New**: no paper or issue names an HMX store/copy race | **High** | `m9_wait_row_sm8750.md` |
| C10 | **At the instruction level, the copy is released before HMX has finished the job.** Code reading: the HMX queue marks a job `done` as soon as the worker function returns, and that function only *issues* the HMX instructions. The sweep (M9-21) fits this: waits of 1–30 µs do nothing, 100 µs removes nearly all of it (100% / 93.5%, one tail call), and waits up to 30 µs cost nothing, as if hidden behind the HMX job. The read-back F1 (M9-23) does not help (first arm 12.8%) | Hypothesis | **Weak–Moderate**: the code reading plus consistent dose-response, but no direct observation (the hash probe failed, M3). The poll test M9-24 tests it | New | High | `m9_sweep_sm8750.md`, `m9_cause_prereg.md` M9-23/24 |
| C11 | **Why the safe thread count differs by chip and model** (Llama: 1 thread on v75, 3 on v79; Qwen3: 3 and 4) | Hypothesis | **Not known.** Guess: the race window against each thread's share of output columns, which depends on matrix shapes | – | Medium | the four thread reports |
| C12 | **The same fix on the SM8650 (v75).** The 100 µs wait gives 100% / 99.85% with fused attention on (pinned 0.0–0.18%); reading 2, "the wait fixes v75 entirely". Whether v75's fused attention has its own race, which the wait also covers, is not separated | Generality | **Strong** (pre-registered, palindromic, run by Shubham, read by G) | **New** | **High**: closes the one-chip gap | `m9_wait_sm8650.md` |

**The thread relation (C2), bit-identical share in pass A / pass B:**

| model, chip | 1 | 2 | 3 | 4 | 5 | 6 | registered reading |
|---|---|---|---|---|---|---|---|
| Llama 3.2 3B, SM8650 (v75) | 100 / 100 | 86 / 84 | 46 / 33 | 0 / 0 | – | – | threshold at 1 |
| Qwen3 1.7B, SM8650 | 97\* / 97\* | 100 / 100 | 100 / 100 | 89 / 77 | – | – | none (post hoc: threshold at 3) |
| Llama 3.2 3B, SM8750 (v79) | 100 / 100 | 100 / 100 | 100 / 100 | 96 / 100 | 67 / 57 | 0.5 / 0.0 | graded (tau-b −0.81) |
| Qwen3 1.7B, SM8750 | 100 / 100 | 100 / 100 | 100 / 100 | 100 / 100 | 76 / 89 | 12 / 6 | threshold at 4 |

\* One call only: the first call after a server start (the cold-start effect, F10).

**How C9 explains the rest:**
- **Thread count:** more copy threads means one of them reaches the last-written tiles sooner.
- **S-out:** one copy thread reaches them late.
- **P1:** a CPU memory sync does not wait for HMX's own store.
- **Model and chip dependence:** shapes and per-thread shares change the race window (C11, a hypothesis).

---

## 3. Fixes

| # | fix | strength | cost per call | novelty | importance | evidence |
|---|---|---|---|---|---|---|
| X1 | 1 HVX thread (`GGML_HEXAGON_NHVX=1`) | **Strong**, both chips | 2.1× | New (as a measured switch) | Medium | `m9_cause*.md` |
| X2 | **3–4 HVX threads,** chip- and model-specific | **Strong** per curve | **1.0–1.1×** on the SM8750 (Qwen3 at 4: 1.44 s vs 1.43 s) | **New** | **High**: usable today, no code change | thread reports |
| X3 | Matrix multiply off HMX (`MM_SELECT=1`) | Strong (v79) | 5.4× | Minor | Low | `m9_cause_sm8750.md` |
| X4 | Output copy on 1 thread (patch S-out, f4532b96c) | Moderate | **about 2%** (2.32–2.35 s vs 2.28 s) | New | High | `m9_stage_sm8750.md` |
| X5 | Fixed 100 µs wait before the copy (patch W, f7a381369) | **Strong** as a test, on **both chips**; but **not complete**: 1 tail call in about 390 at 100 µs (M9-21) | +17–19% (v79), +14–18% (v75) | New | Proves the cause; too slow and probabilistic to be the fix | `m9_wait_row_sm8750.md`, `m9_sweep_sm8750.md`, `m9_wait_sm8650.md` |
| X6 | **A real completion wait.** F1 (read-back, M9-23): first arm 12.8%, so likely no effect. **F3 (poll, M9-24):** mark every output vector before the job, spin until HMX has overwritten all of them, then mark it done; built, runs after M9-23 | **Not known** (M9-24 running) | expected small | New | **Highest**: the systems contribution | `m9_cause_prereg.md` M9-23/24 |
| X7 | Fix for the "@" garbage bursts | **Weak**: the wait arms had 0 "@" in 200 calls, against 8 in 300 other calls (post hoc) | – | New | High if confirmed | `m9_wait_row_sm8750.md` |

**Tried, and does not fix it:**

| tried | strength | evidence |
|---|---|---|
| upstream fix #30067 | Moderate | `m3_builds.md` |
| patch P1 (`syncht`) | Moderate–Strong | `m9_p1_sm8750.md` |
| fused attention off, or moved off HMX, on v79 | Moderate | `m9_cause_sm8750.md` |
| current llama.cpp master | **Strong** (v79) | `m9_master_sm8750.md` |
| splitting the copy by rows | **Strong** | `m9_wait_row_sm8750.md` |

---

## 4. Findings: the effect and how far it reaches

| # | finding | strength | novelty | importance | evidence |
|---|---|---|---|---|---|
| F1 | **Same prompt, different answer, at temperature 0, on the NPU.** Llama 3.2 3B: 18% of repeat pairs differ, and 47 of 100 prompts gave more than one answer. Qwen3 1.7B: 11% | **Strong** (2 chips, 4 models, 100 prompts) | Symptom **known** (llama.cpp #29977, #26759; cloud APIs: Atil et al.). **New:** a controlled, answer-level measurement on a mobile NPU | High (motivation) | `m1_repeat.md`, `m1b_models.md`, `m9_llama100_sm8750.md` |
| F2 | **It persists in current llama.cpp** (master adde94c11, 54 Hexagon commits later): 5.7% / 1.7% bit-identical at the default | **Strong** (v79); SM8650 1 of 8 arms (0.0%) | New | High: not an old bug | `m9_master_sm8750.md` |
| F3 | **The upstream fix #30067 does not remove it** (Llama unchanged; Qwen3 halved) | Moderate | New | Medium | `m3_builds.md` |
| F4 | **Model dependence:** gemma-3-1b and Qwen2.5-0.5B never change a reply. gemma's arithmetic still varies (84.8% bit-identical) | **Strong** (the observation) | Mechanism known (near-ties) | Low–Medium | `m1b_models.md`, `m9_small_sm8750.md` |
| F5 | **Answers split only at near-ties:** probabilities jitter by about 0.01 nats on almost every token, and the split points have a median gap of 0.024 nats | **Strong** | Partly known (Fu et al., token probabilities on GPUs) | Medium | `m4_probs.md` |
| F6 | **The prompt drives the size of the noise:** short prompts nearly remove it (62% of probabilities identical vs 0.25%); padding brings much of it back | Moderate (SM8650) | New on NPU | Low–Medium | `m2_settings.md` |
| F7 | **Long answers vary more:** MMLU letters 0.4% of pairs; GSM8K working 12%, the final answer 3.5% | Moderate | Partly known | Medium | `m8_public.md`, `m8b_gsm8k.md` |
| F8 | **Benchmarks are unreliable:** identical GSM8K runs moved accuracy between 69% and 73%; about 15 runs per side are needed to resolve 1 point | Moderate (post hoc) | Partly known (cloud: Atil, Yuan); new on device | Medium–High | `m10_bench_reliability.md` |
| F9 | **"@" garbage bursts** (token 31) at 6 threads on v79: 42 of 1,000 calls, in bursts of 4–8; 0 at 1–2 threads. Without a grammar they would be silent garbage. **Gone with the wait patch** (0 of 200; post hoc) | Moderate (the bursts), **Weak** (the link to C9) | New | **High** if the link holds: one cause for both symptoms | `m9_llama100_sm8750.md`, `m9_wait_row_sm8750.md` |
| F10 | **Cold start:** the first one or two calls after a server start can differ, deterministically. Real but rare: 1 session in 6 at U4F settings; 0 of 5 in M9-18 | Weak (the rate) | New, minor | Low (it sets a method rule, M2) | `m9_loop_sm8750.md`, `m9_coldstart_sm8750.md` |
| F11 | **The agent absorbs most of it:** in 3,559 ticks, replies differed on 87, the published top cause changed on 7, right vs wrong never, state and escalation never. The belief-only rule is immune; the model-wins rule is not (13 ticks, 4 right-wrong) | **Strong** (m6, pre-registered) | Partly new (Khatchadourian: decision vs trajectory determinism, cloud, no cause) | **Medium–High**: the agent angle | `m5_decisions.md`, `m6_decisions.md` |
| F12 | **The CPU gives fixed answers within a boot, but a different fixed set after a reboot** (25 of 100 prompts; a third boot matched the first) | Weak (3 boots) | New, unexplained | Low until explained | `m1_repeat.md`, `m4_probs.md` |
| F13 | **The CPU and the NPU disagree with each other,** even for models stable on both (5–12 of 300 MMLU questions) | Moderate | Known in kind (precision differs) | Low | `m8_public.md` |
| F14 | **The operation checker on v75:** matrix multiply passes all 790 cases; 53 of about 2,600 attention cases are just outside tolerance | Moderate | Partly known (#26759) | Low–Medium | `m2_settings.md` addendum |
| F15 | **The phone (SM8735, v73): the NPU gives nonsense for every model and version,** while reporting success | Strong | **Known** (llama.cpp #29473, #31645; GenieX #1429) | Low: cite as a silent-failure example | `m1c_phone/README.md` |

---

## 5. Methods and negative results (for the methods section, or for other projects)

| # | result | strength | use |
|---|---|---|---|
| M1 | **The on-board fuel gauge cannot measure energy on these dev boards.** Full load on all 8 CPU cores moves it by +0.030 W (Shubham's probe); in our run every setting moved it by less than 0.01 W against 0.5 W needed, and the ratios changed sign. The battery is emulated ("Debug_Board"); there is no PowerStats service, so Perfetto has no power rails | **Strong** | Energy needs an external meter on the DC input. A warning for anyone using the TA's method on dev boards. `energy_fuelgauge_sm8750.md` |
| M2 | **Set aside 2 warm-up calls per server start** (the primary measure since M9-16) | adopted | Benchmark hygiene, from F10 |
| M3 | **Hash probe on the NPU: failed.** Scalar hashing made one prompt take more than 4 minutes, and the host's trace lines print only at `-lv 5` | negative | A lighter probe (output tiles only, host printing at info level) is still possible. `m9_cause_prereg.md` M9-19; data in `results/nd/m9_hash_sm8750/` |
| M4 | **Pre-registration with palindromic arm order and a pinned control** caught two false starts (an M9-8 analysis read on incomplete data; M9-9's control failing its rule) | method | Worth describing in the paper: it is why the cause chain is believable |
| M5 | **Board gotchas:** toybox `df` has no `-m`; `adb root` drops port forwards (use `su 0`); the lane log is overwritten at each start; board space is about 1 GB | practical | For the artifact appendix and for teammates |
| M6 | **The Hexagon SDK ships `libnative.a`, a C model of the HMX instructions** (`libnative_use_hmx_v1/v2`) | resource | It could test HMX store semantics on the laptop (C10) |

---

## 6. Hypotheses and open questions (not in the paper as claims)

| # | question | best current guess | how to test | time |
|---|---|---|---|---|
| H1 | Which instruction guarantees HMX store completion? (C10, X6) | a later HMX instruction, or a read-back that stalls until the store lands | `libnative` model on the laptop; or try candidates on the board, each pre-registered | ½–1 day |
| H2 | Why does the safe thread count differ by chip and model? (C11) | race window against per-thread column share | compute each thread's share per matrix shape; correlate with the curves | ½ day (laptop) |
| H3 | Are the "@" bursts the same race? (F9, X7) | likely: they vanished with the wait | 1,000+ calls with the real fix | with X6 |
| H4 | Is v75's fused-attention variation the same race? (C12) | plausible: fused attention also hands HMX output to HVX threads | the wait patch in the fused-attention path, on the SM8650 | ½–1 day of board time |
| H5 | Why do gemma and Qwen2.5 never change a reply? (F4) | no near-ties at their split points | probe their top-2 gaps (as in m4) | 1–2 h of board time |
| H6 | Why do CPU answers change across reboots? (F12) | thread affinity or core assignment changing the reduction order | pin affinity, reboot twice | ½ day |
| H7 | Why are cold-start outliers rare and fixed? (F10) | the first graph build or a VTCM state left after loading | many fresh sessions with tracing | low priority |
| H8 | Is it llama.cpp, or every runtime on this NPU? | the vendor runtime may use the same HMX store pattern | QNN/Genie on the same chip | 2–3 days |
| H9 | What does determinism cost in energy? | 3–4 threads cost little in time, so probably little in energy | an external meter | about 2 weeks away |

---

## 7. Results that may help elsewhere (Shubham's paper, the advisor, future work)

| result | where it helps | strength | evidence |
|---|---|---|---|
| The thread-count switch (X2) and the race (C9) | Shubham's NPU runs: run his one-word checks at 2–3 threads so his NPU numbers are repeatable (his A5 driver already uses 2 HVX threads) | Strong | §2, §3 |
| Benchmark noise (F8) and the warm-up rule (M2) | any NPU benchmark, including his reading test and scheduling study | Moderate | `m10_bench_reliability.md` |
| The "@" bursts (F9) | his FaultExplainer F3 run was invalid because of them (104 of 108 replies were "@") | Moderate | `m9_llama100_sm8750.md` |
| The fuel-gauge result (M1) | his energy plans, and the TA's method | Strong | `energy_fuelgauge_sm8750.md`; his `results/power_probe/` |
| His reading test, H5: **4-bit makes the one-word checker say "yes" to wrong cases more often** (Llama 3B: 0.921 vs 0.602 on the Mac; 0.944 vs 0.710 on the SM8650 NPU) | a quantisation-reliability result next to ours; A6 (Qwen 7B, Llama 8B) is running on the Mac now | Strong (his pre-registration) | `fieldmind-bc`: `reports/reading_test_prereg.md` |
| The agent's merge-rule result (F11) | the multi-agent design: belief-only merging is immune to model noise | Strong | `m6_decisions.md` |

---

## 8. Where the paper stands

- **13 Nov:** a solid workshop paper, borderline for MobiSys. The symptom was known, the cause unknown, and we had one
  switch.
- **Now: solid for MobiSys.** A pre-registered chain from symptom to root cause:
  > threads → the HMX path → the output copy → reading before HMX's store finishes

  Each step is an intervention, and the dead ends are ruled out. Add a near-free practical fix (X2, X4) and the
  agent-level consequences.
- **Main remaining weaknesses:**
  1. the mechanism is shown on one chip (C12);
  2. one runtime (H8);
  3. no real fix yet (X6);
  4. the instruction-level reason is inferred (C10).

---

## 9. What would make it very strong (ranked by value for the time)

| # | work | closes | time | effect |
|---|---|---|---|---|
| **1** | **The real fix (X6):** a completion wait at about 0% cost; 100% bit-identical **and 0 "@" over 1,000+ calls** | X6, F9, H1, H3 | 1–2 days | the systems contribution: "found and fixed, at no cost" |
| **2** | **The wait test on the SM8650, with Qwen3 too** (the matrix-multiply and fused-attention paths) | C12, H4 | ½–1 day of board time | the mechanism on 2 chip generations and 2 models |
| **3** | **A wait sweep: 0 / 1 / 5 / 10 / 30 / 100 µs** | C10 (partly) | about 2 h of board time | dose-response evidence; sizes the fix |
| **4** | **Upstream: a llama.cpp issue and PR** with the mechanism and the fix | external validation | ½ day, then the maintainers' response | "acknowledged or merged upstream" |
| **5** | **Close the loop:** GSM8K (or part of m6) with the fix, showing the accuracy swing and the changed decisions go away | F8, F11 | 1 day | a kernel fix becomes reproducible benchmarks and agents |
| **6** | **A second runtime (QNN/Genie)** on the same chip | H8 | 2–3 days | strong either way. If it varies: an NPU-wide property. If repeatable: a backend bug with a vendor contrast |
| 7 | A light direct observation (hash the output tiles only, read twice) | C10 | ½ day | shows the incomplete store directly |
| 8 | Energy against thread count (external meter) | H9 | about 2 weeks away | the trade-off engineers act on |
| 9 | Explain or drop the CPU per-boot claim | F12, H6 | ½ day | removes a weak spot |

**Suggested order before the abstract (27 Nov):**
1. Row 3, the wait sweep (the board is free).
2. Row 1, the real fix.
3. Row 2, the SM8650 test, when that board is connected.
4. Row 4, upstream.
5. Then rows 5 and 6.

Rows 1–3 take the paper from solid to very strong, in about 3–4 days.

---

## 10. Report index

The full list is in `reports/nd/INDEX.md`. The cause chain, in order:
- `m9_cause.md` (SM8650)
- `m9_cause_sm8750.md`
- the four thread reports
- `m9_loop_sm8750.md`
- `m9_master_sm8750.md`
- `m9_p1_sm8750.md`
- `m9_stage_sm8750.md`
- `m9_coldstart_sm8750.md`
- `m9_wait_row_sm8750.md`
- energy: `energy_fuelgauge_sm8750.md`
- every amendment: `reports/nd/m9_cause_prereg.md` (M9-1 … M9-20)

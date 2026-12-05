# Where the paper stands, what to run next, and how to merge the two tracks

*Written 2026-11-15, about 10:45, on branch `nd-paper`. For Gagan and Shubham.*
*Deadlines (checked on the official call today): abstract 27 Nov 2026, paper 4 Dec 2026, both 23:59 AoE, no extensions.
12 pages of main content. Review is single-blind.*

**How to read the numbers in this file**
- Every measured number comes from a report in `reports/nd/` (Gagan's track) or from the `fe-baseline` branch
  (Shubham's track). The report is named next to it.
- "Chance" and "odds" are my estimates, not measurements. They are there to help rank the work.
- All plant data is synthetic (boiler), simulated (TEP) or from a test rig (Cranfield). There are no energy numbers.
- M9-30 was still running when this was written (3 of 4 arms done).

---

## 1. The short version

1. **Gagan's track (nondeterminism) is a solid MobiSys submission today, with one real hole.** We can show where the
   variation enters and how to remove it on two chips. We cannot yet say why it happens. Three direct tests of our
   explanation failed this week.
2. **Shubham's track (what the small LLM does inside the agent) is careful work with honest negative results.** On its
   own it reads as a study of model behaviour, which is a weak fit for MobiSys. Parts of it make Gagan's paper stronger.
3. **Best plan, in my view:** one MobiSys paper with the nondeterminism work as the spine and Shubham's NPU results as
   its "consequences and contrasts" sections. Keep the rest of Shubham's work for a second, later paper. Section 7
   gives the outline and one alternative.
4. **The most valuable next runs are cheap.** Two of them need no new build (section 3.4, rows 1 and 2). They follow
   from this morning's result: single operations never vary, the whole model does.
5. **Three new ideas could lift the paper from "a bug study" to "a system"** (section 8). The best one is a load-time
   tuner that picks the largest safe thread count for each chip and model.

---

## 2. Our work so far, in simple words

### 2.1 The setting
- A phone chip (Snapdragon) has a neural processing unit, the NPU. We run small language models on it with llama.cpp,
  an open-source runtime.
- The NPU has two parts that matter here. **HMX** is the matrix unit that does the big multiplications. **HVX** is the
  vector unit; several HVX threads prepare data for HMX and copy its results out.
- We ask the model the same question many times with randomness switched off (temperature 0). The answers should be
  identical every time. "Bit-identical" means the model's output probabilities match exactly, bit for bit.
- "Pre-registered" means we wrote down the test and how we would read it before running it.

### 2.2 What Gagan's track found
1. **The same prompt gives different answers on the NPU.** For Llama 3.2 3B, 18% of repeated answer pairs differ, and
   47 of 100 prompts gave more than one answer (`m1_repeat.md`, `m9_llama100_sm8750.md`). On the CPU, 0%.
2. **It is not rounding precision, and not heat.** With one HVX thread the output is bit-identical on both chips.
3. **The number of HVX threads decides it.** More threads, less repeatable, on 2 chips and 2 models
   (the four `m9_threads_*` reports). At the default thread count almost nothing is bit-identical (0–6%).
4. **It is in one stage:** the step where several HVX threads copy HMX's results out (`m9_stage_sm8750.md`).
5. **A 100 microsecond wait before that copy removes it.** SM8750: 100% / 100%. SM8650: 100% / 99.85%
   (`m9_wait_row_sm8750.md`, `m9_wait_sm8650.md`). It costs 14–19% of the call time.
6. **On long prompts the same fault wrecks the reply.** Without the wait, 95 of 108 long replies were runs of "@"
   characters; with the wait, 0 of 108 (`m9_garbage_sm8750.md`, this morning).
7. **The newest llama.cpp still has it**, on both chips (`m9_master_sm8750.md`, `m9_master_sm8650.md`).
8. **Qualcomm's own runtime (Genie) does not have it** on the same chip: 20 of 20 prompts identical (Shubham, M9-S8).
   So it is a fault in llama.cpp's NPU backend, not in the chip.
9. **Using 3–4 threads instead of 6 avoids it at almost no cost** on the SM8750 (1.0–1.1× the time).
10. **In our agent the damage is small**, because the agent's code has the last word: in 3,559 ticks the top cause
    changed 7 times and right-versus-wrong never changed (`m6_decisions.md`). On a benchmark it matters more: identical
    GSM8K runs moved accuracy between 69% and 73% (`m10_bench_reliability.md`).

### 2.3 What we do not know: the reason
Our explanation was "the copy starts before HMX has finished writing". This week's tests:

| test | idea | result |
|---|---|---|
| read-back (M9-23) | read HMX's output before saying "done" | no effect (12.8% / 6.5%) |
| poll (M9-24) | say "done" only when HMX has overwritten a marker in every output vector | no effect (15.3% / 5.8%) |
| poll with a longer timeout (M9-27, P20) | check the poll was not giving up | it was not giving up |
| no overlap (M9-27, Q) | never copy while HMX runs the next job | no effect by the rule (53.9% / 30.9%) |
| operation map (M9-26, M9-30) | run each operation alone, 10 times | **0 of 4,814 small cases vary; the model-sized multiply does not vary either** (3 of 4 arms so far) |

So: a long enough wait fixes it; nothing that follows from our explanation does. Each timing change moves the rate
(5.8% unpatched, 25–54% with the patches), which fits a timing fault whose window we have not found. An older
post hoc result (C5 in `FINDINGS_MAP.md`: the non-pipelined loop varies just as much) had already hinted that overlap
was not the cause; M9-27 now confirms it with a registered test.

### 2.4 What Shubham's track found
1. **The small model mostly copies.** Given a ranked list written by the agent's code, Llama 3B picks line 1 in 91–99%
   of answers, and still 87–97% after the list is shuffled (`echo_replay.md`).
2. **It adds no accuracy.** With and without the model: Cranfield 0.524 / 0.524, TEP 0.475 / 0.477. None of 8 models
   beats the code's own first guess (best 0.419 against 0.401).
3. **The "4-bit makes it a yes-man" result turned out to be a decoding artefact.** The yes/no grammar allowed only
   lowercase words, while the model wanted to answer "Yes"/"No". Allowing both removed most of the gap
   (Mac +0.319 to +0.040; SM8650 NPU +0.234 to +0.080). He found this himself and withdrew the first reading.
4. **The model's own reading of evidence is real only on the synthetic boiler.** On TEP and Cranfield it is weak or at
   chance.
5. **On someone else's system (FaultExplainer) the 3B uses a leaked answer** in the prompt (+0.200, scored today);
   Qwen 7B is undetermined.
6. **Cost:** a one-word yes/no check is about 5× cheaper than a ranking call on the NPU (687 ms against 3,825 ms).
7. **For Gagan's track:** Genie is repeatable (M9-S8); the race and the 4-bit effect do not interact, and the race flips
   0.27–0.75% of one-word answers (A10); the speed disagreement with arXiv 2605.27435 is mostly a settings difference
   (#11); the boards' fuel gauge cannot measure energy.

---

## 3. Track G: nondeterminism on the NPU (Gagan, with Claude; SM8750 and the 24 GB Mac)

### 3.1 What is finished

| piece | state | report |
|---|---|---|
| the effect, 4 models, 2 chips | done | `m1_repeat.md`, `m1b_models.md` |
| thread curves, 2 chips × 2 models | done | four `m9_threads_*` reports |
| location: the output copy | done | `m9_stage_sm8750.md` |
| the wait fixes it, both chips | done | `m9_wait_row_sm8750.md`, `m9_wait_sm8650.md` |
| garbage on long prompts, and the wait removes it | done today | `m9_garbage_sm8750.md` |
| current llama.cpp still varies, both chips | done today | `m9_master_sm8750.md`, `m9_master_sm8650.md` |
| three cheap fixes, all "no effect" | done today | `m9_readback_`, `m9_poll_`, `m9_overlap_sm8750.md` |
| operation map, small shapes | done (partial) | `m9_opaudit_sm8750.md` |
| operation map with model-sized shapes (M9-30) | running, ends about 11:45 | – |
| agent decisions, benchmark noise | done | `m6_decisions.md`, `m10_bench_reliability.md` |

### 3.2 Honest review

**What is strong**
- A chain of interventions, each written down before it ran, with controls and both arm orders. Reviewers trust this.
- Two chip generations, two models, two llama.cpp versions.
- A fix that works on both chips and removes both symptoms (small probability jitter, and garbage replies).
- A vendor contrast: Genie is repeatable on the same chip.
- A free workaround people can use today (3–4 threads).
- A dramatic, easy-to-explain harm: 88% garbage on long prompts at default settings.

**What is weak, and what a reviewer will say**
1. **"You do not know the cause."** True today. `FINDINGS_MAP.md` section 1, line 2, still states the old explanation
   as fact. It must be rewritten before anyone reuses that text.
2. **"This is one bug in one open-source backend. File an issue."** Genie being clean makes this objection stronger,
   not weaker. The paper needs something that outlives the bug: a method, a tool, or a general lesson (section 8).
3. **"Your fix is a sleep."** It costs 14–19% and still let one odd call through in about 390 (`m9_sweep_sm8750.md`).
4. **"You cannot reproduce it outside the full model."** The operation map found nothing. That is a gap and also a lead
   (section 3.4, row 1).
5. **"Does it matter?"** For our agent, barely (7 of 3,559 ticks). For one-word checks, 0.27–0.75% of answers. The
   garbage result and the GSM8K swing are the answers to this; the GSM8K result is post hoc and should be rerun (#9).
6. **No energy number.** MobiSys lists energy first among its topics.
7. **The Genie comparison is thin:** 20 prompts, text only, and a different model file (Qualcomm's own quantisation).
8. **Related work has moved** (section 6). A journal paper from October already reports "numerical failures" on
   llama.cpp's Hexagon path and measures energy on retail phones.

**My estimate of the odds at MobiSys** (the 2026 rate was reported as 68 of 304, about 22%):
- as it stands: about 25–30%;
- with the cause found, or with one of the system ideas in section 8 built and evaluated: about 40–50%;
- with neither, but rows 3–6 below done well: about 30–35%.

### 3.3 Why the operation map matters
Run alone, even the model-sized Q4_0 multiply (4096 × 512 × 14336) gives the same bits 10 times out of 10 at
6 threads. Inside the model, every call varies. Two things differ inside the model, and neither has ever been tested:
- **Fused operations.** The backend merges operations before running them (a multiply with an add; several weight
  matrices sharing one input, as in the query/key/value projections). The single-operation test never runs these fused
  kernels. One switch turns fusion off: `GGML_HEXAGON_OPFUSION`.
- **Batched execution.** The backend sends up to 1,280 operations to the NPU in one batch, so operations run back to
  back with no gap. The single-operation test leaves a long gap between runs. The switch is `GGML_HEXAGON_OPBATCH`.

Both switches are already allowed by our runner (`bench/board.py`), and no report has ever used them.

### 3.4 What to run next (Gagan's side)

| # | work | why it helps | needs | time | my chance it gives a clear result |
|---|---|---|---|---|---|
| 1 | **Fusion and batch switches.** Arms: fusion off; each fusion kind alone (multiply+add, multi-weight multiply); batch size 1; default. 20 prompts × 5, both orders | Could name the kernel or the hand-off that carries the fault. May also be a free fix | SM8750, no build | 3–4 h | 40% that one arm reaches 99%; 80% that it narrows the search |
| 2 | **Move the wait.** One build where a switch chooses where the 100 µs goes: before the copy (today), after the copy, before the HMX job, at the end of each operation, once per batch | Tells us what the wait is really waiting for | 1 build (20 min), SM8750 | 3 h | 60% informative; 30% it pins the cause |
| 3 | **The free setting at scale.** 3 and 4 threads: 1,000 calls for bit-identity, plus the 108 long prompts for garbage | Turns "use fewer threads" into a tested recommendation with a cost | SM8750, no build | 4–5 h | 75% |
| 4 | **#9: GSM8K with the fix** (the wait, and 3 threads). Do identical runs stop swinging between 69% and 73%? | Shows that fixing the kernel fixes the benchmark. Replaces a post hoc result | SM8750 | 1 day | 80% |
| 5 | **The GPU on the same chip.** llama.cpp's OpenCL backend is already in our package. Same 20 prompts × 5 | Completes the picture: CPU, GPU, NPU with llama.cpp, NPU with Genie | SM8750 | 2 h | 70% (the model may not load) |
| 6 | **Upstream issue** (draft exists: `UPSTREAM_ISSUE_DRAFT.md`). State what is known and what is not. Review is single-blind, so filing does not break anonymity | Outside confirmation; a maintainer may know the cause | Gagan files | ½ day | 30–40% of a useful reply before 4 Dec |
| 7 | **Replay the model's real operation list** in the repeat harness (the fused kernels, the real shapes, back to back) | Reproduces the fault outside the model, then bisects it | Mac work, then SM8750 | 1–2 days | 50% |
| 8 | **Device state.** Default threads with the chip cool and hot, with and without CPU load, in each power mode | A phone-specific result: the same phone answers differently when hot or busy. We have one weak data point (C3) | SM8750 | 1 day | 50% for a clear relation |
| 9 | **Energy.** Our boards cannot do it: I checked today that the SM8750 board has no power-telemetry zones (`/sys/class/powercap` is empty). A retail phone (Xiaomi 14 or 15, OnePlus 15) has them, as arXiv 2607.05475 shows. Or the external meter | Energy per call against thread count: the trade-off engineers act on | a retail phone or the meter | 1 day once we have it | depends on getting the hardware |
| 10 | Predict the safe thread count from matrix shapes (#3) | explains why chips and models differ | Mac | ½ day | 30% |

**Suggested order:** 1 and 2 first (cheap, and they attack the main hole). Then 3 and 4 (they hold whatever the cause is).
5 and 6 fit in gaps. 7 only if 1 and 2 leave the cause open. Drop the per-boot CPU claim (F12) from the paper; it is
weak and unexplained.

---

## 4. Track S: what the LLM does inside the agent (Shubham; SM8650 and his laptop)

### 4.1 What is finished
- Copying and no accuracy gain: 3 plants, 8 models, shuffled lists (`echo_replay.md`, `echo_causes_e5_e8.md`).
- The 4-bit study, 6 models, 3 platforms (`echo_4bit_prereg.md`).
- The reading test and its amendments A2–A10 (`reading_test_prereg.md`), including the grammar finding and its fix.
- FaultExplainer, an outside system: 9 cases on the NPU, 90 new cases on the Mac (scored today).
- For the shared paper: Genie (M9-S8), the SM8650 runs of M9-22 and M9-13, #11 (speed), #12 (A10), the fuel-gauge probe.

### 4.2 Honest review

**What is strong**
- The method. Held-out sets, bootstrap intervals, thresholds fixed in advance, and negative results reported as
  negative. Withdrawing his own headline result (A8) is the best evidence of that.
- "The model adds nothing over the code's first guess" is a clear, useful and uncomfortable result.
- The grammar finding has a symptom, a cause and a fix, measured on the NPU.
- Results hold on an outside system, not only on our agent.

**What is weak, and what a reviewer will say**
1. **"This is about how small LLMs behave, not about mobile systems."** Most runs are laptop replays. The NPU appears
   as a place where the model runs, not as the subject.
2. **"The agent is your own design, and one plant is synthetic."** The copying may say more about the prompt than about
   on-device agents. His FaultExplainer result partly supports this: there the model does not copy line 1.
3. **"The headline changed."** The 4-bit effect is now mostly a grammar artefact, is specific to Llama 3B, and is not
   specific to the NPU (A9c).
4. **No system is built.** The natural one is "do not call the model when the code is already confident", with the
   time saved measured on the board.
5. **No energy number**, the same as Gagan's track.

**My estimate of the odds:** as a stand-alone MobiSys paper, about 10–15%. As a workshop paper, or at a venue about
language models or dependable AI, good.

### 4.3 What to run next (Shubham's side)

| # | work | why it helps | needs | time | my chance |
|---|---|---|---|---|---|
| 1 | **Rerun the SM8650 operation map** with the fixed harness (M9-S6c2, already registered) | the map on two chips | the package from Gagan (AirDrop) | 3–4 h | 90% it runs; expect "nothing varies", as on the SM8750 |
| 2 | **Fusion and batch switches on the SM8650** (the twin of 3.4 row 1) | the same test on the second chip | SM8650, no build | 3 h | as row 1 |
| 3 | **Genie, made solid.** 100 prompts × 5, and the 108 long prompts (does Genie ever produce garbage?) | closes weakness 7 of Gagan's track | SM8650 | ½ day | 80% |
| 4 | **Genie with the one-word check** | is the grammar effect a llama.cpp matter or a model matter? | SM8650 | ½ day | 60% (Genie may not support grammars) |
| 5 | **"Skip the model" gate, measured on the board.** Call the model only when the code's top two cases are close. Report time saved per tick and accuracy | turns "the model adds nothing" into a system result with a number | SM8650 | 2 days | 70% |
| 6 | **Short reports** for NPU timing (F11) and for "the agent hides the variation because the model copies" (Q6). Both rest on session analysis today | makes two paper claims citable | laptop | ½ day | 95% |
| 7 | GPT-4o on FaultExplainer (A5, registered) | an upper reference for the leak test | cloud calls: money and Gagan's OK | ½ day | 80% |

---

## 5. Who does what, so nothing is done twice

| area | owner | note |
|---|---|---|
| Anything on the SM8750 | G | this session of Claude is the main one; the other session builds spares only |
| Anything on the SM8650 | S | G reads the nd results that S pushes |
| Builds of llama.cpp patches (Docker) | G's Mac | packages go to S by AirDrop, with a checksum on the task board |
| Cause tests (switches, wait placement, replay) | G designs and registers; S runs the SM8650 twin | same arms and readings on both chips |
| Genie | S | |
| Agent-LLM tests (copying, reading, grammar, FaultExplainer) | S | G's Mac runs his handoffs and pushes raw rows unscored |
| Upstream issue | G drafts, Gagan files | |
| Energy | open | needs a retail phone or the meter |
| Paper text | section 7 | |

**Rules that already work and should stay:** claim on `paper_nd/TASKS.md` before starting; register before the first
call; push results as they exist; never score the other side's runs.

**Three overlaps to watch**
1. **Amendment numbers.** Two sessions collided on M9-27 last night. From now on, take the next free number from the
   end of `m9_cause_prereg.md` after a pull. M9-28 and M9-29 are used by a withdrawn block. The next free one is M9-31.
2. **Garbage on FaultExplainer.** Both sides have run it (S on 13 Nov, G as M9-25). M9-25 is the registered one; cite it.
3. **Energy.** Both sides have a fuel-gauge report. They agree. One paragraph in the paper, not two.

---

## 6. Related work, checked today

| work | what it says | what it means for us |
|---|---|---|
| **"Is Your NPU Ready for LLMs?"**, Cai et al., ACM POMACS, arXiv 2607.05475 | 4 phones (SM8650, SM8750, SM8850), 5 runtimes. Genie is far faster than llama.cpp on the NPU. Some llama.cpp NPU results are "numerical failures". Energy read from the phones' own power counters | **Must cite.** It does not measure run-to-run variation. Its "numerical failures" could be our garbage bursts (idea 8.4). Its energy method needs a retail phone |
| **"When NPUs Are Not Always Faster"**, arXiv 2605.27435 | SM8650, llama.cpp; says the CPU can beat the NPU on prompt reading | Shubham's #11 explains most of the gap by settings; the CPU is never faster in our runs |
| **llama.cpp issue #26759** | an HMX queue race in fused attention on the SM8650; a patch fixed part of it; closed by a bot with no maintainer reply | Closest prior report. It shows the push/pop pattern can go wrong, and that issues there can die unanswered |
| **A fork (hyeons-lab/cera, PR #540)** | "the HMX path is racy below 8 on a v79"; they refuse to use HMX for small row counts | Independent sign of an HMX race on our chip, with a different trigger |
| **Thinking Machines blog (2025)** | on GPUs, a fixed-shape kernel is repeatable; batching causes variation | Our operation map agrees for single kernels. Our model-level result does not: the variation appears with batch size 1 |
| Atil et al. (2408.04667), Yuan et al. (NeurIPS 2025) | cloud and GPU variation at temperature 0 | cite for the symptom; neither gives a cause on a phone |

I found **no paper that measures run-to-run variation of a language model on a phone NPU**. That claim is still ours.

---

## 7. How to merge the two tracks

### 7.1 Recommended: one paper, nondeterminism as the spine

**Working title:** *Same Prompt, Different Answer: Silent Faults of LLM Inference on a Phone NPU*

| section | pages | content | from |
|---|---|---|---|
| 1 Introduction | 1 | temperature 0 is not repeatable on the NPU; on long prompts it returns garbage; nothing reports an error | G |
| 2 Background and setup | 1 | HVX, HMX, llama.cpp's backend; boards; how we register tests | G, S |
| 3 How often, and how bad | 2 | repeat rates, 4 models, 2 chips; garbage 95 of 108; GSM8K swing; current llama.cpp | G |
| 4 Where it comes from | 3 | threads, the copy stage, the wait, what does not fix it, the operation map, **Genie is clean** | G, S (Genie, SM8650 twins) |
| 5 Fixing it | 1.5 | safe thread count (and the tuner, if built), the wait, costs | G |
| 6 What it does to an on-device agent | 2 | the agent hides it **because the model copies** (S's copying result explains G's 7-of-3,559); it does not interact with 4-bit (A10); an outside system breaks (FaultExplainer garbage) | S, G |
| 7 Other silent faults we met | 1 | the lowercase grammar that flips yes/no at 4-bit, with its fix; model files that silently run on the CPU; the fuel gauge that does not follow load | S, G |
| 8 Related work, limits | 0.5 | section 6 above; no energy | both |

**Why this is stronger than either track alone**
- Shubham's copying result answers the reviewer question "why did the agent not notice?" with data.
- Gagan's race gives Shubham's NPU measurements a systems cause and a fix.
- Section 7 shows a pattern: several faults on this stack change answers and report success. That is a lesson that
  outlives the single bug.

**What it costs:** most of Shubham's reading-test work does not fit in 12 pages. It becomes his own later paper
(section 7.3).

### 7.2 Alternative: a broader study paper

**Working title:** *Can You Trust an Answer from a Phone NPU? Silent Failure Modes of On-Device LLM Agents*

Equal weight to three layers: the kernel race, decoding with quantisation, and the agent that copies. Each gets a
symptom, a cause, a fix and a cost.
- **For:** uses more of both tracks; fits the call's "experience with mobile systems" topic.
- **Against:** three half-depth stories in 12 pages. The copying layer is not about the NPU. I would rate it below 7.1
  unless the cause of the race stays open; then breadth may serve us better than depth.

### 7.3 Shubham's second paper
Copying, the reading test, the grammar artefact and FaultExplainer, with the "skip the model" gate as its system. A
workshop at MobiSys 2027 or a venue on language-model evaluation or dependable AI. It needs no new idea, only the gate
(4.3 row 5) and a wider set of agents.

---

## 8. New ideas close to our work

| # | idea | what we would build or run | why reviewers would like it | time | my chance |
|---|---|---|---|---|---|
| 8.1 | **A load-time tuner for the safe thread count.** When a model loads, run a short repeat test at each HVX thread count and keep the largest count that is bit-identical | about 100 lines in the server or a wrapper; evaluation on our 4 curves, the garbage test and GSM8K; report the start-up cost | It turns the finding into a system: repeatable output with no kernel fix, on any chip and model. Our curves show the safe count differs (1, 3, 3 and 4), so a fixed setting is wrong | 2–3 days | 70% |
| 8.2 | **A repeatability check for NPU runtimes.** The repeat harness, the model replay (3.4 row 7), the thread sweep and the both-orders protocol, as one tool. Run it on llama.cpp (CPU, GPU, NPU) and Genie, on 2 chips | mostly packaging of what exists, plus the replay | A method others can run. The paper stops being about one bug | 4–6 days | 60% |
| 8.3 | **Does the phone's state change the answer?** Variation rate against temperature, CPU load and power mode | 3.4 row 8 | Specific to phones; easy to explain | 1 day | 50% |
| 8.4 | **Are the "numerical failures" in the POMACS paper our fault?** Take one of their failing models (Qwen2.5-7B or Phi-3.5-mini, 4-bit) and run it at 6 threads, at 3 threads and with the wait | 1 model download, 3 arms | If the wait or 3 threads fixes it, we explain a failure another group published | 1 day | 30%; they suspect an out-of-bounds read, a different cause |
| 8.5 | **Run twice and compare, as a fault alarm.** Two runs that disagree mean the reply is suspect. Measure how much garbage and how many flipped answers this catches, and its cost | analysis of data we have, plus one run | A cheap safeguard for apps that cannot change the runtime | 1 day | 60% |
| 8.6 | **A merge rule the noise cannot move.** Our agent's "code has the last word" rule was immune; the "model wins" rule was not. Test both rules on public tasks | replay of existing runs | A design rule for agents on noisy hardware | 1–2 days | 50% |

**My pick:** 8.1, with 8.3 as its motivation and 8.5 as a small extra. Together they answer the two hardest reviewer
lines ("it is just a bug" and "your fix is a sleep"), and they do not depend on finding the cause. 8.2 is the better
long-term contribution but is tight for 4 Dec.

---

## 9. A possible calendar

| dates | Gagan's side | Shubham's side |
|---|---|---|
| 15–16 Nov | M9-30 report; fusion and batch switches; wait-placement build and run; rewrite section 1 of `FINDINGS_MAP.md` | operation-map rerun; fusion and batch switches on the SM8650; reports for F11 and Q6 |
| 17–19 Nov | 3–4 threads at scale; GSM8K with the fix; GPU arm; build the tuner (8.1) | Genie made solid; Genie one-word check |
| 20–23 Nov | evaluate the tuner; device-state runs (8.3); upstream issue filed (if Gagan agrees) | "skip the model" gate on the board; SM8650 twin of the tuner evaluation |
| 24–27 Nov | abstract and title registered; figures | sections 6 and 7 drafted |
| 28 Nov – 4 Dec | writing only; no new experiments after 30 Nov | writing; artifact notes |

---

## 10. Decisions needed from Gagan

1. **One paper or two?** I recommend 7.1.
2. **Build the tuner (8.1)?** It is the cheapest way to add a system contribution.
3. **File the upstream issue now,** saying plainly that the cause is open? I recommend yes.
4. **Can we borrow a retail Snapdragon phone,** or is the meter coming? Without one there is no energy number.
5. **Money for GPT-4o calls** on Shubham's FaultExplainer test.
6. **AirDrop** `~/nd-m3-build/pin-6afix-63ec5dac9-pkg.tar.gz` to Shubham. His operation-map rerun waits on it.

---

## 11. What I could not verify

- **The odds.** They are my judgement. The 22% acceptance figure comes from one author's post, not from the conference.
- **Whether fusion or batching carries the fault.** It is a lead from the operation map, untested.
- **The POMACS paper's last quarter.** I read about four fifths of it; its statement that llama.cpp's multiply does not
  use HMX does not match our pinned build and probably describes another version.
- **Shubham's numbers.** I copied them from his reports and commit messages on `fe-baseline`. I did not recompute them.
- **Power counters on the SM8650 board.** I checked only the SM8750.

## 12. What the MobiSys main track accepts (added 11:30, from the 2026 public reviews)

I read the public review summaries on the MobiSys 2026 accepted-papers page (the first 31 papers; the page is long).

**Two kinds of paper get in**
1. **A system built on an insight about the workload, with a large measured gain.** "Act Before It's Too Late" (GPU
   frequency control for LLM inference, over 40% power saved; praised for "a system-level perspective" with no model
   change). FBLayout (2.2–5.7× faster fine-tuning on mobile GPUs). Agent-X ("design is grounded in a clear understanding
   of the agent workload"). KVSwap.
2. **A study that makes something hidden visible, explains it deeply, shows how widespread it is, and shows the
   consequences.** "Analysis of Always-Listening Services on Android" ("makes previously hidden aspects ... observable").
   "Fragile Deliveries" (reviewers "appreciated the deep explanation ... and the comprehensive evaluation of the
   prevalence"). GeoTwins (scale and care; the reviewer warns it "is fundamentally a measurement study" and that claims
   must be "tied more directly to the empirical findings").

**What reviewers push back on:** one platform only (KVSwap was tested on a Jetson alone), robustness, and unclear
motivation. None of these 31 papers targets a phone NPU.

**The "Phase Matters" paper (arXiv 2606.27906)** was published in the MobiSys 2026 **workshops** (6 pages), not the
main conference. That is a different bar: one device, one model, no system.

**Where our paper sits against the second template**

| what reviewers praised | ours today | gap |
|---|---|---|
| hidden behaviour made visible | yes: temperature 0 is not repeatable; garbage with no error | – |
| deep explanation | located to one stage; a wait removes it | **the cause** |
| prevalence | 2 chips, 4 models, 2 llama.cpp versions | **wider: more models, a third chip, other runtimes** |
| consequences | 88% garbage on long prompts; GSM8K swing; agent decisions | GSM8K rerun (#9) |
| a countermeasure | fewer threads; the wait | **the tuner (8.1)**, which also makes it a paper of the first kind |

**One change to the plan:** prevalence deserves more weight than section 3.4 gave it. Add a cheap sweep: 6–8 common
4-bit models × the chips we have (SM8750, SM8650, and the v73 phone in its working setting), at the default thread count
and at the safe one. About 15 minutes per model and setting.

Source: https://sigmobile.org/mobisys/2026/accepted_papers/ and https://arxiv.org/abs/2606.27906

## Sources
- MobiSys 2027 call for papers: https://www.sigmobile.org/mobisys/2027/call_for_papers/
- Cai et al., "Is Your NPU Ready for LLMs?": https://arxiv.org/abs/2607.05475
- "When NPUs Are Not Always Faster": https://arxiv.org/abs/2605.27435
- llama.cpp issue #26759: https://github.com/ggml-org/llama.cpp/issues/26759
- hyeons-lab/cera PR #540: https://github.com/hyeons-lab/cera/pull/540
- Thinking Machines, "Defeating Nondeterminism in LLM Inference": https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/
- MobiSys 2026 accepted papers: https://sigmobile.org/mobisys/2026/accepted_papers/

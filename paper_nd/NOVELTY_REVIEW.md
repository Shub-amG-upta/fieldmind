# What is new, what is known, and is this a strong paper? (honest review, 2026-11-13)

**Scope.** Every claim the draft makes, checked against published papers and public issue reports. The searches ran on
2026-11-13, adding to the 2026-11-05, 11-09 and 11-12 searches in `outline.md`.
- **Read in full:** Schlögl et al. (NeurIPS 2023) and Hao et al. (EuroSys 2026), from the PDF text.
- **Read from the arXiv HTML:** Cai et al. (2607.05475), Yuan et al. (2506.09501) and Khatchadourian (2601.15322).
- **Seen only as an abstract, listing or secondary write-up, marked `[abstract]`:** the rest. These must be read in full
  before we cite them for a specific claim.

Our own numbers come from the reports in `reports/nd/`.

---

## 1. Bottom line

1. **The phenomenon itself is not new.** "The NPU gives different logits for the same prompt" has public reports already:
   - llama.cpp #29977 (v81, closed by #30067);
   - llama.cpp #26759, at kernel level on v75, the same chip as ours.

   GPU nondeterminism at temperature 0 is well studied. We cannot claim to be the first to see it.
2. **Four things are new, as far as these searches show:**
   - **(a)** a controlled, answer-level measurement on mobile NPUs (2 Hexagon generations, 4 models, CPU control,
     batching ruled out by design);
   - **(b)** the finding that the variation follows the *HVX thread count* at a fixed shape and a single request. That
     contradicts the GPU literature's claim that fixed-shape forward passes repeat exactly;
   - **(c)** a cheap fix with a measured cost (2 threads: 1.26–1.36× latency on v79);
   - **(d)** a level-by-level trace of how far the variation reaches an agent's decisions, under different merge rules.
3. **Strength today:** a good workshop paper, and a borderline MobiSys main-track paper. For a strong MobiSys paper we
   need three things:
   - the mechanism at source level (why 2 threads repeat and 6 do not);
   - evidence that this is not just one open-source backend's bug: a second runtime (Qualcomm QNN/Genie), or the current
     llama.cpp;
   - the thread sweep (running tonight) showing a relation, not a single switch.

   Energy and a second agent task would make it clearly strong. Section 5 has the plan.

---

## 2. Claim by claim

Legend:
- **Overlap: high** means the same finding is published.
- **Medium** means a close finding exists in a different setting.
- **Low** means nothing close was found.

### C1. At temperature 0, the same request gives different replies on the NPU, never on the CPU (Sections 4.2, 4.6)

**Ours:**
- Llama 3.2 3B: 17.8% of reply pairs differ, and 47/100 requests vary.
- Qwen3-1.7B: 10.7% of pairs, 32 requests.
- gemma and Qwen2.5: 0 on v75.
- CPU: 0 within a boot.
- Setting: `-np 1`, `cache_prompt` false, and restart adds nothing.
- v79: Llama varies on every request's log-probabilities.

**Closest prior work:**
| work | setting | what it found | overlap |
|---|---|---|---|
| Atil et al., arXiv 2408.04667 (v5) | cloud APIs, T=0 | up to 15% accuracy variation across identical runs | medium: same symptom, cloud, no cause |
| Yuan et al., NeurIPS 2025 (2506.09501) | A100/L40S, vLLM/HF | outputs change with batch size, GPU count and GPU type. Their std is *across configurations*, "not across repeated runs of the same configuration" | medium: different variable (configuration, not repeat) |
| Thinking Machines blog (Sep 2025) `[secondary]` | vLLM on GPU | the cause is batch-size dependence; fixed-shape kernels are "run-to-run deterministic"; 80 unique completions out of 1,000 | **contradicted by us** (see C2) |
| Fu et al., 2601.06118 (IEEE TC 2026) `[abstract]` | GPUs; the full paper reportedly includes Huawei Ascend NPUs | token-probability variation, largest for p in 0.1–0.9 | medium: closest "NPU" measurement, but data-centre, and the abstract blames concurrent processes |
| Schlögl et al., NeurIPS 2023 | 75 CPU/GPU platforms, CNNs | CPU outputs differ *across* platforms (SIMD, core count) but are deterministic per platform; GPU nondeterminism comes from per-session convolution autotuning; they "rule out race conditions" | medium: closest cause study, but no LLMs, no NPU, and their CPU/GPU causes differ from ours |
| llama.cpp #29977 → PR #30067 | v81, Qwen3.5-4B | logits "differ from run to run"; blamed on stale-cache memory copies; fixed with DMA copies | **high for the symptom**. We tested the fix: Llama's variation is unchanged (m4) |
| llama.cpp #26759 (Aug 2026) | **v75 / SM8650, as ours** | HMX fused attention gives nondeterministic wrong results in the operation checker; part traced to a queue race; PR #27042 fixed part of it | **high for the v75 location** (see C2) |

**Verdict:** the symptom is known. The new part is the measurement:
- answer level, not logits or operation-checker output;
- a CPU control on the same file;
- batching excluded by design;
- 4 models on 2 generations;
- the reply/probability distinction (gemma).

We must cite #29977 and #26759 prominently and say plainly that the symptom was reported before.

### C2. The cause is how the NPU splits work across HVX threads, not numeric precision (Section 5)

**Ours:**
- **One HVX thread:** 100% bit-identical on v75 and v79.
- **Two threads:** 100% on v79 (Llama, Qwen3, gemma), at 1.26× (Llama) and 1.36× (Qwen3) latency.
- **Where it sits:**
  - on v75, mostly in HMX fused attention (`-fa off` and `FA_SELECT=1` leave 18/20 prompts repeatable);
  - on v79, in the HMX matrix multiply (`MM_SELECT=1` removes it, `-fa off` does not, for Llama).
- **What does not cause it:** the upstream copy fix (#30067) and server restarts.

**Prior work:**
- **Thinking Machines `[secondary]`:** at a fixed shape with no atomics, the forward pass repeats exactly, so batching is
  the cause. Our setting has a fixed shape and one request, and it still varies. **That is the one real conceptual
  contribution:** the "fixed shape ⇒ run-to-run deterministic" assumption fails on this NPU backend.
- **Schlögl et al.:** core count sets the *aggregation order* on CPUs, but per platform it is fixed, so outputs are
  deterministic. They found no race-driven variation. Ours is the case they did not see: the order changes *between calls*
  on the same platform.
- **#26759:** already blamed a *queue race* in HMX fused attention on v75. **So our v75 localisation reproduces a public
  report.** What is new is that:
  - the variation persists after its fix (#27042 is in our build);
  - on v79 it sits in matrix multiply instead;
  - it is controlled by the thread count;
  - it shows at the answer level.
- **No paper or issue found reports `GGML_HEXAGON_NHVX` as a determinism switch.** #30720 uses `NHVX=1` but for a
  *deterministic* corruption on v73.

**Overlap:** medium. The v75 kernel is known; the thread switch, the v79 location and the answer-level control are not.

**Weakness that a reviewer will find (the TA's point in another form):** "You turned a knob; you did not explain the
mechanism." We show *where* the variation sits, not *why*: which reduction, which ordering, and why 2 threads repeat when 6
do not. Fixing this needs a source-level reading of the HTP matrix-multiply and fused-attention kernels: how rows or blocks
are split across HVX threads, whether partial results are accumulated in completion order, and how the HMX unit is shared
between threads. **It is laptop work and the most important missing piece.**

### C3. Temperature raises the variation of the default setting, but does not decide it (M9-5)

**Ours:**
- 6 threads, cool chip: 67.8% bit-identical.
- 6 threads, hot: 0.2–11.9%.
- 2 threads at about 80 °C: 100%.

**Prior work:** nothing found that links chip temperature to run-to-run variation. Cai et al. (2607.05475) state that "no
thermal throttling occurred" and report output determinism nowhere.

**Overlap:** low. **Novel but thin:**
- one arm per condition;
- temperature confounded with clock frequency (DCVS);
- start temperature 75.7 °C instead of the planned >80 °C.

The plausible story is that heat changes the clocks, which changes thread timing, which changes the order. It is a
hypothesis, not a result. Either keep it as a short, plainly labelled observation, or run it again with the clocks pinned
(the HTP DCVS power mode, PR #30423 `[check]`) so heat and clocks separate.

### C4. Replies change at near-ties; probabilities jitter by about 0.01 nats; long replies vary more (m4, m8, m8b)

**Ours:**
- split margin median 0.024 nats, against a baseline of 2.08;
- MMLU one-letter answers: 0.38% of pairs differ;
- GSM8K: 11.8%;
- gemma on v79: probabilities vary at 15% of positions, replies never.

**Prior work:**
- **Yuan et al.:** "a flip occurs only when the variation exceeds the top-1/top-2 gap"; reasoning models are worse.
- **Fu et al. `[abstract]`:** variation concentrates at p in 0.1–0.9.
- **"Same Text, Different Prediction" (NeurIPS 2026, classifiers) `[abstract]`:**
  - labels flip in 30.6% of cases with a top-two margin below 0.01;
  - **"label stability conceals score instability"**, which is exactly our gemma observation;
  - its recommendation is to monitor probabilities, not only labels, "for reliable on-device classification".

**Overlap:** high. **This is supporting material, not a contribution.** Present it as "the mechanism matches the GPU
literature", cite those papers, and keep it short.

### C5. A single benchmark pass is unreliable on the NPU (m10, post hoc)

**Ours:**
- two passes of the same NPU configuration differ by up to 4 GSM8K points;
- a single NPU vs CPU comparison has the wrong sign in 6/100 pairings;
- about 15 passes are needed to resolve 1 point.

**Prior work:**
- Atil et al.: up to 15%, argues for confidence intervals.
- Madaan et al. 2406.10229 (seed variance).
- "Do Repetitions Matter?" 2509.24086.
- ReasonBENCH 2512.07795 (30 runs; the winner wins only 77% of head-to-heads) `[abstracts]`.

**Overlap:** high in general. The one new angle is the target audience: mobile NPU papers report single-pass accuracy or
perplexity for NPU against CPU. Cai et al. compare configurations with "at least three trials" for *throughput* only. Our
point is narrow: a single-pass NPU-vs-CPU accuracy comparison is inside the noise. Keep it to one paragraph, labelled post
hoc.

### C6. How far the variation reaches an agent's decisions depends on the merge rule (m5, m6)

**Ours, m6 on new episodes:**
- **Replies:** differ on 87/3,559 ticks.
- **Published top cause:** differs on 7 ticks (2 incidents).
- **Right vs wrong:** differs on 0 ticks.
- **State, escalation and facts:** differ on 0 ticks.
- **Replayed under the `model` rule:** 13 ticks, with 4 right↔wrong flips.
- **`belief_only`:** 0 (it takes no model input, so this is a direction check).

**Prior work:**
- **Khatchadourian, 2601.15322:** cloud and Ollama, T=0, no cause traced. Separates "decision determinism" (68–100% of
  cases) from "trajectory determinism", and shows decisions can match when trajectories do not. It does not trace the
  variation through a validation or aggregation layer.
- **Yagubyan, 2605.28840:** tool-calling consistency, cloud, temperature 1.
- **2601.10338 (agent skills security):** uses pattern matching as the primary signal and the LLM only to refine, a
  design choice like our belief-first rule. It does not measure it.

**Overlap:** low-medium. Tracing hardware-caused variation through fixed levels (text → rank-1 → published cause → right
or wrong → state), and replaying 5 merge rules on the same recorded answers, was not found elsewhere.

**Weaknesses:**
- one synthetic domain and one agent;
- the counts are tiny (2 incidents is not a distribution);
- the winning design, belief first, is ours, so it reads as self-serving unless a second system shows the same.

A reviewer will ask: "Is this general, or is your agent built to absorb it?"

### C7. The CPU is fixed per boot but changes across boots (Section 4.5)

**Ours:** after a reboot, 25/100 requests give a different but stable reply; a third boot matches the first exactly; the
log-probabilities shift by about 0.004 nats.

**Prior work:** Schlögl et al. found CPUs deterministic per platform. Nothing found on boot-to-boot changes.

**Overlap:** low. **Novel, but unexplained,** which makes it risky.
- **Candidates, untested:**
  - which big.LITTLE cores the threads land on;
  - a load-time kernel choice (repacking);
  - memory alignment.
- **Rule:** an explanation must not be written until one is tested (CLAUDE.md, "Explanations are claims").
- **Options:**
  - investigate: pin CPU affinity, reboot, compare;
  - or present it only as "the CPU control is per boot", which still matters, because it weakens the clean "CPU =
    deterministic" contrast.

### C8. Failure bursts: degenerate "@" tokens on v79, far-off calls on v75 (Sections 4.6, m4)

**Ours:**
- v79: 42/1,000 default calls fail in bursts, and 0 with 1 or 2 threads; F3's long prompts give a persistent "@" state.
- v75: 1.0–1.4% of calls have the whole distribution far off.

**Prior work:**
- **Cai et al.:** more than 1,000 perplexity failures in llama.cpp's Hexagon path, traced to an out-of-bounds DMA read,
  while CPU and GPU are fine.
- **#30720:** deterministic corruption on v73.
- **#29473:** v73 HMX returns infinite values.

**Overlap:** medium. Hexagon correctness bugs are public. Ours are *intermittent* and removed by the same thread setting,
which ties them to C2. That link is the interesting part, and it is untested beyond the counts.

### C9. The phone with a broken NPU (Section 4.7)
- **Matches:** #29473.
- **Novelty:** none.
- **Value:** a warning anecdote only. One or two sentences.

### C10. The thread-count sweep (M9-8, running tonight)

**Prior work:**
- Cai et al.: the *host CPU* thread count changes NPU throughput and energy ("best … with the smallest CPU thread count").
  That is a different knob.
- Hao et al. (EuroSys 2026): HVX threads only for speed.

**Overlap:** none for determinism. If the sweep shows a threshold or a graded relation, it is the paper's best figure:
repeatability against thread count, with speed on the same axis.

---

## 3. What is genuinely new, ranked by strength

| rank | contribution | evidence today | risk |
|---|---|---|---|
| 1 | Fixed shape and single request still vary on a mobile NPU; the HVX thread count is the switch; 2 threads fix it at 1.26–1.36× | strong: 2 generations, 3 models at 100% with 2 threads, pre-registered | could be a bug in one backend; mechanism not explained |
| 2 | How far it reaches agent decisions depends on the merge rule | medium: 3 runs × 18 episodes, replay of 5 rules | one system, tiny counts, our own design |
| 3 | Where it sits differs between generations (fused attention on v75, matrix multiply on v79) | medium: 20 prompts per arm | v75 part repeats #26759 |
| 4 | Heat raises the default's variation; the switch holds hot | weak: 1 arm each | clocks confounded |
| 5 | CPU per boot | weak: 3 boots | unexplained |
| — | near-ties, benchmark noise, the broken phone | known | supporting only |

---

## 4. What a MobiSys reviewer will say, and whether we can answer

1. **"This is floating-point non-associativity; everyone knows."**
   - **The answer:** non-associativity explains why a *different order* gives different bits. It does not explain why the
     order changes *between identical calls at the same shape*, which the GPU literature says does not happen.
   - **We show that it does here, and which knob controls it.**
   - **Partial for now:** without the source-level mechanism this answer is half done.
2. **"Is this an NPU property or a llama.cpp bug?"**
   - **Today we cannot answer;** this is the biggest threat. All our NPU data comes from one open-source backend at one
     pinned commit.
   - **What answers it:**
     - **Qualcomm's own runtime (QNN / Genie):** the QAIRT SDK is already on this laptop, so it is likely feasible;
     - **the current llama.cpp `master`:** if it is fixed upstream, the paper becomes a measurement of a now-fixed bug.
       That is still publishable, but weaker, and we need to know before the reviewers do.
   - **The title says "on a mobile NPU":** it must match what we tested, or be narrowed to "llama.cpp's Hexagon backend".
3. **"20 prompts per cause arm is small."**
   - The main rates use 100 prompts × 10 calls.
   - The cause arms use 20 × 5, but each arm is all-or-nothing (0/200 against tens of differing pairs), so the switch
     itself is not in doubt. The location results (fused attention vs matrix multiply) rest on fewer prompts and should be
     worded carefully.
4. **"The default-setting variation itself is unstable (0.2% vs 11.9% on the same boot)."**
   - **True;** we report it.
   - **It is also evidence for timing-dependence,** which is consistent with C2. The sweep runs every setting twice for
     this reason.
5. **"Your agent is synthetic and you designed the rule that absorbs the variation."**
   - **True.** The answer is a second agent or task on public data.
   - **Candidate:** the MMLU/GSM8K requests wrapped in a simple majority-vote or validation step. Different merge
     policies on the same recorded answers would show whether the "rule decides" result generalises.
6. **"No energy."**
   - MobiSys reviewers expect it for an on-device paper with a speed trade-off. This board cannot measure it (emulated
     battery). It needs an external power meter.
7. **"Single-pass speed figures."**
   - Latency medians cover about 31-token replies with a 725-token prompt, so they mostly measure prompt processing.
   - Report prompt-processing and generation speed separately per thread count. The lane logs have the per-call timings
     `[check]`.

---

## 5. What would make it strong, in priority order (deadline 4 Dec, abstract 27 Nov)

| # | work | needs | time | why |
|---|---|---|---|---|
| 1 | Thread sweep 1–6 (M9-8) | board | tonight, ~4 h (running) | turns a switch into a relation |
| 2 | Source-level mechanism: read the HTP matrix-multiply and fused-attention kernels at the pinned commit; find the thread-dependent order | laptop | 1–2 days | answers the "just precision" objection |
| 3 | Current llama.cpp `master` on v79: does the variation persist? | board, a new build (Docker) | ½ day | says whether it is fixed upstream |
| 4 | QNN / Genie on the same chip and model | board, QAIRT SDK, model conversion | 2–3 days | says whether it is a backend bug or an NPU property |
| 5 | The same sweep on the SM8650 (1–4 threads) | SM8650 time (you offered) | ~3 h | the relation on two generations |
| 6 | Energy per call against thread count | an external power meter (human, 2026-11-13: not available for about 2 weeks) | 1 day | the trade-off engineers act on; deferred |
| 7 | Second decision system on public data (merge rules on MMLU/GSM8K answers) | laptop, from existing runs | 1 day | answers "built to absorb" |
| 8 | CPU per-boot: pin affinity, reboot twice | board | ½ day | explain or drop the claim |
| 9 | Temperature with clocks pinned | board | ½ day | separates heat from clock frequency |

**Minimum for a MobiSys submission:** 1, 2, 3, and either 4 or a title narrowed to the llama.cpp backend. With 5 and 6 as
well, it is a strong paper. Without 2 and 3, aim it at a workshop (for example HotMobile or EMDL) and keep the main-track
version for later.

---

## 6. Things to fix in the drafts now

- **Section 2:**
  - cite #26759 *and* #29977 as prior reports of the symptom, early and plainly;
  - add Schlögl et al. (its "race conditions ruled out" result is the contrast to ours);
  - add the NeurIPS 2026 classifier paper (score vs label stability);
  - add Khatchadourian (decision vs trajectory determinism).
- **Section 5:** say outright that the v75 fused-attention location agrees with #26759, and that what is new is that it
  persists after #27042 and moves to matrix multiply on v79.
- **Abstract and title:** do not say "first"; say "first controlled answer-level measurement on mobile NPUs" only after
  the searches on 3 Dec still find nothing. Narrow "mobile NPU" to "llama.cpp's Hexagon backend" unless item 4 is done.
- **Section 4.4/m10:** cut to one paragraph and cite the benchmark-variance papers.

---

## 6b. Kernel source reading, first pass (2026-11-13 afternoon; pinned commit 99b95488c). A lead, not a result
**Ruled out by reading the code:**
- **A thread-split sum in the HMX matrix multiply.** k is summed inside the HMX unit in a fixed order
  (`core_dot_chunk_fp16`, `hmx-mm-kernels-tiled.h`). The thread count only changes how output rows and columns are
  chunked, and how many threads dequantise weights, stage activations and copy outputs. Those steps are element by
  element. So on paper, the thread count does not change the order of additions.
- **Job-order races in the HMX queue.** Only one thread submits HMX jobs, and one dedicated thread runs them in order
  (`hmx-queue.c`). The double-buffered pipeline waits for each slot before reusing it (`matmul-ops.c` around line 2880).
- **The multi-device allreduce.** It adds the ranks in a fixed order and is not used on one device.

**Consequence:** if the arithmetic order is fixed but the result changes from call to call, the likeliest cause is a
**synchronisation problem**: the HMX unit reads on-chip memory (VTCM) before HVX threads' writes are visible, or HVX
threads read HMX output early. Not a summation-order effect. That is a different and more specific claim than "precision
errors", **but it is not shown yet.**

**Lead tested by reading, and rejected for v79:** HVX scatter stores without the scatter release (`hvx_gather_sync`).
- **Why it looked likely:**
  - the codebase's own comment says gathers are "Async: hvx_gather_sync() before use";
  - newer upstream HMX convolution code does sync after scattering tiles (`conv2d-ops.c`, master `adde94c`);
  - the matrix-multiply and attention paths do not.
- **Why it fails for Llama on v79:** the Q4_0 weight dequantiser writes tiles with plain vector stores, and
  `matmul-ops.c` has no scatter.
- **What remains:**
  - it could still apply to **v75's fused attention** (`flash-attn-ops.c` scatters K/V tiles with no sync), and to F16 or
    F32 weights;
  - for v79, the open question is whether plain HVX vector stores to VTCM, followed by a scalar release-atomic barrier
    (`work-queue.c`), are guaranteed visible to the HMX unit. That needs the Hexagon V79 HVX/HMX programmer's reference
    `[check]`.

**Test design, when the lead is firm:** build the pinned commit plus one added barrier, committed in a separate clone so
it prints its own hash. Pre-register the test, run 6 threads, and see whether it becomes bit-identical at near-default
speed. A yes would give the root cause and an upstream fix. **No build has been made yet.**

**Observation to explain:** Qwen2.5-0.5B is fully repeatable at 6 threads on v79 (M9-7 B). It has the smallest
matrices. Any proposed mechanism must account for it.

## 7. What I could not verify

- **Read only as an abstract:** Fu et al.'s Ascend NPU details, the NeurIPS 2026 classifier paper (authors unknown; the
  listing page returned HTTP 500), Madaan et al., "Do Repetitions Matter?", ReasonBENCH and Shin's INT8 portability paper
  (2609.16085, which includes Hexagon HTP but compares across platforms).
- **The Thinking Machines claim** "fixed-shape kernels are run-to-run deterministic" comes from secondary write-ups; the
  post itself must be read.
- **Whether QNN/Genie can run this Llama graph on v79** with this SDK version is not checked.
- **Whether current llama.cpp `master` has changed the HMX kernels** since our pin is not checked.

---

## Sources
- [Schlögl, Hofer, Böhme, NeurIPS 2023](https://papers.neurips.cc/paper_files/paper/2023/hash/af076c3bdbf935b81d808e37c5ede463-Abstract-Conference.html)
- [Cai et al., Is Your NPU Ready for LLMs? (2607.05475)](https://arxiv.org/html/2607.05475)
- [Hao et al., EuroSys 2026 (2509.23324)](https://arxiv.org/pdf/2509.23324)
- [Yuan et al., NeurIPS 2025 (2506.09501)](https://arxiv.org/html/2506.09501v2)
- [Fu et al. (2601.06118)](https://arxiv.org/abs/2601.06118)
- [Atil et al. (2408.04667)](https://arxiv.org/pdf/2408.04667)
- [Khatchadourian, Replayable Financial Agents (2601.15322)](https://arxiv.org/html/2601.15322v2)
- [Same Text, Different Prediction (NeurIPS 2026)](https://neurips.cc/virtual/2026/160497)
- [Madaan et al. (2406.10229)](https://arxiv.org/abs/2406.10229)
- [Do Repetitions Matter? (2509.24086)](https://arxiv.deeppaper.ai/papers/2509.24086v1)
- [ReasonBENCH (2512.07795)](https://www.alphaxiv.org/abs/2512.07795.md)
- [Shin, Is INT8 Portable? (2609.16085)](https://arxiv.org/abs/2609.16085)
- [Mind the Gap (2511.11601)](https://arxiv.org/html/2511.11601v1)
- [Agent Skills in the Wild (2601.10338)](https://arxiv.org/pdf/2601.10338)
- [llama.cpp #26759](https://github.com/ggml-org/llama.cpp/issues/26759)
- [llama.cpp #30720](https://github.com/ggml-org/llama.cpp/issues/30720)
- [llama.cpp PR #30423 (HTP DCVS power mode)](https://github.com/ggml-org/llama.cpp/pull/30423)
- [llama.cpp Hexagon backend docs](https://github.com/ggml-org/llama.cpp/blob/master/docs/backend/snapdragon/README.md)
- [Thinking Machines coverage (Simon Willison)](https://feeds.simonwillison.net/2025/Sep/11/defeating-nondeterminism/)
- [Accelerating the Mitigation… Across GPU Architectures (2609.25624)](https://arxiv.org/pdf/2609.25624)

### 6c. Pinned build vs current master, code reading (2026-11-13 22:10). An observation, not a prediction for M9-13
- **The scale of the change:** 54 Hexagon commits between 99b95488c and `adde94c11`. `matmul-ops.c` changed in about
  3,000 lines, and `work-queue.c` and `hmx-queue.c` were refactored (thread handles, trace state).
- **Synchronisation on the HMX path did not change:** the diff of `matmul-ops.c`, `work-queue.c`, `hmx-queue.[ch]` has no
  added or removed fence, barrier, `syncht`, cache clean, or scatter release. The memory-order arguments are the same,
  and the HMX queue's single-producer push/pop logic is the same.
- **The thread defaults changed** (#31857, 7 Nov): `n_hvx = min(hw threads − 1, hw hvx)` unless `GGML_HEXAGON_NHVX` is
  set. So master's default may use fewer HVX threads than the pinned build. M9-13 records the logged value.
- **Consequence for the paper:** whatever M9-13 shows at the default must be read together with the logged `hvx` count,
  since a lower default alone could reduce the variation without any fix.

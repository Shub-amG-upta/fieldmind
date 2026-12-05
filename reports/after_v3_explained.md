# What we did after multi-agent v3, in plain words

*Written 2026-11-12. Covers the branches `bev-decider`, `bev-decider-2`, `bev-decider-3`, `bev-ideas`,
`bev-ideas-results`, `breadth-cranfield`, `breadth-tep`, `laya`, `laya-board-runs`, `accuracy-fixes` and
`accuracy-board-runs`. Leaves out `sched-study` and `nd-paper`.*

**Read this first.**
- All boiler data is synthetic. Cranfield is real rig data. TEP is a simulated benchmark.
- The agent code ran on a laptop. Only the model calls ran on the QIDK board, so tick times are laptop times.
- **No energy number exists.** The board has no power sensor we can read (details in section 4), so energy is
  `null` everywhere.
- Unless a row says "mock", every number comes from a real board run. Mock numbers measure only the code and
  retrieval layers. They are not agent results.
- Most board arms were run once. On the boiler, three repeats of v3 differ by about 0.01 in group top-1, so a
  difference smaller than that is noise.

---

## 1. Where we were: multi-agent v3 ("hybrid")

v3 has two Llama 3.2 3B diagnosticians on the NPU (water side and heat side) and a Gemma 3 1B verifier on the CPU.
Code-built belief runs alongside them. The `hybrid` merge rule lets belief lead when it has a clear leader. When
belief is tied or weak, the model leads.

On the 12 boiler reporting episodes (`reports/multi_v3_results.md`):

| | v3 | belief alone |
|---|---|---|
| group top-1 (mean of 10 fault episodes) | **0.703** | 0.575 |
| true group in the top 3 | **0.908** | 0.722 |
| minutes from fault onset to the first right answer | **9.6** | 14.9 |
| right just before the trip | **0.76** | 0.41 |

v3 was also much faster than the single agent. The prompts were shorter, the answers were line numbers capped at
60 tokens, and a grammar fixed their format:

| one diagnosis call (Llama 3B, NPU) | prompt tokens | answer tokens | time |
|---|---|---|---|
| single agent | 1,874 | 166 | 15.1 s |
| v3 | 722 | 34 | 3.15 s |

**The fact that drove everything after v3:** writing is the slow part. On the NPU, Llama reads the prompt at about
785 tokens/s but writes the answer at only about 15.6 tokens/s. That makes each answer token roughly 50× more
expensive than a prompt token. Even in v3, 70% of a diagnosis call is spent writing.

So the question became: **can we stop the big model from writing?**

---

## 2. bev: a "decision model" that chooses without writing

### What bev is
`bev-decider-0.4B` is a small model (0.4B, Qwen3-based) with a decision head. You give it a question and a list
of options, and it returns a probability for each option. It writes no text, so it has no slow writing phase.
It only reads.

To run it we built `bev-decide`, our own C++ server on the pinned llama.cpp, plus a third board lane on port 8082.

### 2a. bev as an extra "decider" (bev-decider-3)
bev chose among belief's top 3 cases and the diagnosticians' top 3. Its pick was added as a small, capped push.
It ran **on top of** v3 and replaced nothing.

12 reporting episodes, board:

| | v3 | v3 + bev decider |
|---|---|---|
| group top-1 (10 fault episodes) | **0.703** | 0.680 |
| total wall time | 1,947 s | 2,177 s (**+12%**) |
| bev call time | – | **0.37 s** median, 0 answer tokens, 0 failed out of 633 |
| Llama diagnosis call, median | 3.05 s | 2.98 s (no slowdown from sharing the NPU) |

How often each picker chose the right answer (after fault onset):

| | bev | Llama's first pick | belief's top |
|---|---|---|---|
| all fault families | 0.47 | **0.64** | 0.51 |

**In simple words:** each bev call is about 8× cheaper than a Llama diagnosis (0.37 s against 3.15 s). But bev
was added on top, so it saved nothing. It also picked worse than Llama, and slightly worse than belief. Result:
slower, and no more accurate.

### 2b. bev ideas: use bev to *replace* Llama's writing
We built nine switches, each `off | shadow | on`. The ones that matter for speed:

- **`explain`:** Llama only ranks the cases (`{"r":[2,1]}`, a few tokens). bev picks the supporting facts that
  Llama used to write out.
- **`clear_skip`:** code only, no model. If belief has a clear leader and that side's last Llama answer already
  agreed with it, skip the call.
- **`verifier`:** bev answers yes/no per claim instead of the Gemma verifier.

Other switches: `first`, `actions`, `unknown`, `notes`, `text_reader` and `rt_fallback`. Each was tested one at
a time on the 10-episode boiler dev set.

**Boiler dev set, board.** Group top-1 is the mean over the 8 fault episodes. Wall time is the sum over the 10
episodes, read from each run's `RESULTS.md`.

| arm | group top-1 | wall time | Llama writing per tick (tokens) |
|---|---|---|---|
| v3 (A1 / A2 / A3, three repeats) | 0.719 / 0.726 / 0.721 | 1,413 / 1,564 / 1,434 s | ~10.7 |
| `explain` only | 0.742 | 979 s | 3.0 |
| `clear_skip` only | 0.728 | 1,311 s | 8.8 |
| `verifier` only | 0.719 | 1,471 s | 9.1 |
| **explain + clear_skip + verifier** (3 repeats) | **0.746** (all 3) | **785–808 s** | **~2.0** |
| `actions` / `unknown` / `notes` only | 0.731 / 0.729 / 0.719 | 1,672 / 1,773 / 1,509 s | ~10 (these add calls) |

**In simple words:**
- On the boiler, the combination **cut run time by about 45%** and cut Llama's writing **about 5×**. Group
  accuracy did not drop; it rose slightly.
- One cost: the *exact* case top-1 fell (0.646 → about 0.61 in the report's pooled numbers). Llama now names the
  right family slightly more often but the exact case slightly less often. The cause was not tested.
- `clear_skip` is a free win: no model, fewer calls.
- The "quality" switches (`actions`, `unknown`, `notes`) only add calls and time. None showed a clear accuracy
  gain.

### 2c. Measuring the board (bev-ideas-results, `reports/bev_measurement.md`)

| question | answer |
|---|---|
| Does bev on the NPU slow Llama? | **No.** Moving bev to the CPU made the run **65% slower**. bev calls went from 0.69 s to 2.1 s, and Llama itself got slower, probably from CPU contention. **Keep the small model on the NPU.** |
| Does heat slow the runs? | No slowdown we could separate from noise. The chip peaks near 97 °C either way. |
| Memory? | The normal memory counter (RSS) **misses about 83% of NPU memory**. NPU buffers are DMA memory, so they must be counted separately. All three servers together use about 6.7 GB of the board's 11.6 GB. |
| Power / energy? | **Not measurable on this board.** There is no qprof and no power rails, and the battery current does not change under load (5.45 mA idle, 5.25 mA with all 8 cores busy). Only an external meter is left. |
| **Is our bev port correct?** | **No.** With identical input tokens, the board's top choice matched the original PyTorch bev on only **8 of 24** requests. This is not NPU or quantisation drift, because the CPU run gives the same 8/24. The cause was not found. So every board "bev accuracy" number belongs to *our port*, not to bev-decider. |

That last row is why we moved to Laya.

---

## 3. Laya: a decision model that llama.cpp already supports

### What Laya is
Laya is another "System One" decision model (Apache 2.0, ModernBERT-based). The pinned llama.cpp build
(`b11371`) already supports it: the converter and a `POST /v1/systemone` endpoint. That means **no C++ of our
own, and no port to get wrong.** It runs on the stock `llama-server` as a fourth lane (port 8083).

### Is the port right this time?

| check | result |
|---|---|
| laptop, F16 file vs PyTorch Laya | top answer identical **278 / 278** |
| laptop, Q8_0 file vs PyTorch | 269 / 278; all 9 flips are near-ties |
| **board NPU, Q8_0** | **272 / 278** identical; 31/31 layers on HTP0; **186 ms per request** |

The port problem from bev is solved.

### Is Laya a good *decider* (zero-shot, laptop)?
Share of decider requests where its pick is in the true group:

| set | Laya | retriever's top | belief's top |
|---|---|---|---|
| boiler dev | 0.656 | 0.684 | 0.660 |
| Cranfield dev | **0.360** | 0.214 | 0.248 |
| TEP subset | 0.227 | **0.408** | 0.256 |

Catch: **on the boiler, Laya mostly picks the first option on the list** (81% of the time; chance is 23%).
Shuffle the options and its accuracy falls from 0.656 to 0.385. Its boiler score is belief's order passed
through. On Cranfield its lead survives the shuffle. So Laya is not yet a trustworthy decider on the boiler.

### Laya in the speed role (explain + clear_skip, board, 8 Nov)
Here Laya does what bev did in 2b: it picks the facts, and Llama only ranks. All runs had 0 failed Laya calls.

| plant | v3 group top-1 | Laya explain+skip | bev explain+skip | v3 wall | Laya wall | bev wall |
|---|---|---|---|---|---|---|
| boiler dev (8 fault ep.) | 0.719–0.726 | **0.746** | (not run; with verifier: 0.746) | 1,413–1,564 s | **736 s** | (785–808 s) |
| Cranfield dev (6) | **0.417** | 0.363 | 0.363 | 1,138 s | **643 s** | 745 s |
| TEP board subset (20 fault ep.) | **0.380** | 0.261 | – | 15,513 s | **9,387 s** | – |

**In simple words:**
- **Speed: yes, everywhere.** About −50% on the boiler, −43% on Cranfield and −39% on TEP, with Laya slightly
  faster than bev. That comparison is one run each, on different days.
- **Accuracy: only on the boiler.** On Cranfield and TEP it dropped (−0.05 and −0.12).
- Laya and bev give the *same* accuracy on Cranfield (0.363). That shows the loss comes from **asking Llama for a
  rank-only answer**, not from which small model picks the facts.

---

## 4. Breadth: two more plants (Cranfield and TEP)

To check that FieldMind is not boiler-only, we moved everything plant-specific into an "asset pack" (tags,
physics checks, sides, prompts, case library). The boiler output stayed byte-identical. We then added:

| | Cranfield | TEP |
|---|---|---|
| what | real three-phase flow rig | simulated chemical plant |
| tags | 24 | 52 |
| fault classes | 6 | 20 |
| episodes | 16 (6 dev, 10 report) | 132 (22 dev, 110 report) + a 22-episode board subset |

Each case library was fixed (pre-registered) before any fault run was looked at.

---

## 5. Accuracy fixes (mock unless marked board)

Five steps were pre-registered. Each was kept or reverted by its rule on the dev sets.

| step | kept? | effect |
|---|---|---|
| 1. score only while the fault is present | kept | scoring fix |
| 2a. an alarm must hold 3 ticks (Cranfield, TEP) | kept | false alarms before the fault fell 19% on Cranfield and 53% on TEP |
| 2b. multiple-testing-corrected limits | reverted | |
| 3. smoothed match score | reverted | |
| 4. cosine matching | reverted | it helped the boiler and TEP and hurt Cranfield (−0.072) |
| 5. two new TEP patterns (SHIFT, WIDE) | kept (needs advisor sign-off, since it changes case data) | |

**TEP reporting set (mock):** group top-1 went from **0.416 to 0.575**, and exact case top-1 from 0.416 to
**0.512**. Quote the case number, because it is the conservative one. False alarms fell about 53%. The boiler and
Cranfield did not change.

**explain_v2 (board).** This is the rank-only prompt without its example answer, because Llama was copying the
example `[2,1]`. It was **not kept**: it still lost accuracy.

| | v3 | explain_v2 |
|---|---|---|
| Cranfield dev accuracy (in-fault) | 0.524 | 0.393 |
| TEP board accuracy | 0.475 | 0.402 |
| Llama writing per tick, Cranfield / TEP | 16.1 / 24.9 | 3.0 / 5.1 |
| wall, Cranfield / TEP | 1,094 / 18,198 s | 589 / 11,391 s |

**An important finding here:** on Cranfield and TEP, v3's Llama **picks line 1 of the retrieved list almost every
time** (100% and 99.8%), so its board accuracy equals the mock's. On those plants the 3B model adds nothing over
retrieval. When the rank-only prompt makes it stop copying line 1, its own choices are right only about 11% of
the time. That explains why every speed trick costs accuracy there: on those plants, the model's own judgement is
weak.

---

## 6. So did it help? Did it make the system fast?

**Speed: yes, clearly.** The tools that made it fast:

1. **Make the big model write less.** Single agent → v3: 15.1 s → 3.15 s per diagnosis. v3 → explain + skip:
   another ~5× less writing per tick, and 40–50% less run time on all three plants.
2. **Do not call the model when the answer is already known** (`clear_skip`). It needs no model and costs nothing.
3. **Small decision models are cheap and predictable.** bev took 0.37 s median per decision in bev-decider-3, and Laya 186 ms per request in the board parity
   test. Neither writes,
   both have tight timing, and they never send a broken format. They can share the NPU with Llama without slowing
   it. Putting them on the CPU is clearly worse.

**Accuracy: mixed.**
- Boiler: the fast setup keeps or slightly raises group accuracy, with a small loss in exact-case accuracy.
- Cranfield and TEP: the fast setup loses accuracy, because there the 3B model's own ranking is weak.
- As a *decider* (choosing the cause), neither bev nor Laya beats Llama or belief on the boiler zero-shot.
  Adding bev on top (bev-decider-3) made things slower and slightly worse.

**For the scheduling study (the project's research question), the useful results are:**
- On the NPU, the cost of an agent step is mostly **answer tokens**, not prompt tokens (70–81% of a Llama call is
  writing).
- Turning a "generate" job into a "choose" job (prefill only) is the biggest lever. It pays off only when it
  **replaces** a generating step, not when it is added on top (+12% time in bev-decider-3).
- Placement matters. A second model co-located on the NPU did not slow Llama; the same model on the CPU slowed the
  whole run by 65%.
- Memory must count DMA buffers, or NPU use looks about 6× smaller than it is.

**What is still missing:**
- **Energy per correct diagnosis, the headline metric, cannot be computed yet.** No power reading exists on this
  board, and an external meter is needed.
- bev's board port is wrong (8/24) for a reason nobody has found, so bev accuracy numbers are for our port only.
- Laya's boiler pick is order-driven. A fix (shuffled or shorter options, or fitting it on a training split) was
  proposed and has not been run.
- The SHIFT/WIDE TEP patterns need advisor sign-off before they count as final.
- Most board arms were run once. Only the boiler v3 baseline and the boiler combo have three repeats.

---

## Where the numbers come from

| section | files |
|---|---|
| v3 | `reports/multi_v3_results.md` |
| bev-decider-3 | `reports/bev_decider.md`; `ppt_handoff/bev3_slides/` on `main` (`data/*.csv`, `03_decision_model_efficiency.md`) |
| bev ideas | `reports/bev_ideas.md`; `results/benchmarks/bevideas_*/RESULTS.md` |
| board measurement | `reports/bev_measurement.md` |
| Laya | `reports/laya_l1.md` and `results/benchmarks/laya_es_*`, `cranfield_dev_*`, `tep_v3_board` on `laya-board-runs`; commit `5cdaa69` |
| breadth | `reports/breadth_benchmarks_overview.md` on `main` |
| accuracy fixes | `reports/accuracy_fixes.md`, `results/benchmarks/af_*`, `af_insights.md` on `accuracy-board-runs`; commit `6e3dc4a` |

The group top-1 and wall-time numbers in sections 2b and 3 were recomputed for this note from each run's
`RESULTS.md`: the mean over fault episodes and the sum of per-episode wall time. The reports' own pooled figures
use a slightly different average, for example 0.759 instead of 0.719 for the boiler v3 baseline, but the
direction of every comparison is the same.

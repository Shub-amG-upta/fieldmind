# The paper: NDGuard

**Title:** *NDGuard: Detecting and Fixing LLM Inference Nondeterminism on Edge NPUs*

- **Venue:** ACM MobiSys 2027, submitted 5 Dec 2026 (HotCRP #337).
- **Authors:** Shubham Gupta and Gagan Adithya Reddy (joint first), Aarav Muni and Pranav Gangwal (joint second),
  Aryama V Murthy, Priyesh Shukla. IIIT Hyderabad.
- **In one paragraph:** greedy decoding is assumed to be deterministic, but on Qualcomm's Hexagon NPU identical
  requests can return different answers, with no error. It happens on three chip generations and three runtimes, most
  often with long prompts on a warm chip. In llama.cpp we traced it to a timing race at two hand-offs inside the HMX
  matrix multiply. Fix A (HMX multiplies on one HVX thread) removes it, a risk model predicts when it is likely, and
  NDGuard detects it while it happens and applies a remedy. The abstract is `latex/full/abstract_final_26nov.tex`.

## Build the PDF

```bash
cd paper_nd/latex && ./build_both.sh      # needs tectonic
```

| Output | What it is |
|---|---|
| `latex/paper_full_draft.pdf` | The submitted version: 12 pages of main text, references, then the appendix (22 pages). |
| `latex/paper.pdf` | The same main text without the appendix. |

## Sources

| File | Content |
|---|---|
| `latex/paper.tex`, `latex/paper_full_draft.tex` | Front matter, title, authors. The full draft adds the appendix. Both read the files below. |
| `latex/full/abstract_final_26nov.tex` | The abstract (the same text as on HotCRP). |
| `latex/v4/body1.tex` | Sections 1 to 5: introduction, background, methodology, the measurement study, root-cause analysis. |
| `latex/v4/body2.tex` | Sections 6 to 10: the NDGuard toolkit, implications, discussion and limitations, related work, conclusion. |
| `latex/v4/appendix.tex`, `latex/full/quantization_table.tex` | The appendix. |
| `latex/v4/fig_system.tex`, `latex/v4/fig_sampling.tex` | The large TikZ figures (Figure 2 and the sampling figure). Other figures are drawn inline in the body files. |
| `latex/v4/bib.tex`, `latex/v4/preamble.tex` | References and style. |
| `latex/paper_draftB_cutoff17nov.*`, `latex/paper_systems.*` | Earlier drafts the current text was rewritten from. |

Writing rules the text follows: plain short sentences, no colons or semicolons in the prose, figure and table labels
capitalised, every number traced to a registered run. Paper edits go into both `paper.tex` and
`paper_full_draft.tex` where they differ, then `build_both.sh` rebuilds both.

## Where the numbers come from

- `reports/nd/INDEX.md`: every run, its folder in `results/nd/`, and its headline number.
- `reports/nd/m9_cause_prereg.md`: each run's registration (design, arms, reading rule), committed before its first
  call, with the result added afterwards.
- `bench/nd_*.py`: the analysis scripts. `tests/test_nd_*.py`: their tests.
- `FINDINGS_MAP.md` and `NUMBER_AUDIT.md`: which run backs which claim.
- `reports/nd/model_builds/`: how each model file was built.

## Other files here

| File or folder | What it is |
|---|---|
| `TASKS.md` | The shared task log of both authors: every task, run queue and decision, with times. |
| `patches/` | llama.cpp patches used in the cause hunt, one folder per run, each with a README or spec. |
| `figures/`, `mock/`, `v1/` | Figure data and early drafts and briefs. |
| `00_abstract.md` to `08_limits.md`, `outline.md`, `build_draft.py` | The first Markdown draft (November). |
| `STATUS*.md`, `PROGRESS.md`, `HANDOFF_*.md`, `REPORT_G_TO_S_*.md`, `QUEUE_HANDOFF_*.md`, `NEXT_SESSION_PROMPT.md` | Status notes and hand-offs between the two authors during the study. |
| `NOVELTY_REVIEW.md`, `TOOL_PLAN.md`, `PROPOSAL_track_*.md`, `TA_ROADMAP_MAP_*.md`, `MOBISYS27_SUBMISSION_NOTES.md`, `MOBISYS_READING_LIST.md` | Planning, related work, tool plan and submission notes. |
| `UPSTREAM_ISSUE_DRAFT.md` | A draft llama.cpp issue (not filed). |

---

# Early module summary (written mid-November, kept as it was)

The section below is the README as it stood during the first modules (m0 to m10). Titles and some framing changed
later; the final claims are the paper's.

## The question, in one paragraph
We assumed that the same prompt at temperature 0 always gives the same reply. **On the QIDK's Hexagon NPU it does
not.** The paper measures three things:
1. **How often** replies change.
2. **Why** they change.
3. **How far** a changed reply travels through FieldMind's multi-agent system: does it change the published top cause,
   the right/wrong verdict, or the plant state?

The system is the vehicle; the measurement is the contribution. No paper we found measures this on a mobile NPU.

## Why it matters for everyone's numbers
**A single NPU benchmark run is not repeatable.** If you compare two configurations with one run each, part of the
difference can be NPU noise, not your change. The practical rules that follow are at the end of this page.

## What we did, module by module
All plant data is synthetic. Agent code runs on the laptop; only model calls run on the board. No energy is measured.
Build: llama.cpp b11371 / 99b95488c unless stated. Every number below names its folder; the full write-ups are in
`reports/nd/`, and the index is `reports/nd/INDEX.md`.

| module | what | key result | where |
|---|---|---|---|
| m0 | re-read our saved multi-agent board runs | the same prompts gave different NPU replies (595 / 4,060 pairs) | `reports/nd/m0_repeat_tool.md` |
| m5 | how far those differences reached in the saved runs | reply differs on 117 / 1,380 ticks, published top cause on 6, right vs wrong on 4 / 809 scored, state never; belief-only merge never varies | `results/nd/m5_decisions/` |
| m1 | controlled repeat test: 100 real diagnostician prompts × 5 repeats × 2 server sessions, Llama 3.2 3B | **NPU 17.8% of reply pairs differ, CPU 0%**; restarting the server adds nothing (the variation is per call) | `results/nd/m1_repeat/` |
| m1b | same test, 3 more models | Qwen3-1.7B NPU 10.7%; gemma-3-1b and Qwen2.5-0.5B 0% on the NPU; CPU 0% for all | `results/nd/m1b_models/` |
| m8 | public benchmark, MMLU (one-letter answers), 4 models | only Llama on the NPU changes a letter (0.38% of pairs, 4 / 300 questions); every other model and lane 0. But CPU and NPU give different letters on 5–12 of 300 questions | `results/nd/m8_public/` |
| m8b | public benchmark, GSM8K (long free-form maths) | Llama NPU 11.8% of pairs, final answer 3.5%, accuracy 69–73% across repeats. CPU: identical in one session; in the other, one burst in the first ~8 minutes changed 22 replies (cause unknown) | `results/nd/m8b_gsm8k/` |
| m4 | token probabilities | the NPU's arithmetic jitters by about 0.01 nats on almost every token; replies split only where two tokens are closer than that (median gap 0.024 nats). Separately, about 1% of calls have the whole output far off, and some of those give the empty answer "no case fits" | `results/nd/m4_probs/` |
| m3 | does the upstream llama.cpp fix (#30067) remove it? Built the commit before and after (Docker on the Mac), ran both on the board | **No.** Llama: 18.4% / 19.5% / 18.7% for the rebuilt pin, the parent and the fix; jitter and far-off calls unchanged. Qwen3: 10.8% parent, 7.6% fix (one session each; a second is queued) | `results/nd/m3_builds/` |

## How the measurement works
- **Request replay:** `bench/nd_repeat.py` takes prompts the multi-agent system actually sent (from saved runs) and
  resends them word for word: same grammar, cap, temperature 0, seed 0, `cache_prompt` false, one call at a time
  (`-np 1`). Two replies to the same request form a pair.
- **Sessions:** a session is one server start. Comparing pairs within and across sessions separates per-call variation
  from per-start variation.
- **Board hygiene:**
  - one lane on the board at a time;
  - cooling gap before every session;
  - chip temperature before and after;
  - model sha256 and NPU offload checked at every start (`bench/nd_queue.sh` runs a job list).
- **Decisions:** `bench/nd_decisions.py` replays saved model answers under each merge rule (`model`, `hybrid`, `nudge`,
  `tiebreak`, `belief_only`) and compares the published ranking tick by tick.
- **Tokens:** `bench/nd_probs.py` asks the server for per-token log-probabilities (`top_logprobs`) to see where and
  why replies split.

## What it means for the rest of the project
1. **Repeat before you compare.** On the NPU, run each configuration at least twice (ideally 5 repeats) and report the
   spread. A difference smaller than the run-to-run spread is not a finding.
2. **The CPU lane was exactly repeatable** in every test here except one: in one GSM8K session, the first ~8 minutes gave
   different wording on 22 of 100 questions, and it never recurred (cause unknown). Treat the CPU as a near-deterministic
   reference, not a guaranteed one.
3. **The architecture absorbs most of it.** In m5, the belief-only merge never changed; `hybrid` changed the
   published top cause on 6 of 1,380 ticks. The gate and belief layer limit how far a changed reply reaches.
4. **Updating llama.cpp to the #30067 fix does not help.** A new build does change which reply is most common at
   temperature 0, so numbers from different builds are not directly comparable.
5. **Two different NPU effects:**
   - small jitter on almost every token, which flips near-ties;
   - rare (about 1%) calls where the whole output is off.

   The second can turn a real diagnosis into "no case fits". If you see an unexplained `{"r":[],...}` on the NPU, this
   is a likely cause.

## Open questions (in progress)
- Which NPU operation produces the jitter (module 2: change one setting at a time).
- What caused the one transient CPU episode on GSM8K.
- Whether the ~1% far-off calls are tied to a board event.
- A second device (A4, Snapdragon 8s Gen 4 phone).

## Where things are
| path | contents |
|---|---|
| `bench/nd_*.py`, `bench/nd_queue.sh`, `bench/nd_build_m3.sh` | tools |
| `tests/test_nd_*.py` | tests; every tool is mutation-checked |
| `results/nd/m<k>_<name>/` | raw data plus a README with date, board, build, model sha256, lane flags, temperatures and exact commands |
| `reports/nd/` | one report per module in the project's report format; `INDEX.md` lists every run |
| `paper_nd/` | the paper draft: `outline.md`, `02_background.md`, `03_setup.md`, `04_how_often.md` |

Questions: ask Gagan.

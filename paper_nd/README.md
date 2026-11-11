# The nondeterminism paper (branch `nd-paper`)

**Working title:** *Same Prompt, Different Answer: Run-to-Run Nondeterminism of LLMs on a Mobile NPU, and How Far It
Reaches an Agent's Decisions.*

- **Venue:** ACM MobiSys 2027. Abstract 2026-11-27, paper 2026-12-04.
- **Who:** Gagan.
- **Branch:** this work lives only on `nd-paper` and never changes `main`, `multi-agent*`, `bev-*` or `sched-study`.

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

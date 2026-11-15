# The "skip the model" gate: plan

*Written 2026-11-15 ~18:30 on Shubham's request. A plan, not a pre-registration: each stage's rule is committed before
that stage's data is read.*

## The idea
The agent's code already ranks the likely causes. The replay found the LLM mostly copies the code's first guess and adds
no accuracy (`reports/echo_replay.md`). The gate calls the LLM only when the code is unsure, meaning its top two causes
are close, and otherwise uses the code's answer.

**The code's confidence gap** at a tick = `log_odds` of the first cause − `log_odds` of the second, from the tick's
`belief_ranking` in the saved run trace. The agent already computes it; nothing new is invented.

**Why it is worth asking:** if the LLM helps where the code is unsure, the gate keeps that help and removes most calls.
That turns "the model adds nothing" into "call it only where it helps", with time and energy saved on the NPU. If the LLM
does not help even there, the honest result is "this agent should not call the small on-device LLM". Stage 1 measures
that too.

## Stage 0: does the LLM help where the code is unsure? (laptop, about 3 h, no board)
- **Data, all existing:**
  - the echo replay of set R: 450 dev requests (150 per plant), 5 models, original ordering
    (`results/echo/R_*.jsonl`; requests `reports/data/echo_requests.json`, with each request's true cause `target`);
  - the saved dev-run traces the requests came from (`bevideas_A1`, `cranfield_dev_v3`, `af_tep_v3_board`), joined by
    (episode, evidence tick) for the confidence gap.
- **Answers:**
  - **code** = the case on line 1 (the code's first guess);
  - **model** = the model's first pick.
  - Right = equals `target`. Also reported by case group.
- **Split:** "unsure" = gap at or below the median gap of the 450 requests. The median comes from the gaps alone, before
  any answer is read. "Sure" = the rest.
- **Primary, per model:** accuracy (model − code) on the unsure half, paired over requests; 2,000 resamples over
  episodes, seed 20261111.
- **Reading, fixed by commit before the join is run:**
  - **"Gate worth building":** for M3 (Qwen2.5 7B) or M4 (Llama 3.1 8B), the two models that leave line 1,
    difference ≥ +0.05 with the interval excluding 0.
  - **"Not worth building":** both intervals at or below +0.02.
  - **"Undetermined":** anything else.
  - M1, M2 and M2b (Llama 3B, which copy) are reported, not gating.
- **Seen before, to be declared:** pooled over all requests, the larger models do not help, and when they leave line 1
  they are right 0.16 / 0.14 against line 1's 0.19 / 0.24. The split by gap has not been looked at.
- **Output:** `reports/gate_stage0.md`, a commit, a push to `fe-baseline`.

## Stage 1: measure it on the board (SM8650, about 1 day of build plus half a day of board)
This runs **whichever way stage 0 reads**, with a different third arm.

| arm | what the agent does |
|---|---|
| **always** | the current agent: the diagnostician is called whenever the scheduler would call it |
| **never** | no diagnostician call; the code's ranking is the answer |
| **gated** (only if stage 0 says build) | call only when the gap ≤ cut |

- **The cut** is chosen on half of the dev episodes (by a rule written first, for example the largest cut that keeps
  dev accuracy within 0.01 of "always"). It is tested once on the other half, then once on the reporting episodes. It
  is never tuned on the reporting set (project rule).
- **Board:** SM8650, Llama 3.2 3B Q4_0 (the agent's board model), NPU lane, lockstep mode, a subset of dev episodes per
  plant.
- **Measures:**
  - calls per tick;
  - NPU seconds per tick;
  - energy per tick: fuel-gauge readings as read (TA's method, human decision 15 Nov), plus calls × the measured J per
    call;
  - accuracy (case top-1, group, false alarms) against "always".
- **Tooling that exists:** the multi-agent harness (`bench/harness.py --arch multi --mode lockstep`), the scheduler
  (one place to add the skip), saved traces, `bench.board`, the fuel-gauge driver.
- **What to build:**
  1. a gate switch in the scheduler (off by default, so the baseline is untouched);
  2. a margin field in the tick trace;
  3. the arm driver;
  4. tests for the gate rule, plus a mutation check.
- **Project rules that hold:**
  - the tick never waits for a model;
  - model answers never write belief directly;
  - the single agent in `fieldmind/agent/` is not changed;
  - thresholds are not tuned on the reporting episodes.

## Stage 2: write-up (½ day)
`reports/gate_result.md` and a short section for our track's paper:
- **gate worth it:** "calling only when unsure removes X% of calls and Y s / Z J per tick at no accuracy loss";
- **not worth it:** "this agent's small on-device LLM costs Y s / Z J per tick and adds no accuracy; removing it is
  free".

## Timeline (where it runs)
| when | what | where |
|---|---|---|
| 15–16 Nov | stage 0 rule committed, join, score | laptop |
| 16–17 Nov | stage 1 build and tests | laptop |
| 17–18 Nov | stage 1 board arms (after the SM8650 energy runs) | SM8650 |
| 18–19 Nov | stage 2 report | laptop |

Earlier than Gagan's calendar slot (20–23 Nov), and on our board only.

## Risks, stated now
- **The LLM may help nowhere,** so no gate is worth it. Stage 1's "never" arm still gives a measured result.
- **Novelty:** confidence-based skipping and routing of model calls is a known idea (model cascades). Our part is the
  on-device agent and the measured NPU time and energy, not the idea.
- **The gap may be a poor signal** (ties are common: the empty-signature cases RCA-09/10/15 take much of belief rank 1,
  per CLAUDE.md). Stage 0 shows this before anything is built.
- **Energy figures** are fuel-gauge readings from a failed-validity gauge, used as read by decision. That label stays.

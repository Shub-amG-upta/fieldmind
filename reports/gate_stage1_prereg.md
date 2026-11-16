# Gate stage 1: the gate measured on the board. Pre-registration

**Fixed by commit BEFORE any stage 1 run.** Shubham ("yeas go ahead", 2026-11-15 ~20:00). Plan:
`reports/gate_plan.md`; stage 0 and step 0b results in `reports/gate_stage0_prereg.md` and
`reports/gate_step0b_prereg.md`. Code: `91df5eb` (switches `multi.bev.unsure_only`, `multi.bev.no_llm`, merge rule
`first_shown`; all off by default). Dev episodes only; synthetic plants.

## Changed from the plan, before any run
**The LLM runs in the deployed setting (pinned build, default threads), not the repeatable wait build.**
- **Why:** this branch's board runner cannot start a lane from another package. A 1-thread run would double NPU time
  (more than 20 h of board).
- **The race's own effect is small:** A10 measured it flipping 0.27–0.75% of answers, against the 2-point bar.
- **The noise is measured instead:** arm A is run twice on the boiler and Cranfield episodes (A2).

## Arms
Same code, same episodes, `--arch multi --mode lockstep`, merge rule `hybrid` unless stated.

| arm | switches | where | model calls |
|---|---|---|---|
| **A** always | none (the deployed agent) | SM8650 board | yes |
| **C** gate | `--bev unsure_only=on` | SM8650 board | only while belief is weak or tied |
| **B** never | `--bev no_llm=on` | laptop, `--backend mock` | **none** |
| **D** code trick | `--bev no_llm=on --merge-rule first_shown` | laptop, `--backend mock` | **none** |
| **A2** noise control | as A | SM8650 board, boiler + Cranfield only | yes |

- **B and D make no model call,** so the mock backend never answers and their output is the agent's own.
  - **Validity:** every B and D run must have `diag_calls` = 0 and `ver_calls` = 0. A run that does not is reported as
    invalid, not read.
- **Board:** SM8650 `ab8f6592`, pinned 99b95488c.
  - Llama 3.2 3B Q4_0 on the NPU lane, Gemma 3 1B on the CPU lane, as the saved dev runs.
  - The runner restarts both lanes before every episode and confirms NPU placement from the startup log.
  - Cooling: `--cool-margin 5 --cool-max 900`.

## Episodes
Stage 0's 38 episodes:
- **boiler:** 10 dev episodes, `configs/v3.yaml`;
- **Cranfield:** 6 dev episodes, `configs/v3.yaml,configs/cranfield.yaml`;
- **TEP:** the 22 board-subset dev episodes, `configs/v3.yaml,configs/tep.yaml`.

**Order on the board:**
- per episode A then C, plant by plant (boiler, Cranfield, TEP), so a stop leaves complete pairs;
- then A2 on boiler and Cranfield.
- **No episode starts after 2026-11-16 18:00.** Pairs with a missing arm are reported, not used.

## Measures (per arm, from the runs, scored by `bench.evaluator`)
- **Accuracy:** group top-1 over scored ticks (fault onset onward); also exact top-1, action precision / recall,
  false alarms per hour on the normal episodes.
- **Cost:**
  - diagnostician calls (`diag_calls`), verifier calls;
  - NPU server CPU seconds and wall seconds (the runner's resources file);
  - wall seconds per tick.
- **Energy:** (calls of A − calls of C) × J per call, where J per call = the mean gross J per call of M9-S34's pinned
  default-thread arms (N4_a, N4_b), the same model and lane.
  - **Label:** fuel-gauge reading as read (failed validity probe; TA's method, human decision 15 Nov); it follows call
    time.

## Rule (primary): does the gate keep accuracy?
**C − A, group top-1,** mean over the scored ticks of the paired episodes. 95% interval from 2,000 resamples of
episodes, seed 20261111.

| reading | rule |
|---|---|
| **the gate keeps accuracy** | the interval's lower end ≥ −0.02 |
| **the gate costs accuracy** | the interval's upper end < −0.02 |
| **undetermined** | anything else |

**Reported beside it:** the share of calls the gate removed, 1 − calls(C) / calls(A), and the time and energy saved.

## Secondary (reported with their own rules; not part of the primary)
- **D against C,** group top-1, on unsure ticks and on all scored ticks, with step 0b's trick rule:
  - **matches:** ≥ −0.02 with the lower end ≥ −0.05;
  - **LLM beats the trick:** ≤ −0.05 with the upper end < 0;
  - **undetermined:** anything else.
- **B against A:** what the LLM adds overall in the current code.
- **A2 against A** (boiler + Cranfield): run-to-run noise. If |A2 − A| > 0.02 in group top-1, the board comparisons are
  flagged as noisy in the report.

## Seen before
- Stage 0 and step 0b (saved runs from older code).
- That the new switches skip and log as intended on two boiler dev episodes on the mock backend (the switch tests).
- **Not seen:** any board run of the current code, any C, B or D run's accuracy.

## Expected (a guess)
- "The gate keeps accuracy", removing about a third of the calls (step 0b: −0.5 points, 33.5% of calls).
- D below C on unsure ticks (step 0b: −3.1 points, undetermined).

## Board time (estimate, from the saved runs' wall times)
- **A:** about 5.7 h (TEP alone about 5 h).
- **C:** somewhat less.
- **A2:** about 0.7 h.
- **Total:** about 11 h, starting after the SM8650 energy queue (about 00:45), so finishing about 12:00 on 16 Nov.

## Amendment 1 (2026-11-15 ~20:05, before any board run and before any B or D accuracy was read)
**What happened:**
- The laptop B and D runs (`results/benchmarks_mock/gate1_{B,D}_*`, 38 episodes each) made 0 diagnostician calls but
  **did** call the verifier: B 49 / 13 / 226 calls (boiler / Cranfield / TEP), D 85 / 22 / 200.
- On the mock backend those verifier answers are not a model's. **By the validity rule above these runs are invalid and
  are not read.** Their files stay on disk, unused.
- The first D attempt also refused `first_shown`: `run_demo.py` had its own rule list. That was fixed in `d647210`
  (plumbing only; no episode had run).

**Change:**
- B and D run **on the SM8650 board** after A, C and A2, with the same lanes as A and C. The verifier is then the real
  Gemma CPU lane in all four arms.
- Validity for B and D becomes `diag_calls` = 0 only. Their verifier calls are real, as in A and C.
- **Order:** per episode B then D, plant by plant. Driver `results/gate/run_stage1b_sm8650.sh`, which waits for the
  A / C / A2 driver.
- The deadline for any stage 1 episode start moves to **2026-11-16 23:00**.
- **Rules, measures and readings unchanged.**

## Amendment 2 (2026-11-15 ~20:45, before any board run; Shubham chose option 1)
- **No extra cooling between board episodes.** The drivers' wait for ≤ 35.1 °C (up to 15 min per episode) is removed.
  The runner's own rule applies (`--cool-margin 5` against the reading at the start of each one-episode batch), as in
  the saved dev runs (`cool_wait_s` 0).
- **Why:**
  - The waits could add more than 10 h.
  - Heat is not the race's cause (FINDINGS_MAP C3).
  - A and C alternate per episode, so both see the same heat.
- The chip temperature at each episode start is logged. The runner also logs it before and after.
- **Order unchanged:** boiler and Cranfield first (their paired results are reported per plant as they finish), then
  TEP, then A2; then B and D.
- **Rules, measures and readings unchanged.** The drivers had started no episode (both were still waiting for the
  energy queue).

## Amendment 3 (2026-11-15 ~21:00, before any board run; from Shubham's question about heat)
- **Order alternates per episode:** odd episodes A then C (B then D), even episodes C then A (D then B), counted within
  each plant's list.
  - **Why:** without cooling, the second arm of a pair always starts on a hotter chip. Alternating gives heat to both
    arms equally.
  - The same applies to A2's pairs: there are none, A2 runs alone.
- **Safety guard only:** if the chip reads above 90 °C before an episode, wait until it is at or below 70 °C (at most
  15 min) and log the wait.
  - **Why:** the saved dev runs went without cooling for about 5 h, and the October soak peaked near 97 °C without a
    fault, but no run here had its own guard.
  - The guard does not trigger at normal running temperatures.
- **Rules, measures and readings unchanged.** No episode had started.

## Amendment 4 (2026-11-15 ~21:30, before any board run): start order only
The gate drivers now also wait for M9-S6c3 (nd-paper), which Shubham moved ahead of the gate. The start is about 1 h
later. Nothing else changes.

## Amendment 5 (2026-11-16 ~03:05, before any TEP result was scored or read): order and cutoffs only
Shubham ("do 1,2,3") after the TEP time estimate rose: the first TEP episode took 22 min (A) and 20 min (C), so A/C on
TEP needs about 15 h, not the ~9 h planned. Only the episode timing was looked at; no TEP accuracy, call count or
skip count was read.
- **The stage 1 driver keeps running unchanged** (its 18:00 cutoff cannot be changed in a running script).
- **A new driver, `results/gate/run_after_tep_sm8650.sh`, starts when it ends**, and runs, in this order:
  1. any **A or C arm the stage 1 driver did not finish** (same episodes, same alternating order; an arm counts as
     finished only with an `rc=0` line in the log), so the cutoff cannot drop part of the primary test;
  2. the **M9-S38 prompt-length sweep** (nd-paper, unchanged), moved ahead of A2 and B/D;
  3. any **A2 arm not finished**;
  4. **B and D** (`run_stage1b_sm8650.sh`).
- **Cutoffs:** A/C rest, A2 and B/D: no arm starts after **2026-11-17 12:00** (were 2026-11-16 18:00 and 23:00).
- **Nothing else changes:** arms, episodes, rule, measures, readings and the scoring script are as registered.

## Amendment 6 (2026-11-16 ~13:25, before any B or D accuracy was read): which ticks are "unsure" in D against C
The secondary rule compares D with C "on unsure ticks" without saying whose regime defines them. **Fixed now:** a tick
is unsure when **arm C's own merge rule recorded tie or weak** at that tick (the ticks where the gate asks the model).
Ticks are paired by episode and tick; only ticks scored in both arms count. B and D runs with `diag_calls` > 0 are
invalid (amendment 1) and their episodes are left out of the secondary readings. Scorer: `bench/gate_stage1.py
--secondary` (tests: 10 pass; 8 / 8 mutations caught, rerun with the bytecode cache off). Seen before: B and D's
`diag_calls` (all 0 in the 32 boiler and Cranfield runs) and their verifier call counts; no B or D accuracy.

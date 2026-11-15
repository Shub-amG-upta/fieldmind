# Gate step 0b: the real saving, the code trick, the gate's accuracy, and the energy. Pre-registration

**Fixed by commit BEFORE any of these numbers is computed.** Shubham ("ok start and also measure energy", 2026-11-15).
Follows stage 0 (`reports/gate_stage0_prereg.md`: undetermined; unsure-tick gain +0.191) and the corrected plan
(stage 0 checks done on the same saved runs, so the code version is the same). Dev runs only; synthetic plants.

## Data
- **Runs:** stage 0's saved board dev runs (`bevideas_A1`, `cranfield_dev_v3`, `af_tep_v3_board`; 38 runs).
- **Prompts:** the echo replay's 450 request prompts (`reports/data/echo_requests.json`), the exact prompts sent at
  those ticks.

## Measures
- **(a) Calls and the saving.**
  - Every diagnostician call = a distinct (side, evidence tick) answer that the merge records show fresh (not reused).
  - **Check by a second route:** the count must equal each run's own `diag_calls`. Runs that differ are listed.
  - Each call's regime = the one the merge rule recorded at its evidence tick.
  - **Saving share** = calls made on clear ticks / all calls: the calls the gate would remove.
- **(b) The code trick,** on the echo requests whose tick is scored and unsure.
  - The trick's answer = the first case line of that tick's own prompt whose case is not flat. "Flat" uses
    `merge_rules.flat_case_ids` on the plant's case library; if every line is flat, the code-only answer.
  - Compared with the published answer at the same tick: group top-1, trick − published, 95% interval from 2,000 episode
    resamples (seed 20261111).
- **(c) The gate's accuracy, estimated.** On every scored tick: the published answer on unsure ticks, the code-only
  answer (`multi.deterministic.rank1`) on clear ticks. Reported: gate − always (published everywhere), group top-1, the
  same interval.
  - **An estimate:** in a real gated run, clear ticks would also lose the nudges carried from earlier clear-tick calls.
    Stage 1 measures that.
  - Its interval width is reported, to show whether a ±0.02 equivalence bar is reachable with these episodes.
- **(d) Energy.** Saved J = skipped calls × J per call; also per tick (saved J / all ticks of these runs).
  - **J per call:** the mean gross J per call of M9-S34's two pinned default-thread arms (N4_a, N4_b; Llama 3.2 3B Q4_0,
    NPU, agent prompts) once that run ends tonight.
  - Until then, provisionally, the 14 Nov SM8650 ranking-call reading R4 (0.208 J, NHVX=2, `fe-baseline` 71293e3).
  - **Label:** fuel-gauge reading as read (failed validity probe; TA's method, human decision 15 Nov). It follows call
    time.

## Readings (fixed now)
**(b) The code trick:**

| reading | rule |
|---|---|
| **matches the agent** | trick − published ≥ −0.02 and the interval's lower end ≥ −0.05 |
| **the agent (with the LLM) beats the trick** | ≤ −0.05 with the interval below 0 |
| **undetermined** | anything else |

**Decision for stage 1:**
- **Build stage 1 (the board test)** if the saving share is ≥ 0.20 **or** the trick matches the agent.
- **Otherwise stop** and write up stage 0.
- The 0.20 is a DESIGN choice (range 0.10–0.30): below a fifth of the calls, the gate's saving is too small to be a
  contribution.

## Tool
`bench/gate_step0b.py` (tests `tests/test_gate_step0b.py`: 6 pass; mutations caught 9 of 9: reused answers counted as
calls, flat cases not skipped, the gate skipping everything, the gate equal to always, the saving bar, energy over all
calls, the trick-loses reading).

## Seen before
Stage 0's result and its post hoc rows; that only 191 of the 450 prompts have belief's top case on line 1; the counts of
clear / tie / weak ticks. **Not seen:** the call counts by regime, the trick's answers, any energy figure for these
calls.

## Expected (a guess)
- Saving share 0.2–0.4. Many clear-tick calls may already be avoided by the on-change cache.
- The trick close to the agent on tie ticks, since the echo replay found the model copies line 1. Low confidence.

## Result (computed 2026-11-15 ~18:35 by the rules above; nothing re-run or re-thresholded)
`results/gate/step0b_provisional_R4.json`.

| measure | result |
|---|---|
| (a) calls | **6,077** diagnostician calls over 38 runs (9,142 ticks): tie 3,250, weak 792, **clear 2,035** |
| (a) check | the count equals each run's own `diag_calls` in **38 of 38** runs (a second, independent route) |
| (a) **saving share** | **0.335**: the gate would remove a third of the calls |
| (b) code trick − published, 223 unsure echo ticks, 32 episodes | −0.031 [−0.078, +0.009] → **undetermined** (trick 0.413, published 0.444) |
| (c) gate − always, group top-1, 3,902 scored ticks | **−0.0054 [−0.0126, −0.0010]**: gate 0.538, always 0.543 |
| (d) energy, provisional (R4 0.208 J per call) | **423 J** saved over these runs; 0.046 J per tick |

**Decision: build stage 1** (saving 0.335 ≥ 0.20).

**What it means:**
- **The gate would remove a third of the LLM calls** and, by this estimate, cost about half a point of group top-1. The
  whole interval is under 1.3 points.
- **A ±0.02 bar is reachable:** the interval is about 0.012 wide.
- **The code trick does not clearly match the LLM.** It is 3 points worse on unsure ticks, inside a wide interval. The
  LLM's gain there is therefore not simply "copy line 1", but that is not shown either way.
- **The energy figure is provisional.** It is replaced by M9-S34's N4 reading tonight, as registered.

**Flat cases used for (b):** boiler RCA-09, RCA-10, RCA-15; Cranfield none; TEP PF-03, PF-09, PF-10, PF-15 (read from
each library by `flat_case_ids`).

## Energy, final (2026-11-15 ~22:50, as registered: M9-S34's pinned default-thread arms)
- **J per call** = mean gross of N4_a (0.1773) and N4_b (0.1737) = **0.1755 J**. Magnitudes; the gauge reads negative.
  Fuel-gauge reading as read (failed validity probe); it follows call time.
- **Saved by the gate over these runs:** 2,035 skipped calls × 0.1755 J = **357 J**, 0.039 J per tick (9,142 ticks).
  Replaces the provisional 423 J (R4, 0.208 J at 2 threads).
- Arithmetic checked by a separate one-line computation: 357.142 J, 0.03907 J per tick, equal.
- `results/gate/step0b_final_M9S34.json`.

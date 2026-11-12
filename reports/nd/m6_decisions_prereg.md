# nd module 6 / how far NPU variation reaches the agent's decisions, on new episodes: pre-registration

**Fixed 2026-11-12 (laptop time, about 09:00), before any m6 run.** Context: the SM8650 board is about to be exchanged for
an SM8750. m6 is the main remaining piece that needs this board, because every other number in the paper was measured on
it. All plant data is synthetic. The agent runs on the laptop; only model calls run on the board. No energy figures.

## Why
m5 measured how far reply differences reach the published decisions, but only on 5 **saved, uncontrolled** runs of 10 dev
episodes (`reports/nd/m5_decisions.md`). m6 repeats the same system on **new** dev episodes, back to back, under the
board rules.

## Fixed
- **System:** exactly the saved runs' configuration (`results/benchmarks/bevideas_A1/test.json`):
  - `--arch multi --mode lockstep --overlay configs/bev_ideas.yaml --merge-rule hybrid`, backend llamaserver;
  - NPU lane Llama 3.2 3B Q4_0 (`5aa3ece5…`), CPU lane gemma-3-1b (`3a229fec…`), bev decider loaded on the NPU as in
    the saved runs;
  - prompts saved.

  The agent code, configs, knowledge base and runner are byte-identical between the saved runs' commit `41e2bd0` and
  `nd-paper` (`git diff --stat` empty for `fieldmind/`, `configs/`, `data/kb`, `bench/benchmark.py`,
  `scripts/benchmark.sh`).
- **Episodes:** the 18 dev episodes below, none of which the saved runs used. These are the 16 fault episodes plus 2
  normal ones, chosen by rule (all unused fault episodes, then the first two unused normals), not by looking at results:
  `dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow
  dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal
  dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift
  dev_E03_fouling_drift dev_N03_normal dev_N04_normal`.
- **Repeats:** 3 runs of all 18 (tests `m6_new_r1`, `m6_new_r2`, `m6_new_r3`), run one after another on the same board
  boot. Cooling is the runner's own (`--cool-margin 5`, `--cool-max 900`). If the board must be handed back early, the
  completed runs are analysed as they are (2 runs is the minimum for the analysis).
- **Analysis:** `bench/nd_decisions.py` unchanged, as in m5:
  - only aligned ticks (same prompts, belief and facts in every run);
  - levels: reply, reply rank-1, published top cause, top 3, actions, right vs wrong (scored ticks), state, escalation,
    triage, facts;
  - replays under `model`, `hybrid` (recorded), `nudge`, `tiebreak` and `belief_only`;
  - the recorded rule must replay faithfully, or the tool stops.

## Expected, stated before running
1. Reply text differs on a share of aligned ticks similar to m5's (117 / 1,380, 8.5%), since the NPU repeat rate is the
   same.
2. **The published top cause differs on few ticks** (m5: 6 / 1,380), and right vs wrong on fewer.
3. **belief_only never differs** (it takes no model input; this is a check of the tool, not a finding).
4. State and escalation never differ (they are derived from facts, not from the model).

No threshold or rule is tuned on m6. These are dev episodes.

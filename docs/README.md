# docs

Reference documents, guides and hand-off notes. Most of the Markdown files here used to sit at the top of the
repository and were moved on 6 Dec 2026 without changing their text. Paths written inside them are as they were then.

## Source documents (PDF)

| File | What it is |
|---|---|
| `FieldMind_Boiler_Agent_Plan.pdf` | The plan of action: the agent's design, metrics (Q1 to Q6, S1 to S7) and test plan. Constants cite it by section. |
| `Boiler_Failure_Case_Studies_RCA.pdf` | 18 root-cause cases for an AFBC captive boiler. The case library is sourced from it. |
| `Boiler_Tube_Failure_RCA_DSPM_Korba_East.pdf` | 6 cases from a 2 x 250 MW pulverised-coal plant. Wrong asset class: used only for report vocabulary. |
| `multi_agent_plan.pdf` | The multi-agent rebuild: design rules, agents, scheduler, blackboard, build order (phases 0 to 5). |
| `FieldMind_Workflow.pdf` | Diagrams: one tick through the code and the NPU and CPU lanes, single vs multi-agent. |
| `bev_integration_ideas.pdf` | Ideas for using the bev-decider decision model inside FieldMind. |

## guides/

| File | Read it for |
|---|---|
| `GUIDE.md` | The single agent end to end: every data structure and one tick, with real output. |
| `COMPLETE_EXPLANATION.md` | A complete explanation of the single agent. |
| `EXPLANATION.md` | How the project reached the multi-agent build, and the 5 October work. |
| `explanation-2.md` | The multi-agent accuracy fix: what changed and how to benchmark it. |
| `BENCHMARK_GUIDE.md` | `scripts/benchmark.sh`: running episodes on the board and reading the results. |
| `BENCHMARK_COMPARISON_GUIDE.md` | Comparing single-agent and multi-agent board results. |
| `README_MACOS.md` | macOS setup with the QIDK over USB, and the traps that fail silently. |
| `README_SETUP.md` | The multi-agent starter kit. |
| `RESUME_MULTIAGENT.md` | Resume brief for the multi-agent build. |
| `PROMPTS.md` | The multi-agent build split into one Claude Code session per step. |

## handoffs/

Notes written for the person (or Claude session) on the board laptop, one per round of board runs:
`HANDOFF_QIDK.md` (multi-agent with the UI), `HANDOFF_QIDK_BREADTH.md` (Cranfield and TEP),
`HANDOFF_QIDK_ACCURACY.md` (accuracy fixes on Cranfield and TEP), `HANDOFF_SM8650_M9_22.md` (8 Gen 3 nondeterminism
runs), `HANDOFF_BEV_IDEAS.md` and `HANDOFF_BEV_DECIDER_3.md` (bev-decider on the board).

## bev/

The bev-decider (System One) decision model on the board: `BEV_IDEAS_FOR_BENCHMARKS.md` (what was built),
`BEV_MEASUREMENT_PLAN.md` (memory, NPU and power measurement), `BEV_BOARD_ANALYSIS.md` (what was measured and found),
`BEV_CONFORMANCE_FIX.md` (the 8 of 24 mismatch).

## archive/

Early material kept for the record: the first slide deck, the 3 Oct team hand-off PDF and the 7 Oct benchmark zip.

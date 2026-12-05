# reports

One report per build stage or study, written after the work it describes. Most follow the format in `CLAUDE.md`
(status, verification, direction checks, constants, disagreements, blocked items, what could not be verified).

| Reports | Covers |
|---|---|
| `stage3_*`, `stage4_*`, `stage5_case_library.md`, `stage6_*` | Building the simulator, the episodes, the case library and the single agent's bug fixes. |
| `phase0a_*`, `phase0b_*` | Single-agent fixes before the multi-agent build, and the board setup (`phase0b_board_setup.md` holds the model quantization recipe). |
| `multi_*` | The multi-agent build, phase by phase, and its accuracy fix. `multi_agent_architecture.md` is the overview. |
| `b1_*`, `b2_tep_pack.md`, `breadth_benchmarks_overview.*` | Cranfield 2015 and TEP, the breadth benchmarks. |
| `accuracy_fixes.md`, `after_v3_explained.md` | Accuracy work across the three plants. |
| `bev_*` | The bev-decider decision model. |
| `live_display.md`, `monitor_board_resources.md`, `campaign_watch.md` | Tooling. |
| `fieldmind_research_dossier.*` | A research summary of FieldMind. |
| `data/` | Data files that runs and reports read: bev conformance references, sampled public-benchmark questions, phone model records. |
| `nd/` | The nondeterminism study (below). |

## nd/

- `INDEX.md`: one row per run with its folder, what changed and the headline number. Start here.
- `m9_cause_prereg.md`: the registration log. Every board run's design, arms and reading rule were committed here before
  its first call, then the result was added below the registration. Entries are never edited afterwards.
- `model_builds/`: how every model file was built (Hugging Face revisions, commands, sha256, build logs).
- The other files are the module and run reports cited by the index.

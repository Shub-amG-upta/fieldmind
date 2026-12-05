# data

## The synthetic boiler (the main benchmark)

All boiler plant data is synthetic. Nothing here is measured plant data.

| Folder | What it holds |
|---|---|
| `generator/` | `sim.py` (the physics-lite simulator), `episode_build.py` (builds the episodes, including `dev_catalogue()` for the dev set), `notes_gen.py` (engineer notes). |
| `physics/` | Steam tables, drum geometry and `DERIVATIONS.md`. Every constant is derived, cited or fitted, and says which. |
| `kb/` | Asset model, case library (from `docs/Boiler_Failure_Case_Studies_RCA.pdf`), action catalogue, case groups, hold-out list, episode-to-case map. |
| `reference/` | Calibration targets: `fingerprint.json` (real AFBC-class boiler statistics) and `FINGERPRINT.md`, plus Cranfield and TEP fingerprints. The source CSV is not in git. |

Generated folders are not in git (`.gitignore`) and are rebuilt by the generator:

```bash
.venv/bin/python -m data.generator.episode_build                 # the 30 reporting episodes -> data/episodes
.venv/bin/python -m data.generator.episode_build --set dev       # the dev set -> data/episodes_dev
shasum -a 256 -c episodes.sha256                                 # check both against the recorded files
```

The dev set has the same scenarios with new seeds, plus 12 extra no-fault episodes. It is the only set used for
keep/revert decisions. `episodes.sha256` at the top of the repo records every file of both sets.

## Breadth benchmarks (third-party data)

| Folder | Plant | Source |
|---|---|---|
| `cranfield/`, `kb_cranfield/` | Cranfield three-phase flow facility, 2015 | MATLAB File Exchange 50938. The archive `reference/cranfield/cvatutor-1.1.0.zip` is in git (BSD). `cranfield/convert.py` builds the episodes. |
| `tep/`, `kb_tep/` | Tennessee Eastman Process | Rieth et al. 2017 (Harvard Dataverse, CC0, about 1.4 GB, fetched by hand, not in git). `tep/convert.py` builds the episodes. |

The downloaded files and the generated episodes for both are listed in `.gitignore`. Reports: `reports/b1_*.md`
(Cranfield), `reports/b2_tep_pack.md` (TEP), `reports/breadth_benchmarks_overview.md`.

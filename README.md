# FieldMind and NDGuard

Research code, data and papers from the Embedded Systems Workshop project at IIIT Hyderabad (Lab 2, Project 4).

1. **FieldMind**: an offline monitoring agent for a 67 TPH AFBC bi-drum boiler. It turns sensor readings into facts,
   ranks likely causes, and recommends actions from a fixed catalogue. The language model runs on a Qualcomm phone NPU
   (QIDK development boards, Snapdragon 8 Gen 3 and 8 Elite).
2. **The NPU nondeterminism study and NDGuard**: while benchmarking FieldMind we found that the same prompt, sent twice
   with greedy decoding, can return different answers on Qualcomm's Hexagon NPU. The study, its fixes and the NDGuard
   tool became the paper *NDGuard: Detecting and Fixing LLM Inference Nondeterminism on Edge NPUs* (submitted to ACM
   MobiSys 2027, 5 Dec 2026).

**Team.** Shubham Gupta and Gagan Adithya Reddy (joint first), Aarav Muni and Pranav Gangwal, Aryama V Murthy (TA),
Prof. Priyesh Shukla (advisor).

> **All boiler data here is synthetic**, made by `data/generator/`. Cranfield 2015 and TEP are third-party benchmarks
> (see `data/README.md`). The agent is advisory only and never actuates anything.

---

## What is in this repository

| Part | What it is | Where |
|---|---|---|
| Single agent | The original layered agent (L0 ingest to L7 memory). It is the baseline for every multi-agent number. | `fieldmind/agent/` |
| Multi-agent system | Blackboard, scheduler and agents that share an NPU lane and a CPU lane on the board. | `fieldmind/multi/` |
| Benchmarks | 30 synthetic boiler episodes plus a dev set, and the Cranfield 2015 and TEP plants for breadth. Harness, evaluator and board runner. | `data/`, `bench/`, `scripts/` |
| Board results | Every benchmark run, one folder per test name. | `results/benchmarks/` |
| Nondeterminism study | Registered runs, analysis scripts, raw data and the run index. | `reports/nd/`, `results/nd/`, `bench/nd_*.py` |
| The paper | LaTeX sources, built PDFs, task log and notes. | `paper_nd/` |
| NDGuard | The detector, proxy, stress test and the Fix A patch kit. A public copy is at github.com/Shub-amG-upta/ndguard. | `tools/ndguard/` |
| On-device code | bev-decider (C++), LiteRT runners for phones. | `device/` |
| Demo | Same prompt twice, fix off and on, plus the live agent display. | `demo_app/` |
| Presentation material | Slide hand-off notes and figures for the end evaluation. | `ppt_handoff/` |
| Notes and guides | Guides, hand-offs and plans that used to sit at the top level. | `docs/` |

Each of these folders has its own README where more explanation helps.

## Where to start

1. This page.
2. `CLAUDE.md`: the project's working rules. Every number must be derived, cited or fitted; results come only from real
   runs; board runs are registered before they start. Read it before changing anything.
3. `docs/guides/GUIDE.md`: the single agent's data structures and one tick end to end, with real output.
4. `paper_nd/README.md`: the paper, how to build it and where each number comes from.
5. `docs/README.md`: every other guide, plan and hand-off.

---

## Setup and a first run (laptop only, no board)

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m data.generator.episode_build                     # the 30 reporting episodes
.venv/bin/python -m data.generator.episode_build --set dev           # the dev set
.venv/bin/python -m pytest                                                # the test suite (tests/)
.venv/bin/python run_demo.py --episode ep_A01_fcv_seize --verbose        # one episode, mock backend
.venv/bin/python run_demo.py --all --arch multi                          # every episode, multi-agent
```

The agent core in `fieldmind/` uses only the standard library plus PyYAML, so it can be copied to a device. The
`mock` backend does no reasoning: its numbers measure the deterministic checks and retrieval only. On macOS read
`docs/guides/README_MACOS.md` first.

Keep/revert decisions use the dev set (`data/episodes_dev`, see "Dev set rule" in `CLAUDE.md`). The 30 reporting
episodes are run once per phase to report, never to decide.

## Running on the boards

- Boards: Qualcomm QIDK with Snapdragon 8 Gen 3 (SM8650, Hexagon v75) and 8 Elite (SM8750, Hexagon v79).
- llama.cpp is pinned to tag `b11371`, commit `99b95488c`, built in `ghcr.io/snapdragon-toolchain/arm64-android:v0.7`
  with the `arm64-android-snapdragon-release` preset. Board rules (library paths, `-c 4096 -np 1`, `--cache-ram 0`,
  checking NPU offload in the startup log) are in `CLAUDE.md` under "The board".
- Two `llama-server` lanes: NPU on port 8080, CPU on port 8081. Start and stop them with `bench/board.py`
  (`.venv/bin/python -m bench.board start npu <model.gguf>`), or the `/board-up` skill in `.claude/skills/`.
- Benchmarks on the board: `scripts/benchmark.sh <test name> <episode> ...` (guide: `docs/guides/BENCHMARK_GUIDE.md`).
  Results land in `results/benchmarks/<test name>/`.
- Agent code runs on the laptop; only model calls run on the board.

## Reproducing the paper

- **Build the PDF**: `cd paper_nd/latex && ./build_both.sh` (needs `tectonic`). It builds `paper.pdf` (12-page
  version) and `paper_full_draft.pdf` (with the appendix, the submitted version).
- **Every number has a run behind it.** Each board run was registered in `reports/nd/m9_cause_prereg.md` before its
  first call. `reports/nd/INDEX.md` maps each run to its folder in `results/nd/` and its headline number. The analysis
  scripts are `bench/nd_*.py`, and their tests are `tests/test_nd_*.py`.
- **Models**: the GGUF files are not in git (size). Rebuild them with `bench/build_candidate_gguf.sh`,
  `bench/build_sweep_models.sh` and `bench/build_f16_s226.sh` at llama.cpp `99b95488c`, using the Hugging Face source
  revisions in `reports/nd/model_builds/`. Check each result against the sha256 in `bench/board.py` (`CANDIDATES`).
- **Fix A** (HMX matrix multiplies on one HVX thread): `tools/ndguard/fixkit/` holds the patch, `BUILD.md` and the
  manifest.
- **Stress test any device**: `python -m ndguard stress run ...` in `tools/ndguard/` (about 30 minutes).

---

## Layout

```
fieldmind/        the agent (stdlib only): agent/ single agent, multi/ multi-agent, runtime/ model backends,
                  assets/ boiler, Cranfield and TEP plant models, kb/ knowledge stores, schemas.py
data/             generator/ simulator, physics/ derivations, kb*/ case libraries, cranfield/ and tep/ converters,
                  reference/ calibration fingerprints
configs/          base.yaml (every decision variable) and overlays (accuracy, bev, cranfield, tep, v3, fast)
bench/            harness, evaluator, board tools, model builds, nondeterminism analyses (nd_*)
scripts/          benchmark.sh and campaign drivers
tests/            pytest suite
results/          benchmarks/ board runs, nd/ nondeterminism runs, baselines/, presentation_benchmark/
reports/          one report per build stage or study; nd/ is the nondeterminism study
paper_nd/         the paper (latex/), task log (TASKS.md), patches/, notes
tools/ndguard/    NDGuard package, fix kit, tests
device/           bev-decider C++ and Android build, LiteRT phone runners
demo_app/         the fix off / fix on demo and the live display
ppt_handoff/      end-evaluation slide material
docs/             plan PDFs, RCA case studies, guides/, handoffs/, bev/, archive/
.claude/          Claude Code project settings, skills (/bench, /board-up) and a phase-review agent
run_demo.py       command-line entry point for one or all episodes
```

---

## Branch history

On 6 Dec 2026 all branches were folded into `main` and then deleted. **Every former branch tip is kept as a tag
`archive/<branch name>`**, so nothing was lost: `git checkout archive/<name>` restores it exactly.

**Merged into `main`:** `nd-paper` (the nondeterminism study and the paper), `pixel9a-npu` (the Pixel 9a test),
`sm8650-m9-22`, `multi-agent-p4`, `demo-app` and `live-display`, together with every branch they already contained
(`mtk-compile`, `nd-s160-s163`, `accuracy-fixes`, `breadth-cranfield`, `breadth-tep`, `bev-ideas`, `bev-ideas-results`,
`bev-decider-3`, `demo`, `multi-agent`, `multi-agent-p3` and two session branches).

**Not merged, kept only as tags.** Their benchmark code (`bench/benchmark.py`, `bench/board.py`, `configs/base.yaml`)
differs from `main`'s, so merging would have changed code that produced stored results. Check out the tag to use them.

| Tag | What it holds |
|---|---|
| `archive/fe-baseline` | The "does the on-device LLM earn its cost" study, to 16 Nov: gate stage 1 (registered amendments and report), FaultExplainer TEP cases, the 4-bit yes/no reading tests (A5, A9), H5 on more models. Contains `bc-runs` (except one commit), `bc-build`, `sched-study`, `accuracy-board-runs` and `laya`. |
| `archive/bc-runs` | The same line as `fe-baseline`, plus one commit of its own. |
| `archive/laya-board-runs` | Laya as the System One model on the board's NPU (Tracks B and C, 7 to 8 Nov). |
| `archive/bev-decider-2` | bev-decider weights split and board tooling, and accuracy-fix candidates A and B (7 to 8 Oct). Contains `bev-decider` and `multi-agent-fix`. |

Older tags: `phase0a`, `single-agent-v3`, `multi-phase1`.

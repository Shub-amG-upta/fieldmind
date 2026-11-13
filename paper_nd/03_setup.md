# 3 Setup (draft)

Every figure here names its source. All plant data is synthetic. The agent code runs on a laptop; only
model calls run on the board. No energy is measured (the board has no power sensor).

## 3.1 Board and build
- **Board 1:** Qualcomm QIDK, Snapdragon 8 Gen 3 (SM8650), Hexagon v75 NPU, 4 HVX threads and 1 HMX unit.
- **Board 2:** a Snapdragon 8 Elite (SM8750) development board, Hexagon v79 NPU, 6 HVX threads and 1 HMX unit (Sections
  4.6 and 5.3).
  - **Build:** the same pinned commit, rebuilt in Docker with the v79 library.
  - **Checks:** package and model sha256 equal on laptop and board; `--version` prints commit 99b95488c.
  - **Board 2's power readings** come from an emulated battery and do not follow load, so no energy is reported.
- **Thread count:** `GGML_HEXAGON_NHVX` sets the HVX thread count in Section 5 (default: all threads).
- llama.cpp tag `b11371`, commit `99b95488cac0f00ce3f05af113a8c1e287753f87`, built in
  `ghcr.io/snapdragon-toolchain/arm64-android:v0.7` with the `arm64-android-snapdragon-release` preset
  (`CLAUDE.md`, "The board"; `reports/phase0b_board_setup.md`). Every lane must print `commit 99b95488c` for
  `llama-server --version`. The Section 5 builds are the exception, kept in a separate folder.
- Two persistent `llama-server` processes ("lanes"): NPU lane `--device HTP0 -ngl 99`, CPU lane
  `--device none -ngl 0`. Both use `-c 4096 -np 1 --cache-ram 0 -lv 4 -fit off`, the same for every model
  (`bench/board.py`, `lane_command`). NPU use is accepted only when the startup log shows a nonzero HTP0
  buffer and all layers offloaded, the output layer included. Saved runs show 29/29 layers and a
  1,911.90 MiB HTP0 buffer for Llama 3.2 3B (`results/benchmarks/bevideas_A1/*.lanes.txt`). The token
  embedding lookup runs on the CPU (`reports/phase0b_board_setup.md`, diagnostic launch).

## 3.2 Models
- Llama-3.2-3B-Instruct, quantised to the project recipe: every weight matrix Q4_0, token embedding and
  output Q8_0 (`llama-quantize --pure --token-embedding-type q8_0 --output-tensor-type q8_0 ... Q4_0`,
  `bench/build_candidate_gguf.sh`). Published "Q4_0" files contain K-quant or Q4_1 tensors, which run on
  the CPU instead of the HTP (`reports/phase0b_board_setup.md`, human decision on the recipe). The same GGUF
  file, checked by sha256, is used on both lanes in Section 4.
- **Other models, the same recipe:** Qwen3-1.7B, gemma-3-1b-it-qat and Qwen2.5-0.5B-Instruct (Q4_0, token embedding and
  output Q8_0).
- **8-bit Llama:** a Q8_0 Llama 3.2 3B (`--pure`, same weights) for the 8-bit arm of Section 5.2.
- **Checks:** every file is checked by sha256 against `bench.board.CANDIDATES` before a server may load it.

## 3.3 Requests
The requests are the diagnostician calls the multi-agent system actually made on 10 dev episodes, taken
from saved board runs (`results/benchmarks/bevideas_A1`, `A2`, `A3`, `A_meas`, `A_soak`). Each is rebuilt
exactly as the system sent it: the saved prompt, an answer cap of 60 tokens, temperature 0, seed 0,
`cache_prompt: false`, and the GBNF grammar for the lines that prompt showed (`bench/nd_repeat.py`). Of
the requests seen in all 5 runs, 406 rebuild so that their grammar accepts every saved reply; 100 of them
were drawn with seed 0 before any new run (`reports/data/nd_requests.json`). Prompts are 526–865 tokens
(median 725) and replies 22–46 tokens (median 31), as counted by the server in run A1 (406 calls).

A replayed request is accepted as faithful only if the board's replies land in that request's saved set
(module 1 checks this first).

## 3.4 The agent and its merge rules
A tick (30 s of synthetic plant data) passes through a code-only hard path: sensor checks emit facts, a
retriever ranks cases from a 13-case library (`data/kb/case_library.json`, drawn from 18 RCA case
studies, some held out) and keeps a log-odds belief over them, and a gate publishes
the assessment. Diagnostician models see the facts and the retrieved cases as numbered lines. They answer
with line numbers only. The gate checks every cited fact against the facts the code emitted, then merges
the answer into the published ranking under one merge rule (`fieldmind/multi/merge_rules.py`):

| rule | what the model can change |
|---|---|
| `model` | the model's order wins (the original single-agent merge) |
| `hybrid` | the model leads only when belief is weak or tied, and may not promote a case with no moving signature; otherwise as `nudge` |
| `nudge` | each fresh answer adds a capped offset to belief's log-odds for its rank-1 and rank-2 cases |
| `tiebreak` | the model may reorder only cases within a band of belief's best |
| `belief_only` | nothing: the answer is logged and ignored |

Plant state, escalation, triage and facts come from code only. Actions come from a fixed catalogue and
follow the published top cause.

Replay (`bench/replay_multi.py`) applies any rule to the same saved answers without the board. For the
saved `hybrid` runs it reproduces the published ranking on 6,900 of 6,900 tick-runs
(`reports/nd/m5_decisions.md`). A replay can't re-run the verifier, whose prompt holds the published claims.
On these answers the verifier never changes the order (measured, same report).

## 3.5 Episodes and the dev/final split
Dev episodes (`data/episodes_dev`, `dev_catalogue()`) are used for designing and deciding everything up to
module 5. Module 6 uses new episodes with new seeds, expectations written down before running, run once
with nothing changed afterwards. The project's 30 reporting episodes are not used in this paper.

## 3.6 What is compared
- Reply level: pairs of replies to the identical request, within one server session and across restarts
  (`bench/nd_repeat.py compare`).
- Decision level: the same tick across repeated runs, only where every run had the same inputs (same
  prompts, belief and facts). Levels: reply text, reply rank-1 case, published top cause and top 3, right vs
  wrong look-alike group on scored ticks (the evaluator's definition), and state, escalation and actions
  (`bench/nd_decisions.py`). Differences on consecutive ticks are also counted as one incident.

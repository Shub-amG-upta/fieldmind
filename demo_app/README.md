# Demo: same prompt, twice (fix off vs fix on)

Start: double-click `start_demo.command`, or `python3 demo_app/server.py` and open http://127.0.0.1:8765.
**Replay only** (the already tested board runs, nothing sent to the board): double-click `start_demo_replay.command`, or
add `--replay` (`./start_demo.command --replay`, `python3 demo_app/server.py --replay`). The Live tab is hidden and the
server refuses every live request. Standard library only; no install. Dark mode throughout.

In Aarav's display every visible label reads "System One" (the 0.4B decision model, bev-decider-0.4B on disk): the
demo server serves his page and its `/state` through itself and renames the labels; his code is unchanged.

The switch at the top chooses between the two demos:
- **Same prompt, twice: fix off vs on** (below).
- **Live agent display (Aarav)**: Aarav Muni's stage display of the FieldMind agent (branch `live-display`, commit
  `fb56d464`, checked out at `.worktrees/live-display`). The page starts his `bench.live_display preview` on port 8090
  and shows it inside: each tick's plant state, the top cause with confidence and cited facts, the actions, and the
  board's units. It replays a recorded board run of the final agent (System One, `results/benchmarks/bev3_armB`, 12
  episodes); choose the episode and the seconds per tick, or open it full screen. For a live run on the board use his
  `bench/benchmark.py --demo` (see `BENCHMARK_GUIDE.md` §4a on that branch). Stopping the demo server stops his display.

## Recorded runs (works anywhere, no board)
Real board runs, Llama 3.2 3B pure Q4_0 on the Snapdragon 8 Elite NPU, llama.cpp b11371, temperature 0, date pinned.

| Tab | Default | Fix | Source |
|---|---|---|---|
| GSM8K, 100 questions × 5 passes | 97 / 100 questions change; 297 "@@@" garbage replies; accuracy 57 → 13% | 0 / 100 change; 72% every pass | M9-41, `results/nd/m9_gsm8k_sm8750` (fix = 3 HVX threads) |
| MMLU, 300 questions × 3 passes | 2 / 300 change (one-letter answers rarely change) | 0 / 300 | M9-S65, `results/nd/m9_mmlu_sm8750` (fix = 3 HVX threads) |
| ALFWorld, 20 games × 5 runs | 19 / 20 games take a different path | 0 / 20 | M9-S203b, `results/nd/m9_s203_sm8750` (fix = HMX on one thread) |
| FieldMind agent, 18 episodes × 2 | 73 / 3,555 ticks get a different reply; top cause, actions, state never change | 0 / 3,560 | M9-S95, `results/nd/m9_agent_sm8750` |

Each question opens on the first pass that differs from pass 1 (default side), with the point where the replies part
highlighted. The pickers choose any two passes. Rebuild the data: `python3 demo_app/build_data.py .worktrees/nd-run18`.

Suggested flow: GSM8K question #0 (pass 1 answers 100, pass 5 is "@@@" garbage, the fix side identical) → ALFWorld
first game (paths split at step 27) → the FieldMind agent tab (73 vs 0) → Live.

## Live on the board
1. Connect the QIDK and `adb forward tcp:8080 tcp:8080`.
2. In the Live tab: "Restart: fix OFF" or "Restart: fix ON". This starts the NPU server from the patched build
   (`/data/local/tmp/llm/nd_m3/pin-hmxcap`, with or without `ND_HMX_NHVX=1`) through `bench.board`, and **stops any
   model server already running on the board**, so the page asks first.
3. Pick a GSM8K/MMLU question (the ones marked "changed when recorded" are good candidates) or type a prompt, set
   repeats, and press "Send it". Replies are compared with the first reply of the batch.

Calls use the experiments' own client (`LlamaServerBackend`): temperature 0, seed 0, no prompt cache, date pinned to
26 Jul 2024, one call at a time. On a cool chip with short prompts most replies repeat even with the fix off (about 1
in 40 changes); long prompts and a warm chip make it show. If the live run shows no difference, say so and switch to
the recorded runs, which are the measured result.

Settings (environment): `FIELDMIND_ND_REPO` (default `../.worktrees/nd-run18`), `FIELDMIND_PYTHON`,
`FIELDMIND_MODEL`, `FIELDMIND_FIX_PKG`, `DEMO_PORT`.

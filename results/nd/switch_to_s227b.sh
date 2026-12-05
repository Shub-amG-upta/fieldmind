#!/bin/zsh
# Shubham 2026-12-02 ~19:10: NDGuard on Genie / LiteRT is first priority. Pause M9-S226b batch 2 at the next arm boundary
# (the driver logs "<combo> <arm> done:" and then only cools; no server runs then), run M9-S227b, then resume batch 2.
set -u
cd /Users/shubhamgupta/Desktop/field-mind/.worktrees/nd-run18
export ANDROID_SERIAL=1d9c8f40
LOG=results/nd/m9_s226_sm8750/rotate.log; say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
n0=$(grep -c " done: rows" results/nd/m9_s226_sm8750/m9.log)
until [ $(grep -c " done: rows" results/nd/m9_s226_sm8750/m9.log) -gt $n0 ]; do sleep 5; done
pkill -f chain_s226b_sm8750.sh; pkill -f "run_m9_s226.sh sm8750"; pkill -f nd_queue.sh; sleep 3
say "batch 2 paused at the arm boundary after: $(grep ' done: rows' results/nd/m9_s226_sm8750/m9.log | tail -1 | cut -c1-80)"
p=$(adb shell pidof llama-server < /dev/null | tr -d '\r'); [ -n "$p" ] && { env -u PYTHONPATH .venv/bin/python -m bench.board stop < /dev/null; say "stopped a leftover llama-server ($p)"; }
say "starting M9-S227b"
zsh results/nd/run_m9_s227b.sh > results/nd/m9_s227b_sm8750.out 2>&1 < /dev/null
say "M9-S227b driver exit $?; resuming batch 2"
zsh results/nd/chain_s226b_sm8750.sh > results/nd/chain_s226b_sm8750.resume.out 2>&1 < /dev/null

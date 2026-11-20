#!/bin/zsh
# Replaces chain_sm8650_k.sh (Shubham 20 Nov: LiteRT NPU built here, NPU runs first). Stops chain_k (no trap; its running
# run_m9_s84_q.sh keeps going), then: M9-S101 (LiteRT on the NPU), M9-S97 (1B on v75), M9-S87. Deletes nothing itself.
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
run() { if [ -e results/nd/$1 ]; then say "start: $*"; zsh results/nd/$1 ${@:2}; say "end ($?): $*"; else say "skip (no driver): $1"; fi; }
pkill -f "chain_sm8650_k.sh"; sleep 2
say "chain_l start: chain_k stopped (M9-S101 LiteRT NPU added before M9-S97); waiting for run_m9_s84_q.sh"
while pgrep -f "run_m9_s84_q.sh" > /dev/null; do sleep 30; done
say "end: run_m9_s84_q.sh (seen by chain_l)"
env -u PYTHONPATH .venv/bin/python -m bench.board stop > /dev/null 2>&1
run run_m9_s101.sh
run run_m9_s97.sh sm8650
run run_m9_s87_q.sh
say "chain_l done"

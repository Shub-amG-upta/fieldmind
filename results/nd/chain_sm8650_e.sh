#!/bin/zsh
# Replaces chain_sm8650_c.sh and _d.sh (both edited while running, so stopped; M9-S93 left running untouched).
# Waits for M9-S93, then ST-1 (8.1-8.3; Shubham 19 Nov: 8.x first), M9-S94, M9-S87. Deletes nothing.
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
run() { if [ -e results/nd/$1 ]; then say "start: $*"; zsh results/nd/$1 ${@:2}; say "end ($?): $*"; else say "skip (no driver): $1"; fi; }
say "chain_e start: chain_c stopped (file edited while running); M9-S93 still running, waiting for it"
while pgrep -f run_m9_s93.sh > /dev/null; do sleep 60; done
say "M9-S93 ended (see m9_agent_sm8650/m9.log)"
run run_st1.sh sm8650
run run_m9_s97.sh sm8650
run run_m9_s94.sh
run run_m9_s87.sh
say "chain_e done"

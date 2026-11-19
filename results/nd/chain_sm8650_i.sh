#!/bin/zsh
# Replaces chain_sm8650_h.sh (Shubham 20 Nov 03:20: add the ST-2 arm A rerun). Stops chain_h (no trap; its running run_st2.sh
# keeps going), waits for run_st2.sh to finish, then ST-2a, M9-S93 F_b / D_b, M9-S97, M9-S94, M9-S87. Deletes nothing.
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
run() { if [ -e results/nd/$1 ]; then say "start: $*"; zsh results/nd/$1 ${@:2}; say "end ($?): $*"; else say "skip (no driver): $1"; fi; }
pkill -f "chain_sm8650_h.sh"; sleep 2
say "chain_i start: chain_h stopped (ST-2a added, Shubham); waiting for run_st2.sh"
while pgrep -f "run_st2.sh" > /dev/null; do sleep 30; done
say "end: run_st2.sh (seen by chain_i)"
run run_st2a.sh
run run_m9_s93_resume2.sh
run run_m9_s97.sh sm8650
run run_m9_s94.sh
run run_m9_s87.sh
say "chain_i done"

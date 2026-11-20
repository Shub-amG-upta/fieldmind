#!/bin/zsh
# SM8650 restart after the 13:51 stop (Shubham, 19 Nov 18:17): M9-S93, then ST-1 (8.1-8.3; Shubham 19 Nov: 8.x first), M9-S94, M9-S87.
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
run() { if [ -e results/nd/$1 ]; then say "start: $*"; zsh results/nd/$1 ${@:2}; say "end ($?): $*"; else say "skip (no driver): $1"; fi; }
say "chain_c start (board back after the stop)"
run run_m9_s93.sh
run run_st1.sh sm8650
run run_m9_s94.sh
run run_m9_s87.sh
say "chain_c done"

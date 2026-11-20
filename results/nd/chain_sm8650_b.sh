#!/bin/zsh
# SM8650 re-order (Shubham, 19 Nov 10:23; prereg order note): runs in M9-S84's slot of chain_sm8650.sh.
# M9-S92 (1.2b), then 7.1 and 7.5 if their drivers exist (each checks its own registration); missing ones are skipped
# so the board is never idle (chain_sm8650.sh then runs M9-S87). Deletes nothing.
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
run() { if [ -e results/nd/$1 ]; then say "start: $*"; zsh results/nd/$1 ${@:2}; say "end ($?): $*"; else say "skip (no driver yet): $1"; fi; }
run run_m9_s92.sh
run run_m9_s93.sh
run run_m9_s94.sh
say "chain_b done; chain_sm8650.sh continues (M9-S87)"

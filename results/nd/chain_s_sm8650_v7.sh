#!/bin/zsh
# SM8650 queue v7 (S; Shubham 24 Nov: "queue the new tasks on both boards according to importance"): M9-S175 (frozen margin law on a
# fresh session; #7) -> M9-S156 (filler, re-queued after being stopped at 15:33). Runs each driver once, in order. Deletes nothing; no trap.
#   nohup caffeinate -dimsu zsh results/nd/chain_s_sm8650_v7.sh > results/nd/chain_s_sm8650_v7.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_s_sm8650_v7.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "chain v7 start"
say "M9-S175 starts"
BT=results/nd/m9_s171_sm8650/build_record_from_origin.txt WAIT_FOR=none-xyz zsh results/nd/run_m9_s175.sh sm8650 >> results/nd/m9_s175_sm8650.out 2>&1 < /dev/null
say "M9-S175 ended rc=$?"
say "M9-S156 starts"
WAIT_FOR=none-xyz zsh results/nd/run_m9_s156.sh >> results/nd/m9_s156.out 2>&1 < /dev/null
say "M9-S156 ended rc=$?"
say "chain v7 done"

#!/bin/zsh
# SM8650 chain v14 (S, 25 Nov; Shubham: "add the chain"): after chain v12 (S178 -> S179 -> S180): M9-S183 (ndguard end to end on the released fix kit), then the rest of
# M9-S156 (the filler, last). Replaces chain v13 (which only waited for v12 and then ran M9-S156). Deletes nothing. No trap.
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_s_sm8650_v14.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "chain v14 start; waiting for chain v12"
while pgrep -f "zsh results/nd/chain_s_sm8650_v12.sh" > /dev/null; do sleep 30; done
say "chain v12 ended"; say "M9-S183 starts"
zsh results/nd/run_m9_s183.sh sm8650 >> results/nd/m9_s183_sm8650.out 2>&1 < /dev/null
say "M9-S183 ended rc=$?"; say "M9-S156 (rest) starts"
WAIT_FOR=none-xyz zsh results/nd/run_m9_s156.sh >> results/nd/m9_s156.out 2>&1 < /dev/null
say "M9-S156 ended rc=$?"

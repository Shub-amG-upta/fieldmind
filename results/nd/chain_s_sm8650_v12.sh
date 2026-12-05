#!/bin/zsh
# SM8650 chain v12 (S, 25 Nov; Shubham: "queue other runtimes, cost and energy, scale"): after chain v11 (S156 -> S178 -> S179): M9-S180 (E5, energy of the fix on two more models). Deletes nothing. No trap.
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_s_sm8650_v12.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "chain v12 start; waiting for chain v11"
while pgrep -f "zsh results/nd/chain_s_sm8650_v11.sh" > /dev/null; do sleep 30; done
say "chain v11 ended"; say "M9-S180 starts"
zsh results/nd/run_m9_s180.sh >> results/nd/m9_s180.out 2>&1 < /dev/null
say "M9-S180 ended rc=$?"

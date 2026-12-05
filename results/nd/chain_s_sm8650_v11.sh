#!/bin/zsh
# SM8650 queue v11 (S; Shubham 25 Nov ~01:35: "yes do a, b, c, d"): waits for chain v10 (M9-S156 -> M9-S178) to end, then M9-S179 (weight format x model).
# Runs the driver once. Deletes nothing itself (the driver only removes its own hash-verified Q8_0 / F16 files if space is short); no trap.
#   nohup caffeinate -dimsu zsh results/nd/chain_s_sm8650_v11.sh > results/nd/chain_s_sm8650_v11.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_s_sm8650_v11.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "chain v11 start; waiting for chain v10 (M9-S156 -> M9-S178) to end"
while pgrep -f "zsh results/nd/chain_s_sm8650_v10.sh" > /dev/null; do sleep 30; done
say "chain v10 ended"
say "M9-S179 starts"
zsh results/nd/run_m9_s179.sh sm8650 >> results/nd/m9_s179_sm8650.out 2>&1 < /dev/null
say "M9-S179 ended rc=$?"

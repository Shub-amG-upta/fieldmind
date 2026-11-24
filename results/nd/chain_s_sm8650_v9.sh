#!/bin/zsh
# SM8650 queue v9 (S; Shubham 24 Nov ~23:50: TA's quantization question; fillers last): waits for the running M9-S177 driver, then M9-S178
# (quantization x chip; exits "not run" and moves on if the Q8_0 file is not on the board or in ~/Downloads), then M9-S156 (filler).
# Runs each driver once, in order. Deletes nothing; no trap.
#   nohup caffeinate -dimsu zsh results/nd/chain_s_sm8650_v9.sh > results/nd/chain_s_sm8650_v9.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_s_sm8650_v9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "chain v9 start; waiting for the M9-S177 driver to end"
while pgrep -f "zsh results/nd/run_m9_s177.sh" > /dev/null; do sleep 30; done
say "M9-S177 driver ended"
say "M9-S178 starts"
zsh results/nd/run_m9_s178.sh sm8650 >> results/nd/m9_s178_sm8650.out 2>&1 < /dev/null
say "M9-S178 ended rc=$?"
say "M9-S156 starts"
WAIT_FOR=none-xyz zsh results/nd/run_m9_s156.sh >> results/nd/m9_s156.out 2>&1 < /dev/null
say "M9-S156 ended rc=$?"
say "chain v9 done"

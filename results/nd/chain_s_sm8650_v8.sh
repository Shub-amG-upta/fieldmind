#!/bin/zsh
# SM8650 queue v8 (S; Shubham 24 Nov ~19:50: "do b": M9-S177 before the filler M9-S156): waits for the running M9-S175 driver, then M9-S177
# (registered f84cea57), then M9-S156 (filler, last). Runs each driver once, in order. Deletes nothing; no trap.
#   nohup caffeinate -dimsu zsh results/nd/chain_s_sm8650_v8.sh > results/nd/chain_s_sm8650_v8.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_s_sm8650_v8.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "chain v8 start; waiting for the M9-S175 driver to end"
while pgrep -f "run_m9_s175.sh sm8650" > /dev/null; do sleep 30; done
say "M9-S175 driver ended"
say "M9-S177 starts"
zsh results/nd/run_m9_s177.sh >> results/nd/m9_s177_sm8650.out 2>&1 < /dev/null
say "M9-S177 ended rc=$?"
say "M9-S156 starts"
WAIT_FOR=none-xyz zsh results/nd/run_m9_s156.sh >> results/nd/m9_s156.out 2>&1 < /dev/null
say "M9-S156 ended rc=$?"
say "chain v8 done"

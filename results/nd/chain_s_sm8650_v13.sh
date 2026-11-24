#!/bin/zsh
# SM8650 chain v13 (S, 25 Nov; Shubham: "dont let filler complete", then fillers last): the rest of M9-S156 after chain v12 (S178 -> S179 -> S180).
# M9-S156 was stopped at 02:37 inside arm S2_a (74 of 100 calls; partial files renamed *.void_stopped_0237.*); its driver skips S1_a (done) and runs S2_a, S2_b, S1_b. Deletes nothing. No trap.
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_s_sm8650_v13.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "chain v13 start; waiting for chain v12"
while pgrep -f "zsh results/nd/chain_s_sm8650_v12.sh" > /dev/null; do sleep 30; done
say "chain v12 ended"; say "M9-S156 (rest) starts"
WAIT_FOR=none-xyz zsh results/nd/run_m9_s156.sh >> results/nd/m9_s156.out 2>&1 < /dev/null
say "M9-S156 ended rc=$?"

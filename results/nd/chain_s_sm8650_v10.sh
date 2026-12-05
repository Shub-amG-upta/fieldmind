#!/bin/zsh
# SM8650 queue v10 (S; Shubham 25 Nov ~01:15: the Q8_0 file was found on the pendrive, sha256 verified, copied to ~/Downloads): waits for the running
# M9-S156 driver (chain v9's last step) to end, then M9-S178 (quantization x chip). Runs the driver once. Deletes nothing; no trap.
#   nohup caffeinate -dimsu zsh results/nd/chain_s_sm8650_v10.sh > results/nd/chain_s_sm8650_v10.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_s_sm8650_v10.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "chain v10 start; waiting for the M9-S156 driver to end"
while pgrep -f "zsh results/nd/run_m9_s156.sh" > /dev/null; do sleep 30; done
say "M9-S156 driver ended"
say "M9-S178 starts"
zsh results/nd/run_m9_s178.sh sm8650 >> results/nd/m9_s178_sm8650.out 2>&1 < /dev/null
say "M9-S178 ended rc=$?"

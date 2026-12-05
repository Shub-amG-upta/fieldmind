#!/bin/zsh
# chain_m (S, 20 Nov 21:02): after M9-S87 (run_m9_s87_q.sh) ends, run M9-S106 (7.3 twin) from the up-to-date worktree nd-run2.
# No trap; kills nothing.
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "chain_m start: M9-S106 (7.3 twin) after M9-S87; waiting for run_m9_s87_q.sh"
while pgrep -f "run_m9_s87_q.sh" > /dev/null; do sleep 60; done
say "end: run_m9_s87_q.sh (seen by chain_m)"
say "start: run_m9_s106.sh (worktree nd-run2)"
(cd ../nd-run2 && zsh results/nd/run_m9_s106.sh > results/nd/m9_s106.out 2>&1 < /dev/null); say "end ($?): run_m9_s106.sh"

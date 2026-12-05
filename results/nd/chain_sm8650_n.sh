#!/bin/zsh
# chain_n (S, 20 Nov 23:42, Shubham: "continue the run"): waits for the SM8650 to be plugged in, then resumes M9-S87
# (Q_a kept; L_a L_b Q_b) and then M9-S106 (7.3 twin, worktree nd-run2). No trap; kills nothing.
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "chain_n start: waiting for the SM8650 (ab8f6592)"
until adb devices | grep -q "^ab8f6592[[:space:]]*device"; do sleep 20; done
sleep 30
say "SM8650 connected; start: run_m9_s87_q.sh (resume)"
zsh results/nd/run_m9_s87_q.sh > results/nd/m9_s87_resume.out 2>&1 < /dev/null; say "end ($?): run_m9_s87_q.sh"
say "start: run_m9_s106.sh (worktree nd-run2)"
(cd ../nd-run2 && zsh results/nd/run_m9_s106.sh > results/nd/m9_s106.out 2>&1 < /dev/null); say "end ($?): run_m9_s106.sh"

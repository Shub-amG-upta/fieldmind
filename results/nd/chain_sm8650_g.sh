#!/bin/zsh
# Replaces chain_sm8650_f.sh (Shubham 19 Nov 20:47: pause M9-S93 now, 8.1-8.3 first). M9-S93 was stopped mid-F_a (partial
# set aside, not scored). Runs ST-1, then M9-S93 resume (F_a, F_b, D_b), M9-S97, M9-S94, M9-S87. Deletes nothing.
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log; M9LOG=results/nd/m9_agent_sm8650/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
run() { if [ -e results/nd/$1 ]; then say "start: $*"; zsh results/nd/$1 ${@:2}; say "end ($?): $*"; else say "skip (no driver): $1"; fi; }
say "chain_g start: M9-S93 stopped mid-F_a (Shubham); ST-1 now"
run run_st1.sh sm8650
run run_m9_s93_resume.sh
run run_m9_s97.sh sm8650
run run_m9_s94.sh
run run_m9_s87.sh
say "chain_g done"

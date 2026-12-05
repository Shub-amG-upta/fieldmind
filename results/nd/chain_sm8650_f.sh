#!/bin/zsh
# Replaces chain_sm8650_e.sh (Shubham 19 Nov ~20:45: "move 8.x up the board"). Stops M9-S93 at an arm boundary (after
# F_a ends, during its cooling wait, so no call is lost), runs ST-1 (8.1-8.3), then resumes M9-S93 (its loop skips done
# arms: F_b, D_b), then M9-S97, M9-S94, M9-S87. Deletes nothing.
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log; M9LOG=results/nd/m9_agent_sm8650/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
run() { if [ -e results/nd/$1 ]; then say "start: $*"; zsh results/nd/$1 ${@:2}; say "end ($?): $*"; else say "skip (no driver): $1"; fi; }
say "chain_f start: 8.x moved ahead of M9-S93's F_b / D_b (Shubham); waiting for 'arm F_a end'"
while pgrep -f run_m9_s93.sh > /dev/null && ! grep -q "arm F_a end" $M9LOG; do sleep 30; done
if pgrep -f run_m9_s93.sh > /dev/null; then
  while pgrep -f "scripts/benchmark.sh m9s93_" > /dev/null; do sleep 10; done
  pkill -f run_m9_s93.sh; sleep 5
  echo "$(date '+%F %T') M9-S93 paused after F_a by chain_f (8.x moved ahead, Shubham); resumes F_b, D_b after ST-1" >> $M9LOG
  say "M9-S93 paused after F_a"
fi
run run_st1.sh sm8650
run run_m9_s93_resume.sh
run run_m9_s97.sh sm8650
run run_m9_s94.sh
run run_m9_s87.sh
say "chain_f done"

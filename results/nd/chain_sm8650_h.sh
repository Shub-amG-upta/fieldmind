#!/bin/zsh
# Replaces chain_sm8650_g.sh (Shubham 20 Nov ~01:00: Genie under harsher stress, 8.x first). Waits for M9-S93's F_a to end,
# pauses M9-S93 at that arm boundary (no call lost), runs ST-2, then resumes M9-S93 (F_b, D_b; run_m9_s93_resume2.sh, cutoff
# 20:00), M9-S97, M9-S94, M9-S87. Deletes nothing.
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log; M9LOG=results/nd/m9_agent_sm8650/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
run() { if [ -e results/nd/$1 ]; then say "start: $*"; zsh results/nd/$1 ${@:2}; say "end ($?): $*"; else say "skip (no driver): $1"; fi; }
say "chain_h start: ST-2 (Genie, harsher stress) after M9-S93 F_a; waiting for 'arm F_a end'"
while pgrep -f "run_m9_s93_resume.sh" > /dev/null && ! grep -q "arm F_a end" $M9LOG; do sleep 30; done
if pgrep -f "run_m9_s93_resume.sh" > /dev/null; then
  while pgrep -f "bench/benchmark.py m9s93_" > /dev/null; do sleep 10; done
  pkill -f "run_m9_s93_resume.sh"; sleep 5
  echo "$(date '+%F %T') M9-S93 paused after F_a by chain_h (ST-2 first, Shubham); resumes F_b, D_b after ST-2" >> $M9LOG
  say "M9-S93 paused after F_a"
fi
env -u PYTHONPATH .venv/bin/python -m bench.board stop > /dev/null 2>&1
run run_st2.sh
run run_m9_s93_resume2.sh
run run_m9_s97.sh sm8650
run run_m9_s94.sh
run run_m9_s87.sh
say "chain_h done"

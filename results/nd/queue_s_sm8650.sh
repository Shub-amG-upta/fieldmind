#!/bin/zsh
# Shubham's SM8650 queue (paper_nd/TASKS.md #7 then #8): wait for M9-22 to finish, then the M9-13 resume (only if M9-22
# logged "M9-22 done"), then M9-S8 (Genie). Each step is its own pre-registered driver; this file only orders them.
#   nohup caffeinate -dimsu zsh results/nd/queue_s_sm8650.sh > results/nd/queue_s.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
LOG=results/nd/queue_s.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "queue start"
while pgrep -f "results/nd/run_m9_22.sh" > /dev/null; do sleep 60; done
if tail -5 results/nd/m9_wait_sm8650/m9.log | grep -q "M9-22 done"; then
  say "M9-22 done; M9-13 resume starts"
  zsh results/nd/run_m9_13_resume.sh > results/nd/m9_13_resume.out 2>&1 < /dev/null; say "M9-13 resume exited rc=$?"
else
  say "M9-22 ended without 'M9-22 done'; resume and Genie not started"; exit 1
fi
say "M9-S8 (Genie) starts"
zsh results/nd/run_m9_s8.sh > results/nd/m9_s8.out 2>&1 < /dev/null; say "M9-S8 exited rc=$?"
say "queue done"

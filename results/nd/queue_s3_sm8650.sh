#!/bin/zsh
# Shubham's SM8650 queue, part 3: after queue_s2 (A9b, #6c) -> M9-S8 Genie (#8, rerun after the profile-file fix) -> #11 speed.
#   nohup caffeinate -dimsu zsh results/nd/queue_s3_sm8650.sh > results/nd/queue_s3.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
LOG=results/nd/queue_s.log
say() { echo "$(date '+%F %T') [q3] $*" | tee -a $LOG; }
say "queue part 3 start (waits for queue_s2_sm8650.sh)"
while pgrep -f "results/nd/queue_s2_sm8650.sh" > /dev/null; do sleep 60; done
say "M9-S8 (Genie) starts"; zsh results/nd/run_m9_s8.sh > results/nd/m9_s8.out 2>&1 < /dev/null; say "M9-S8 exited rc=$?"
say "#11 speed starts"; zsh results/nd/run_speed_sm8650.sh > results/nd/speed.out 2>&1 < /dev/null; say "#11 speed exited rc=$?"
say "queue part 3 done"

#!/bin/zsh
# m6: rerun r3's dev_B03_tube_leak_slow on the new boot (its run 1 had 241/241 unusable calls: board unplugged mid-episode).
# Waits for the r3 batch (run_m6_r3_after_break.sh, pid $WAITPID) to end, then runs the one episode once more (--again).
set -u
cd "${0:A:h}/../.."
while kill -0 ${WAITPID:-56212} 2>/dev/null; do sleep 15; done
echo "$(date '+%F %T') m6_new_r3 B03 rerun start (--again)" >> results/nd/m6.log
env -u PYTHONPATH scripts/benchmark.sh m6_new_r3 dev_B03_tube_leak_slow --again --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain > results/nd/m6_new_r3_b03.out 2>&1
echo "$(date '+%F %T') m6_new_r3 B03 rerun end rc=$?" >> results/nd/m6.log

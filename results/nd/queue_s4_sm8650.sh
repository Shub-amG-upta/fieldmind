#!/bin/zsh
# Shubham's SM8650 queue from 2026-11-15 ~00:50 (replaces the waiting queue_s2/queue_s3; A9b keeps running):
# A9b (already running) -> #12 (A10, fe-baseline worktree) -> #6c -> #8 Genie (M9-S8) -> #11 speed.
#   nohup caffeinate -dimsu zsh results/nd/queue_s4_sm8650.sh > results/nd/queue_s4.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
FEB=${FEB:-/private/tmp/claude-501/-Users-shubhamgupta-Desktop-field-mind/97cb8bf9-7f09-49c1-b117-2c36e173b976/scratchpad/feb}
PKG6A=$HOME/nd-m3-build/pin-6a/pkg/llama.cpp
LOG=results/nd/queue_s.log
say() { echo "$(date '+%F %T') [q4] $*" | tee -a $LOG; }
say "queue start (waits for A9b: run_h5_npu.sh)"
while pgrep -f "results/run_h5_npu.sh" > /dev/null; do sleep 30; done
say "#12 (A10) starts"; (cd $FEB && zsh results/run_12_sm8650.sh > results/echo/run12.out 2>&1 < /dev/null); say "#12 exited rc=$?"
say "#6c starts"; PKG=$PKG6A zsh results/nd/run_6c_sm8650.sh > results/nd/6c.out 2>&1 < /dev/null; say "#6c exited rc=$?"
say "#8 Genie starts"; zsh results/nd/run_m9_s8.sh > results/nd/m9_s8.out 2>&1 < /dev/null; say "#8 exited rc=$?"
say "#11 speed starts"; zsh results/nd/run_speed_sm8650.sh > results/nd/speed.out 2>&1 < /dev/null; say "#11 exited rc=$?"
say "queue done"

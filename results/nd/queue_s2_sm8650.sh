#!/bin/zsh
# Shubham's SM8650 follow-on queue (standing instruction: keep the board working through paper_nd/TASKS.md):
# after queue_s_sm8650.sh (#7, #8) -> A9b on the NPU (fe-baseline worktree, ONLY_CI=1 run_h5_npu.sh) -> #6c as soon as
# G's #6a package exists at $PKG6A (polls every 10 min, up to 14 h). Each step is its own pre-registered driver.
#   nohup caffeinate -dimsu zsh results/nd/queue_s2_sm8650.sh > results/nd/queue_s2.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
FEB=${FEB:-/private/tmp/claude-501/-Users-shubhamgupta-Desktop-field-mind/97cb8bf9-7f09-49c1-b117-2c36e173b976/scratchpad/feb}
PKG6A=${PKG6A:-$HOME/nd-m3-build/pin-6a/pkg/llama.cpp}
LOG=results/nd/queue_s.log
say() { echo "$(date '+%F %T') [q2] $*" | tee -a $LOG; }
say "follow-on queue start (waits for queue_s_sm8650.sh)"
while pgrep -f "results/nd/queue_s_sm8650.sh" > /dev/null; do sleep 60; done
say "A9b (NPU, case-insensitive grammar) starts"
(cd $FEB && BOARD_SERIAL=ab8f6592 ONLY_CI=1 zsh results/run_h5_npu.sh > results/echo/h5_ci_npu.out 2>&1 < /dev/null); say "A9b exited rc=$?"
t0=$(date +%s)
until [ -x $PKG6A/bin/test-backend-ops ] && [ -e $PKG6A/lib/libggml-htp-v75.so ]; do
  [ $(( $(date +%s) - t0 )) -ge 50400 ] && { say "no #6a package after 14 h; #6c not started"; exit 0; }
  sleep 600
done
say "#6c starts (package $PKG6A)"
PKG=$PKG6A zsh results/nd/run_6c_sm8650.sh > results/nd/6c.out 2>&1 < /dev/null; say "#6c exited rc=$?"
say "follow-on queue done"

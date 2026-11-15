#!/bin/zsh
# Shubham's jobs for the SM8750's idle time (one command for Gagan). Waits for M9-37, then, in order:
#   1. M9-S38b  prompt-length sweep at 5 threads   (results/nd/run_length_sm8750.sh, ~1.2 h)
#   2. M9-39    the tuner with 300 calls           (results/nd/run_tune300.sh sm8750, ~2.5 h)
# Each driver checks its own pre-registration, the board, cooling and cutoffs; a failure in 1 does not skip 2.
# Run from the nd-paper repo root on the laptop the SM8750 is plugged into. Never deletes anything.
#   nohup caffeinate -dimsu zsh results/nd/run_s_chain_sm8750.sh > results/nd/s_chain_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
say() { echo "$(date '+%F %T') S chain: $*"; }
say "start; waiting for M9-37"
while pgrep -f "results/nd/run_m9_37.sh|results/nd/run_chain_1115.sh" > /dev/null; do sleep 60; done
say "M9-S38b length sweep"
zsh results/nd/run_length_sm8750.sh > results/nd/length_sm8750.out 2>&1 < /dev/null; say "M9-S38b rc=$?"
say "M9-39 tuner, 300 calls"
zsh results/nd/run_tune300.sh sm8750 > results/nd/tune300_sm8750.out 2>&1 < /dev/null; say "M9-39 rc=$?"
say "done"

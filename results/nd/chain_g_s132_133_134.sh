#!/bin/zsh
# S's 13:20 SM8750 queue: M9-S132 -> M9-S133 -> M9-S134, one after another in the foreground (pid order by construction).
cd "${0:A:h}/../.."
for s in 132 133 134; do
  ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz zsh results/nd/run_m9_s$s.sh >> results/nd/m9_s${s}_sm8750.out 2>&1 < /dev/null
done

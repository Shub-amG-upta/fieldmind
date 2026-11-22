#!/bin/zsh
# After the SM8750 chain M9-S132 -> S133 -> S134 (pid $1) exits, run M9-S136 (S's run_m9_s135.sh sm8750; pin-hmxsel package).
cd "${0:A:h}/../.."
P=${1:?chain pid}
while kill -0 $P 2>/dev/null; do sleep 60; done
ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz zsh results/nd/run_m9_s135.sh sm8750 >> results/nd/m9_s136_sm8750.out 2>&1 < /dev/null

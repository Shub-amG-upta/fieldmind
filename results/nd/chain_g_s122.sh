#!/bin/zsh
# Wait for the SM8750 M9-S121 driver (pid $1) to exit, then run S's M9-S122 on the SM8750 (optional there; keeps the board busy).
cd "${0:A:h}/../.."
P=${1:?driver pid}
while kill -0 $P 2>/dev/null; do sleep 60; done
ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz zsh results/nd/run_m9_s122.sh sm8750 >> results/nd/m9_s122_sm8750.out 2>&1 < /dev/null

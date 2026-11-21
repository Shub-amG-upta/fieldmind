#!/bin/zsh
# Wait for the M9-S116 driver (pid given as $1) to exit, then run M9-S109 (own folder). Waits on a pid, not a name pattern.
cd "${0:A:h}/../.."
P=${1:?driver pid}
while kill -0 $P 2>/dev/null; do sleep 60; done
zsh results/nd/run_m9_s109.sh >> results/nd/m9_s109.out 2>&1 < /dev/null

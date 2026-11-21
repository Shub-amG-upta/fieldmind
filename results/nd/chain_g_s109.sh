#!/bin/zsh
# Wait for the M9-S115 driver (pid 7342) to exit, then run M9-S109 (own folder). Waits on a pid, not a name pattern.
cd "${0:A:h}/../.."
while kill -0 7342 2>/dev/null; do sleep 60; done
zsh results/nd/run_m9_s109.sh >> results/nd/m9_s109.out 2>&1 < /dev/null

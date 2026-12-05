#!/bin/zsh
# Waits until the M9-S195a screen process has ended, then runs M9-S194 and, after it, M9-S197a (each driver checks its own preconditions).
# Written after the chain was stopped early (21:44) by a stop job that matched an old log line; S194 / S197a were stopped before any call.
set -u
cd "${0:A:h}/../.."
say() { echo "$(date '+%F %T') after_s195a: $*"; }
say "waiting for the M9-S195a screen to end"
while pgrep -f "bench.nd_rewrite_scree[n]" > /dev/null; do sleep 60; done
say "screen ended; M9-S194"
zsh results/nd/run_m9_s194_sm8650.sh >> results/nd/m9_s194_sm8650.out 2>&1 < /dev/null; say "M9-S194 rc=$?"
say "M9-S197a"
WAIT_FOR=none-xyz-s197 zsh results/nd/run_m9_s197.sh sm8650 >> results/nd/m9_s197_sm8650.out 2>&1 < /dev/null; say "M9-S197a rc=$?"

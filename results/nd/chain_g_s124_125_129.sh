#!/bin/zsh
# S's 03:42 queue for the SM8750: after the M9-S118 rerun (its chain, pid $1), run M9-S124, then M9-S125, then M9-S129, one after
# another in the foreground (pid order, not name patterns: a name wait would have let M9-S124 start while M9-S121 had the board).
cd "${0:A:h}/../.."
P=${1:?chain pid}
while kill -0 $P 2>/dev/null; do sleep 60; done
for s in 124 125 129; do
  WATCHDOG_C=105.0 ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz zsh results/nd/run_m9_s$s.sh sm8750 >> results/nd/m9_s${s}_sm8750.out 2>&1 < /dev/null
done

#!/bin/zsh
# SM8750 queue v3 (G, 2026-11-23 12:44 laptop clock), S's 12:02 reorder (TASKS 11.48): M9-S157 (+ T) right after M9-S140, then the
# M9-S133 rerun, M9-S155, M9-S160, M9-S161 (S's 11:35 row). Replaces queue v2 (chain_g_sm8750_queue_s2.sh), whose remaining step
# (M9-S133) moves here; the S155 / S157 waiters started 10:59 / 11:36 were stopped before any call (each logged only its start line).
# Waits for pid $1 (M9-S140's driver, run_m9_s139.sh sm8750). Each driver checks its own registration and package; deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v3.sh <pid> > results/nd/chain_g_sm8750_queue_v3.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
P=${1:?pid}; E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz)
say() { echo "$(date '+%F %T') queue v3: $*"; }
say "start; waiting for pid $P"
while kill -0 $P 2>/dev/null; do sleep 60; done
say "M9-S157 + T";   $E zsh results/nd/run_m9_s157.sh sm8750 >> results/nd/m9_s157_sm8750.out 2>&1 < /dev/null
say "M9-S133 rerun"; $E zsh results/nd/run_m9_s133.sh        >> results/nd/m9_s133_sm8750.out 2>&1 < /dev/null
say "M9-S155";       $E zsh results/nd/run_m9_s154.sh sm8750 >> results/nd/m9_s155_sm8750.out 2>&1 < /dev/null
say "M9-S160";       $E zsh results/nd/run_m9_s160.sh        >> results/nd/m9_s160.out 2>&1 < /dev/null
say "M9-S161";       $E zsh results/nd/run_m9_s161.sh        >> results/nd/m9_s161.out 2>&1 < /dev/null
say "done"

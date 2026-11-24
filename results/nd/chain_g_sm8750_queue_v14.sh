#!/bin/zsh
# SM8750 queue v14 (G, 2026-11-24 20:4x laptop clock), S's 19:56 row: M9-S175 twin (running) -> M9-S177 (once S adds the sm8750 case to
# run_m9_s177.sh) -> M9-S160 -> M9-S161. Replaces queue v13 (whose remaining steps were M9-S160 -> M9-S161). COOL_C_SM8750=42.0 as in v13.
# M9-S177 runs only if results/nd/run_m9_s177.sh has an "sm8750)" case (G pulls S's commit in by hand); if not, M9-S160 runs first and
# M9-S177 is tried after it, then after M9-S161. Waits for pid $1 (M9-S175's driver).
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v14.sh <pid> > results/nd/chain_g_sm8750_queue_v14.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
P=${1:?pid}; E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz COOL_C_SM8750=42.0)
say() { echo "$(date '+%F %T') queue v14: $*"; }
ready() { grep -q 'sm8750)' results/nd/run_m9_s177.sh; }
r177() { say "M9-S177 (sm8750)"; $E zsh results/nd/run_m9_s177.sh sm8750 >> results/nd/m9_s177_sm8750.out 2>&1 < /dev/null; d=1; }
say "start; waiting for pid $P"
while kill -0 $P 2>/dev/null; do sleep 60; done
d=0
ready && r177 || say "M9-S177: no sm8750 case in the driver yet; M9-S160 first"
say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null
(( d )) || { ready && r177; }
say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null
(( d )) || { ready && r177 || say "M9-S177: still no sm8750 case; not run"; }
say "done"

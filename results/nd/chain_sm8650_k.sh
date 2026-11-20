#!/bin/zsh
# Replaces chain_sm8650_j.sh. M9-S84 did not run at 06:16: the 19 Nov deferral marker m9_heatage_sm8650.DEFERRED still
# existed, so run_m9_s84_q.sh ran chain_sm8650_b.sh in its slot (M9-S92/S93/S94 originals; resumable, no arm run twice).
# Marker renamed (.cleared_20Nov1425; Shubham's 20 Nov order puts M9-S84 first). Stops chain_j (no trap; its running
# run_m9_s94_q.sh keeps going), then by importance: M9-S84, M9-S97 (1B on v75), M9-S87. Deletes nothing.
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
run() { if [ -e results/nd/$1 ]; then say "start: $*"; zsh results/nd/$1 ${@:2}; say "end ($?): $*"; else say "skip (no driver): $1"; fi; }
pkill -f "chain_sm8650_j.sh"; sleep 2
say "chain_k start: chain_j stopped (M9-S84 had been skipped by the stale deferral marker); waiting for run_m9_s94_q.sh"
while pgrep -f "run_m9_s94_q.sh" > /dev/null; do sleep 30; done
say "end: run_m9_s94_q.sh (seen by chain_k)"
run run_m9_s84_q.sh
run run_m9_s97.sh sm8650
run run_m9_s87_q.sh
say "chain_k done"

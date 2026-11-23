#!/bin/zsh
# SM8650 queue v3, most important first (S, 2026-11-23 20:05; Shubham: "make the queue with most important first"; "queue the heat one").
# Waits for the running M9-S165 driver, then: M9-S167 (heat, ~2 h) -> M9-S168 (size-law forward test, ~1 h, only once its
# predictions.json is committed and the models are built; otherwise skipped for now and re-checked after each later item) ->
# M9-S163 (filler, ~2.5 h, D_a and P2_a already done) -> M9-S156 (filler, ~5 h). Deletes nothing itself; no trap.
#   nohup caffeinate -dimsu zsh results/nd/chain_s_sm8650_v3.sh > results/nd/chain_s_sm8650_v3.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_s_sm8650_v3.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
s168_ready() { git cat-file -e HEAD:results/nd/m9_s168_models/predictions.json 2>/dev/null; }
run() { say "$1 starts"; WAIT_FOR=none-xyz zsh results/nd/$2 ${3:-} >> results/nd/$4 2>&1 < /dev/null; say "$1 ended rc=$?"; }
say "chain v3 start; waiting for the M9-S165 driver"
while pgrep -f "run_m9_s165.sh sm8650" > /dev/null; do sleep 60; done
s168_done=0
try168() { if [ $s168_done -eq 0 ] && s168_ready; then run M9-S168 run_m9_s168.sh sm8650 m9_s168_sm8650.out; s168_done=1; fi; }
run M9-S167 run_m9_s167.sh sm8650 m9_s167_sm8650.out
try168
run M9-S163 run_m9_s163.sh "" m9_s163_sm8650.out
try168
run M9-S156 run_m9_s156.sh "" m9_s156.out
try168
[ $s168_done -eq 1 ] || say "M9-S168 not run: predictions.json not committed by the end of the queue"
say "chain v3 done"

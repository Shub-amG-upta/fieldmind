#!/bin/zsh
# SM8650 queue as ONE sequential chain (S, 19 Nov ~06:10). Replaces the separate waiting drivers, whose pgrep wait loops
# deadlocked in lockstep (each one's pgrep command line contained the pattern the others searched for). Runs the registered
# drivers one after another, in the registered order: M9-S85 (if its package is ready), M9-S88 (if pin-readcap is ready),
# M9-S84, then M9-S85 / M9-S88 again in 'wait' mode only if they did not run, then M9-S87. Each driver keeps its own checks.
# Waits first until no other run_m9 driver is alive (the stopped M9-S87's trap must have run on an idle board).
#   nohup caffeinate -dimsu zsh results/nd/chain_sm8650.sh > results/nd/chain_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "chain start; waiting until no other run_m9 driver is alive"
while ps -axo command= | grep -q "^zsh results/nd/run_m9_s"; do sleep 10; done
say "no other driver alive: starting"
run() { say "start: $*"; zsh results/nd/$1 ${@:2}; say "end ($?): $*"; }
run run_m9_s85.sh if-ready
run run_m9_s88.sh sm8650 if-ready
run run_m9_s84.sh
[ -s results/nd/m9_hmxcap_sm8650/D_b.analysis.json ] || run run_m9_s85.sh wait
[ -s results/nd/m9_readcap_sm8650/D_b.analysis.json ] || run run_m9_s88.sh sm8650 wait
run run_m9_s87.sh
say "chain done"

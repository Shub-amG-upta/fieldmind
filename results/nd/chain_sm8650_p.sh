#!/bin/zsh
# chain_p (S, 21 Nov, Shubham: "revise the queue so most important goes first"): M9-S108 (Phi-3.5, the decisive perplexity
# cell) moved ahead of M9-S106. chain_n stopped (M9-S87 keeps running); chain_o runs M9-S108 after M9-S87; this chain runs
# M9-S106 (7.3 twin, worktree nd-run2) after chain_o. No trap; kills nothing.
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "chain_p start: M9-S106 after chain_o (M9-S108)"
while pgrep -f "chain_sm8650_o.sh" > /dev/null; do sleep 60; done
say "start: run_m9_s106.sh (worktree nd-run2)"
(cd ../nd-run2 && zsh results/nd/run_m9_s106.sh > results/nd/m9_s106.out 2>&1 < /dev/null); say "end ($?): run_m9_s106.sh"

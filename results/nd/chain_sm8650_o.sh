#!/bin/zsh
# chain_o (S, 21 Nov 00:31): after chain_n (M9-S87 resume, then M9-S106) ends, M9-S108 on the SM8650 (Phi-3.5, then 3B). No trap.
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "chain_o start: M9-S108 (sm8650) after chain_n"
while pgrep -f "chain_sm8650_n.sh" > /dev/null; do sleep 60; done
say "start: run_m9_s108.sh sm8650"
zsh results/nd/run_m9_s108.sh sm8650 > results/nd/m9_s108_sm8650.out 2>&1 < /dev/null; say "end ($?): run_m9_s108.sh sm8650"

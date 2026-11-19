#!/bin/zsh
# Replaces chain_sm8650_i.sh (Shubham 20 Nov ~04:55: "queue everything according to importance" + "queue the proposal run of
# gagan at the top"). Stops chain_i (no trap; its running run_st2.sh, arm L, keeps going), then by importance: M9-S84 (heat vs
# session age on v75, the SM8650 twin of G's proposal runs 1-2), ST-2a, M9-S93 F_b / D_b (7.1), M9-S94 (7.5), M9-S97 (1B on
# v75), M9-S87 (2.9). _q drivers differ from the originals only in DEADLINE. Deletes nothing.
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_sm8650.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
run() { if [ -e results/nd/$1 ]; then say "start: $*"; zsh results/nd/$1 ${@:2}; say "end ($?): $*"; else say "skip (no driver): $1"; fi; }
pkill -f "chain_sm8650_i.sh"; sleep 2
say "chain_j start: chain_i stopped (queue by importance, proposal-twin M9-S84 first; Shubham); waiting for run_st2.sh (arm L)"
while pgrep -f "run_st2.sh" > /dev/null; do sleep 30; done
say "end: run_st2.sh (seen by chain_j)"
env -u PYTHONPATH .venv/bin/python -m bench.board stop > /dev/null 2>&1
run run_m9_s84_q.sh
run run_st2a.sh
run run_m9_s93_resume2.sh
run run_m9_s94_q.sh
run run_m9_s97.sh sm8650
run run_m9_s87_q.sh
say "chain_j done"

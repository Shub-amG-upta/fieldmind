#!/bin/zsh
# S, 20 Nov 21:27: Shubham disconnects the laptop ~22:00. After M9-S87 arm Q_a is written, stop the chains (no traps) so
# M9-S106 does not start, then TERM M9-S87 (its own trap stops the board servers). Resumable: Q_a is kept.
cd "${0:A:h}/../.."
L=results/nd/m9_bgload_sm8650/m9.log; C=results/nd/chain_sm8650.log
until grep -q "Q_a done\|arm L_a" $L || [ $(date +%H%M) -ge 2150 ]; do sleep 20; done
pkill -f chain_sm8650_m.sh; pkill -f chain_sm8650_l.sh; sleep 1
pkill -TERM -f run_m9_s87_q.sh; sleep 15
echo "$(date '+%F %T') stopped by S before the laptop disconnect: M9-S87 after Q_a ($(tail -1 $L | cut -c1-120)); chains l / m stopped; resume L_a L_b Q_b then M9-S106" >> $C

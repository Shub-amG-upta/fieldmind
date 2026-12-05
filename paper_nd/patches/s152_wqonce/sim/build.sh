#!/bin/zsh
# Build the laptop simulation of llama.cpp's Hexagon work queue (task 11.41, M9-S152): the pinned work-queue.c (99b95488c) and the
# patched one (s152_wqonce), each compiled unchanged except ONE test-only hook in the window between reading seqn and reading the
# queue indices (nd_sim_window: with probability P the worker sleeps D us, a simulated preemption). Stubs stand in for QuRT.
#   zsh build.sh <out dir>  ->  <out>/sim_pin, <out>/sim_patched
#   <bin> <once 0|1> <P> <D us> <tasks> <threads> [1 = every task uses all threads]
set -eu
H=${0:A:h}; O=${1:?out dir}; mkdir -p $O/pin $O/patched
for v in pin patched; do
  cp $H/stub/*.h $O/$v/; cp $H/wq_$v.h $O/$v/work-queue.h
  sed 's/^        prev_seqn = seqn;$/        prev_seqn = seqn; nd_sim_window();/' $H/wq_$v.c > $O/$v/wq.c
  [[ $(grep -c nd_sim_window $O/$v/wq.c) == 1 ]] || { echo "hook not inserted in $v"; exit 1; }
  extra=(); [[ $v == pin ]] && extra=($H/shim.c)
  cc -O2 -std=c11 -D_DEFAULT_SOURCE -I$O/$v -o $O/sim_$v $H/drive.c $O/$v/wq.c $extra -lpthread
done

#!/bin/zsh
# G 21 Nov 03:4x: run the SM8750 tail of the queue one after another (M9-S105, then M9-S108 sm8750), each started fresh only after the
# previous driver's process is gone. Replaces the long-lived pgrep wait loops (the 20:22 M9-S104 instance stayed in its loop after
# M9-S103 ended although nothing matched). The drivers themselves are unchanged.
#   nohup caffeinate -dimsu zsh results/nd/chain_g_overnight.sh <pid of the running M9-S104 driver> > results/nd/chain_g_overnight.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
say() { echo "$(date '+%F %T') $*"; }
p=$1; say "chain start; waiting for pid $p (M9-S104)"
while kill -0 $p 2>/dev/null; do sleep 30; done
say "M9-S104 driver gone; starting M9-S108 (sm8750), then M9-S105 (note 4: order by importance)"
zsh results/nd/run_m9_s108.sh sm8750 >> results/nd/m9_s108_sm8750.out 2>&1 < /dev/null; say "M9-S108 (sm8750) driver exited rc=$?"
zsh results/nd/run_m9_s105.sh >> results/nd/m9_s105.out 2>&1 < /dev/null; say "M9-S105 driver exited rc=$?"
ND_PPL_MODELS="Qwen3 Gemma" zsh results/nd/run_m9_s108.sh sm8750 >> results/nd/m9_s108_sm8750.out 2>&1 < /dev/null; say "M9-S108 note 5 (Qwen3, Gemma) driver exited rc=$?"
# fillers (side items, Gagan 21 Nov): only after every queued item
for f in run_m9_s109 run_m9_s110 run_m9_s111; do zsh results/nd/$f.sh >> results/nd/${f#run_}.out 2>&1 < /dev/null; say "filler $f exited rc=$?"; done
say "chain done"

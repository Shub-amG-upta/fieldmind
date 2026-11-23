#!/bin/zsh
# SM8750 queue v5 (G, 2026-11-23 19:02 laptop clock), S's 18:55 / 19:02 rows (Shubham: "focus only on finding the cause line, queue
# those at the top"): M9-S166 (pin-line) first after M9-S155, then M9-S160 -> M9-S161 in their old order. Replaces queue v4 (18:39),
# whose steps are kept: wait for M9-S155's driver (pid $1) -> set D1024_a's void files aside (renamed, nothing deleted) -> resume the
# M9-S155 driver (only D1024_a runs) -> M9-S166 -> M9-S160 -> M9-S161. Each driver checks its own registration and package.
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v5.sh <pid> > results/nd/chain_g_sm8750_queue_v5.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
P=${1:?pid}; E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz); O=results/nd/m9_s155_sm8750
say() { echo "$(date '+%F %T') queue v5: $*"; }
say "start; waiting for pid $P"
while kill -0 $P 2>/dev/null; do sleep 60; done
V=$O/void_D1024_a_fwdlost_1834; mkdir -p $V
for f in $O/D1024_a.*; do [ -e $f ] && mv $f $V/; done
say "D1024_a void files moved to $V: $(ls $V | tr '\n' ' ')"
say "M9-S155 resume (D1024_a)"; $E zsh results/nd/run_m9_s154.sh sm8750 >> results/nd/m9_s155_sm8750.out 2>&1 < /dev/null
say "M9-S166"; $E zsh results/nd/run_m9_s165.sh sm8750 >> results/nd/m9_s166_sm8750.out 2>&1 < /dev/null
say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null
say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null
say "done"

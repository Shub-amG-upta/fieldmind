#!/bin/zsh
# SM8750 queue v4 (G, 2026-11-23 18:40 laptop clock). Replaces queue v3's remaining steps after M9-S155's arm D1024_a went void:
# at 18:34 the laptop's adb forward tcp:8080 vanished right after the lane came up (ready at 2 s), so all 200 calls got "Connection
# refused", the driver's own stop and temperature read failed, and the server stayed up (G stopped it at 18:38 with bench.board stop).
# Steps: wait for M9-S155's driver (pid $1) -> set D1024_a's void files aside (renamed, nothing deleted) -> run the M9-S155 driver again
# (it skips every arm whose .jsonl is non-empty, so only D1024_a runs, last instead of second) -> M9-S160 -> M9-S161.
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v4.sh <pid> > results/nd/chain_g_sm8750_queue_v4.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
P=${1:?pid}; E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz); O=results/nd/m9_s155_sm8750
say() { echo "$(date '+%F %T') queue v4: $*"; }
say "start; waiting for pid $P"
while kill -0 $P 2>/dev/null; do sleep 60; done
V=$O/void_D1024_a_fwdlost_1834; mkdir -p $V
for f in $O/D1024_a.*; do [ -e $f ] && mv $f $V/; done
say "D1024_a void files moved to $V: $(ls $V | tr '\n' ' ')"
say "M9-S155 resume (D1024_a)"; $E zsh results/nd/run_m9_s154.sh sm8750 >> results/nd/m9_s155_sm8750.out 2>&1 < /dev/null
say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null
say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null
say "done"

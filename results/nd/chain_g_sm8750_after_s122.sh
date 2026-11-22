#!/bin/zsh
# SM8750 order after M9-S122 (S's 04:25 proposal; M9-S122 was already running, so it is not moved): M9-S124 -> M9-S125 ->
# M9-S118 rerun (note 1 steps: MEDIUM try 1 kept as MEDIUM_try1_*, LITE stands) -> M9-S129. Waits on M9-S122's chain (pid $1).
cd "${0:A:h}/../.."
P=${1:?chain pid}
while kill -0 $P 2>/dev/null; do sleep 60; done
E=(env WATCHDOG_C=105.0 ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz)
for s in 124 125; do $E zsh results/nd/run_m9_s$s.sh sm8750 >> results/nd/m9_s${s}_sm8750.out 2>&1 < /dev/null; done
O=results/nd/m9_s118_sm8750
for f in MEDIUM_1.jsonl MEDIUM.temps.txt MEDIUM.lane_at_hang.log MEDIUM.start.txt MEDIUM.lane.log MEDIUM.before.json MEDIUM.after.json; do
  [ -e $O/$f ] && mv $O/$f $O/MEDIUM_try1_${f#MEDIUM[._]}
done
rm -f $O/MEDIUM.done
echo "$(date '+%F %T') G: note 1 steps: MEDIUM try 1 kept as MEDIUM_try1_* (not counted); rerunning MEDIUM + VERY HARD" >> $O/run.log
$E zsh results/nd/run_m9_s118.sh sm8750 >> results/nd/m9_s118_sm8750.out 2>&1 < /dev/null
$E zsh results/nd/run_m9_s129.sh sm8750 >> results/nd/m9_s129_sm8750.out 2>&1 < /dev/null

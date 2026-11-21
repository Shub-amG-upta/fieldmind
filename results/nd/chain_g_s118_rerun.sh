#!/bin/zsh
# M9-S118 note 1 (S, 22 Nov 02:53): after M9-S122 on the SM8750 (its chain, pid $1, exits when M9-S122 ends), keep the hung MEDIUM
# try as MEDIUM_try1_* (LITE stands), then rerun MEDIUM + VERY HARD with S's command (hang guard now in the driver).
cd "${0:A:h}/../.."
P=${1:?chain pid}; O=results/nd/m9_s118_sm8750
while kill -0 $P 2>/dev/null; do sleep 60; done
for f in MEDIUM_1.jsonl MEDIUM.temps.txt MEDIUM.lane_at_hang.log MEDIUM.start.txt MEDIUM.lane.log MEDIUM.before.json MEDIUM.after.json; do
  [ -e $O/$f ] && mv $O/$f $O/MEDIUM_try1_${f#MEDIUM[._]}
done
rm -f $O/MEDIUM.done
echo "$(date '+%F %T') G: note 1 steps: MEDIUM try 1 kept as MEDIUM_try1_* (not counted); rerunning MEDIUM + VERY HARD" >> $O/run.log
WATCHDOG_C=105.0 ANDROID_SERIAL=1d9c8f40 WAIT_FOR="run_m9_s122.sh" zsh results/nd/run_m9_s118.sh sm8750 >> results/nd/m9_s118_sm8750.out 2>&1 < /dev/null

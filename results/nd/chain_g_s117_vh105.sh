#!/bin/zsh
# M9-S117 note 1 (S's steps 3-4, 22 Nov 00:04): when the running SM8750 M9-S117 driver (pid $1) exits, keep its 95-C VERY_HARD try as
# VERY_HARD_try1_* (not counted), remove its VERY_HARD.done marker, rerun VERY_HARD at once with WATCHDOG_C=105.0, then queue M9-S118 behind it.
cd "${0:A:h}/../.."
P=${1:?driver pid}; O=results/nd/m9_s117_sm8750
while kill -0 $P 2>/dev/null; do sleep 15; done
say() { echo "$(date '+%F %T') $*" | tee -a $O/run.log; }
for f in VERY_HARD_1.jsonl VERY_HARD_2.jsonl VERY_HARD_1.runner.log VERY_HARD_2.runner.log; do [ -e $O/$f ] && mv $O/$f $O/VERY_HARD_try1_${f#VERY_HARD_}; done
[ -e $O/VERY_HARD.temps.txt ] && mv $O/VERY_HARD.temps.txt $O/VERY_HARD_try1.temps.txt
[ -e $O/result.json ] && mv $O/result.json $O/VERY_HARD_try1_result.json
for f in VERY_HARD.before.json VERY_HARD.after.json; do [ -e $O/$f ] && cp $O/$f $O/VERY_HARD_try1_${f#VERY_HARD.}; done
rm -f $O/VERY_HARD.done
say "G: note 1 steps: try 1 kept as VERY_HARD_try1_* (not counted); VERY_HARD.done removed; restarting with WATCHDOG_C=105.0"
WATCHDOG_C=105.0 ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz nohup caffeinate -dimsu zsh results/nd/run_m9_s117.sh sm8750 >> results/nd/m9_s117_sm8750.out 2>&1 < /dev/null &
sleep 20
WATCHDOG_C=105.0 ANDROID_SERIAL=1d9c8f40 WAIT_FOR="run_m9_s117.sh" nohup caffeinate -dimsu zsh results/nd/run_m9_s118.sh sm8750 > results/nd/m9_s118_sm8750.out 2>&1 < /dev/null &

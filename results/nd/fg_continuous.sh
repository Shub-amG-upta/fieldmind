#!/bin/zsh
# Continuous fuel-gauge logger (M9 energy note 1, reports/nd/m9_cause_prereg.md): the board logger (fg_log_1s.sh, as root, one sample
# per ~1 s) runs from when START_AFTER has finished until STOP_AT starts (or STOP_AFTER has finished), with a laptop-time / board-uptime
# clock sync every 10 min, so the energy of any arm in that window is cut later from its driver's logged start and end times. Every
# figure is a fuel-gauge reading (failed validity probe), used as read. Reads two sysfs files; deletes nothing on the laptop; on the
# board only its own stop file.
#   ANDROID_SERIAL=ab8f6592 START_AFTER="run_m9_s137.sh" STOP_AT="run_energy2_sm8650.sh|run_m9_s150.sh" STOP_AFTER="run_m9_s135.sh|run_m9_s139.sh|run_m9_s143.sh" \
#     nohup caffeinate -dimsu zsh results/nd/fg_continuous.sh results/nd/fg_continuous_sm8650 > results/nd/fg_continuous_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
OUT=$1; mkdir -p $OUT; LOG=$OUT/run.log; D=/data/local/tmp/llm/energy; TAG=${OUT:t}
START_AFTER=${START_AFTER:-none-xyz}; STOP_AT=${STOP_AT:-none-xyz}; STOP_AFTER=${STOP_AFTER:-none-xyz}
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
lt() { python3 -c 'import time; print(f"{time.time():.3f}")'; }
sync_clock() { local a b c; a=$(lt); b=$(adb shell cat /proc/uptime < /dev/null | tr -d '\r' | cut -d' ' -f1); c=$(lt); echo "$a,$b,$c"; }
say "continuous logger: waiting for '$START_AFTER' to finish"
while pgrep -f "$START_AFTER" > /dev/null; do sleep 20; done
cp results/nd/fg_log_1s.sh $OUT/fg_log_1s.sh; adb shell mkdir -p $D < /dev/null; adb push $OUT/fg_log_1s.sh $D/ < /dev/null > /dev/null
[[ "$(adb shell sha256sum $D/fg_log_1s.sh < /dev/null | cut -d' ' -f1)" == "$(shasum -a 256 $OUT/fg_log_1s.sh | cut -d' ' -f1)" ]] || { say "logger push: sha256 mismatch; stop"; exit 1; }
[[ "$(adb shell su 0 id -u < /dev/null | tr -d '\r')" == 0 ]] || { say "su 0 not available; stop"; exit 1; }
echo "laptop_before,board_uptime,laptop_after" > $OUT/syncs.csv; sync_clock >> $OUT/syncs.csv
adb shell "su 0 sh -c 'nohup sh $D/fg_log_1s.sh $D/$TAG.csv $D/$TAG.stop > /dev/null 2>&1 &'" < /dev/null
say "logger on"
n=0
while true; do
  pgrep -f "$STOP_AT" > /dev/null && { say "'$STOP_AT' started: stopping the logger before it"; break; }
  pgrep -f "$STOP_AFTER" > /dev/null || { say "'$STOP_AFTER' all finished: stopping"; break; }
  sleep 15; n=$((n + 1)); [ $((n % 40)) -eq 0 ] && sync_clock >> $OUT/syncs.csv
done
adb shell "su 0 sh -c 'touch $D/$TAG.stop'" < /dev/null; sleep 2; sync_clock >> $OUT/syncs.csv
adb pull $D/$TAG.csv $OUT/fg.csv < /dev/null > /dev/null
say "logger off: $(wc -l < $OUT/fg.csv | tr -d ' ') samples, $(wc -l < $OUT/syncs.csv | tr -d ' ') sync lines"

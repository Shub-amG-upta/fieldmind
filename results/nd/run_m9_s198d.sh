#!/bin/zsh
# M9-S198d (G, SM8750; Shubham TASKS 2026-11-29 21:00 "yes"): S198c's design unchanged (results/nd/run_m9_s198.sh sm8750, 8B on the board,
# out results/nd/m9_s198d_sm8750) plus a 5 s forward watchdog. At the FIRST lost `adb forward tcp:8080 tcp:8080` while a model process runs:
# log laptop time, `adb forward --list`, `adb devices -l`, `ps -ef | grep -i adb` to $OUT/watchdog_loss.txt, write $OUT/<arm>.VOID, stop the
# driver and the board lane. No re-forward, no retry inside the run. A void arm makes S198d void.
#   EIGHTB_SRC=<path> nohup caffeinate -dimsu zsh results/nd/run_m9_s198d.sh > results/nd/m9_s198d_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
OUT=results/nd/m9_s198d_sm8750; mkdir -p $OUT; W=$OUT/watchdog.log; PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') S198d watchdog: $*" | tee -a $W; }
grep -q '^### M9-S198d' reports/nd/m9_cause_prereg.md || { say "M9-S198d not in the pre-registration; stop"; exit 1; }
S198_OUT=$OUT S198_RID=M9-S198d zsh results/nd/run_m9_s198.sh sm8750 > $OUT/driver.out 2>&1 < /dev/null &
drv=$!; say "driver pid $drv started"
while kill -0 $drv 2>/dev/null; do
  arm=$(grep -o 'arm [A-Za-z_]* start' $OUT/run.log 2>/dev/null | tail -1 | cut -d' ' -f2)
  running=$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')
  if [[ -n $arm && -n $running ]] && ! adb forward --list 2>/dev/null | grep -q 'tcp:8080 tcp:8080'; then
    { echo "laptop time $(date '+%F %T')"; echo "arm $arm"; echo "--- adb forward --list"; adb forward --list 2>&1; echo "--- adb devices -l"; adb devices -l 2>&1;
      echo "--- ps -ef | grep -i adb"; ps -ef | grep -i adb | grep -v grep; } > $OUT/watchdog_loss.txt
    echo "$(date '+%F %T') forward tcp:8080 lost during arm $arm" > $OUT/$arm.VOID
    say "forward lost during arm $arm; $arm void; stopping the driver and the lane (no re-forward, no retry)"
    pkill -P $drv 2>/dev/null; kill $drv 2>/dev/null; sleep 3; pkill -f 'bench.nd_stress run .*m9_s198d' 2>/dev/null
    "${PY[@]}" -m bench.board log npu > $OUT/$arm.lane.late.log 2>&1 < /dev/null; "${PY[@]}" -m bench.board stop >> $W 2>&1 < /dev/null
    say "M9-S198d void (forward lost in $arm)"; exit 0
  fi
  sleep 5
done
say "driver ended without a lost forward: $(tail -1 $OUT/run.log | cut -c1-250)"

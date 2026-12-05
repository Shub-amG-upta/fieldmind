#!/bin/zsh
# Laptop shutdown 2026-11-16 ~21:20-22:00. At 21:15, if M9-S42 is still running, stop it at a clean point: stop the driver
# and its client, stop the board's lanes, and move the unfinished arm's files aside (kept, not deleted) so the resumed
# driver reruns that arm from scratch. Does nothing if M9-S42 has finished. Never deletes anything.
cd "${0:A:h}/../.."
O=results/nd/m9_sweep2_sm8650; LOG=$O/m9.log
T=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-16 21:15:00' +%s)
while [ $(date +%s) -lt $T ]; do pgrep -f "run_m9_s42.sh" > /dev/null || { echo "$(date '+%F %T') guard: M9-S42 finished before 21:15; nothing to do" >> $LOG; exit 0; }; sleep 30; done
pgrep -f "run_m9_s42.sh" > /dev/null || exit 0
arm=$(grep -oE "arm [AB]_W[0-9]+ build" $LOG | tail -1 | cut -d' ' -f2)
pkill -f "run_m9_s42.sh"; pkill -f "bench/nd_queue.sh $O"; pkill -f "bench.nd_probs run .* $O/"; sleep 3
ANDROID_SERIAL=ab8f6592 env -u PYTHONPATH .venv/bin/python -m bench.board stop > /dev/null 2>&1
if [ -n "$arm" ] && ! grep -q "$arm done:" $LOG; then
  mkdir -p $O/partial_shutdown; for f in $O/$arm.*; do [ -e $f ] && mv $f $O/partial_shutdown/; done
  echo "$(date '+%F %T') guard: laptop shutdown; stopped M9-S42 during $arm (files moved to partial_shutdown/, kept); lanes stopped; the resumed driver reruns $arm" >> $LOG
else
  echo "$(date '+%F %T') guard: laptop shutdown; stopped M9-S42 between arms; lanes stopped" >> $LOG
fi

#!/bin/zsh
# Continuous fuel-gauge log over the whole SM8650 queue (S, 23 Nov; Shubham: "we are measuring energy for each run right, if not measure it").
# One logger on the board (results/nd/energy_fuelgauge_sm8750/fg_log.sh: uptime_s,current_uA,voltage_uV every ~100 ms), laptop / board clock
# syncs at the start, every 15 min and at the end (syncs.csv: laptop_before,board_uptime,laptop_after), the csv pulled every 15 min.
# Energy per arm afterwards: python -m bench.nd_energy_cut results/nd/fg_session_sm8650 <driver log> <run out dir>. Every figure is a
# fuel-gauge reading (failed validity probe), used as read. It stops when no queue driver has run for 10 min. Deletes nothing on the laptop.
#   nohup caffeinate -dimsu zsh results/nd/fg_session_sm8650.sh > results/nd/fg_session_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592
O=results/nd/fg_session_sm8650; D=/data/local/tmp/llm/energy; mkdir -p $O
say() { echo "$(date '+%F %T') $*" | tee -a $O/session.log; }
lt() { python3 -c 'import time; print(f"{time.time():.3f}")'; }
sync_clock() { local a b c; a=$(lt); b=$(adb shell cat /proc/uptime < /dev/null | tr -d '\r' | cut -d' ' -f1); c=$(lt); echo "$a,$b,$c"; }
queue_alive() { ps -axo command= | grep -E "^zsh results/nd/run_m9_s1(54|56|57|59|62|63|64)\.sh" > /dev/null; }
S=$O/fg_log.sh; cp results/nd/energy_fuelgauge_sm8750/fg_log.sh $S; adb shell mkdir -p $D < /dev/null; adb push $S $D/ < /dev/null > /dev/null
[[ "$(adb shell sha256sum $D/fg_log.sh < /dev/null | cut -d' ' -f1)" == "$(shasum -a 256 $S | cut -d' ' -f1)" ]] || { say "logger push: sha256 mismatch; stop"; exit 1; }
sync_clock > $O/syncs.csv
adb shell "su 0 sh -c 'nohup sh $D/fg_log.sh $D/SESS_fg.csv $D/SESS_fg.stop > /dev/null 2>&1 &'" < /dev/null
sleep 5; n=$(adb shell "wc -l < $D/SESS_fg.csv" < /dev/null | tr -d '\r '); say "logger on; $n samples after 5 s; first sync $(head -1 $O/syncs.csv)"
[ "${n:-0}" -gt 20 ] || { say "logger not writing; stop"; exit 1; }
idle=0
while true; do
  sleep 900
  sync_clock >> $O/syncs.csv; adb pull $D/SESS_fg.csv $O/fg.csv < /dev/null > /dev/null
  say "sync + pull: $(wc -l < $O/fg.csv | tr -d ' ') samples"
  if queue_alive; then idle=0; else idle=$((idle + 1)); fi
  [ $idle -ge 1 ] && { sleep 600; queue_alive || break; idle=0; }
done
adb shell "su 0 sh -c 'touch $D/SESS_fg.stop'" < /dev/null; sleep 2; sync_clock >> $O/syncs.csv; adb pull $D/SESS_fg.csv $O/fg.csv < /dev/null > /dev/null
say "logger stopped; $(wc -l < $O/fg.csv | tr -d ' ') samples"

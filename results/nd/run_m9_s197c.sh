#!/bin/zsh
# Amendment M9-S197c (SM8650) / M9-S197d (SM8750): M9-S197 with a smoothed thermostat (one `yes`; switching and the 90 C safety on the
# median of the last 5 readings, ~10 s; a single reading >= 100 C also stops). Everything else as M9-S197 (H2):
# heat with rest time held equal. ONE server (pinned, default threads, Llama 3.2 3B),
# 30 blocks of one ST-1 pass in the order of `bench.nd_s197 plan` (seed 197). Before EVERY block an idle gap of 180 s; W = a board CPU heater
# (2 `yes`; thermostat off >= 75.0 C, on < 70.0 C, ~2 s polls) from the gap's start to the block's end; R = nothing. Safety: heater off and the
# run stops after the current block at cpu_max_c >= 90.0 C. Step 0: a 10-min heater check with no server. Scorer: bench/nd_s197.py.
# The only trap kills `yes` processes on the board (never llama-server).
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s197c.sh sm8650|sm8750 > results/nd/m9_s197c_<chip>.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-}
case $CHIP in
  sm8650) export ANDROID_SERIAL=ab8f6592; SOC=SM8650; DEF=4; COOL_C=35.1; RID=M9-S197c ;;
  sm8750) export ANDROID_SERIAL=1d9c8f40; SOC=SM8750; DEF=6; COOL_C=42.0; RID=M9-S197d ;;
  *) echo "usage: run_m9_s197c.sh sm8650|sm8750"; exit 2 ;;
esac
WAIT_FOR=${WAIT_FOR:-"none-xyz-s197c"}
OUT=results/nd/m9_s197c_$CHIP; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); IDS=reports/data/nd_stress_ids.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
GAP=180; T_OFF=75.0; T_ON=70.0; SAFE=90.0; SPIKE=100.0; NMED=5
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
heater_on() { adb shell 'nohup yes > /dev/null 2>&1 &' < /dev/null; }
heater_off() { adb shell 'pkill -x yes' < /dev/null > /dev/null 2>&1; }
thermostat() {   # runs until $OUT/.heat_stop exists; logs every reading; safety file at >= SAFE
  local on=1 c m; local -a win; heater_on
  while [ ! -e $OUT/.heat_stop ]; do
    c=$(temp)
    if [[ $c != None && -n $c ]]; then
      win=($win $c); (( ${#win} > NMED )) && win=(${win[2,-1]})
      m=$(printf '%s\n' $win | sort -n | awk '{a[NR]=$1} END{print a[int((NR+1)/2)]}')
      echo "$(date '+%F %T') $c $on $m" >> $OUT/heater.tsv
      awk "BEGIN{exit !($c >= $SPIKE || $m >= $SAFE)}" && { heater_off; touch $OUT/SAFETY; echo "$(date '+%F %T') SAFETY $c median $m" >> $OUT/heater.tsv; return; }
      if [ $on = 1 ] && awk "BEGIN{exit !($m >= $T_OFF)}"; then heater_off; on=0; fi
      if [ $on = 0 ] && awk "BEGIN{exit !($m < $T_ON)}"; then heater_on; on=1; fi
    else echo "$(date '+%F %T') $c $on" >> $OUT/heater.tsv; fi
    sleep 2
  done
  heater_off; }
trap 'heater_off' EXIT
say "$RID driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S197c' reports/nd/m9_cause_prereg.md || { say "M9-S197c not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $IDS | cut -c1-16)" = a3fc2c5309dcc5a5 ] || { say "$IDS differs from the registered one; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc, not $SOC; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run test-backend-ops < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 60; done
PLAN=($("${PY[@]}" -m bench.nd_s197 plan)); [[ ${#PLAN} == 30 ]] || { say "plan not 30 blocks; stop"; exit 1; }
say "plan: $PLAN"

# step 0: heater check, no server, 10 min
if [ ! -e $OUT/step0.ok ]; then
  # run note (S197c/d, 28 Nov): cool gate before step 0 (>= 10 min after this driver starts and cpu_max_c <= COOL_C), as before the run;
  # S197d's first step 0 started at 80.7 C straight after S207b and stopped at 104.2 C.
  t_gate=$(date +%s); while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - t_gate )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done
  say "step 0 cool gate passed: $c C"
  rm -f $OUT/.heat_stop $OUT/SAFETY; say "step 0: heater check (10 min, no model call), start cpu_max_c=$(temp)"
  thermostat & th=$!; sleep 600; touch $OUT/.heat_stop; wait $th; rm -f $OUT/.heat_stop
  mx=$(awk '$4!="" && $4+0>m {m=$4+0} END{print m+0}' $OUT/heater.tsv)
  [ -e $OUT/SAFETY ] && { say "not run: the heater is unsafe on this board (reached $mx C in step 0)"; exit 0; }
  say "step 0 ok: max cpu_max_c $mx C with the thermostat"; mv $OUT/heater.tsv $OUT/step0_heater.tsv; touch $OUT/step0.ok
fi
last=$(date +%s)
while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - last )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done
say "cooled to $c C"
"${PY[@]}" -m bench.board start npu $MODEL < /dev/null > $OUT/start.txt 2>&1 || { say "server start failed; stop"; exit 1; }
"${PY[@]}" -m bench.board log npu < /dev/null > $OUT/lane.log 2>&1
hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/lane.log | head -1); off=$(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/lane.log | head -1)
say "server: $hw; $off"
[[ $hw == "hwinfo: threads $DEF" && $off == "offloaded 29/29 layers" ]] || { say "server not valid; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
rm -f $OUT/S197.jsonl $OUT/S197.temps.jsonl $OUT/blocks.tsv $OUT/SAFETY $OUT/.heat_stop
for b in {1..30}; do
  kind=$PLAN[$b]
  [ -e $OUT/SAFETY ] && { say "safety stop: run ends before block $b"; break; }
  rm -f $OUT/.heat_stop
  if [[ $kind == W ]]; then thermostat & th=$!; else th=""; fi
  sleep $GAP
  t0=$(temp); echo "$((b - 1)) $kind $t0 $(date '+%F_%T')" >> $OUT/blocks.tsv
  before=$(cat $OUT/S197.jsonl 2>/dev/null | wc -l | tr -d ' '); skip=0; restarts=0
  while true; do
    "${PY[@]}" -m bench.nd_stress run $IDS --url http://127.0.0.1:8080 --session S197 --reps 1 --out $OUT/S197.jsonl --lane npu \
      --skip $skip --stop-after-fails 3 < /dev/null >> $OUT/client.txt 2>&1; rc=$?
    [ $rc -eq 3 ] || break
    skip=$(( $(wc -l < $OUT/S197.jsonl | tr -d ' ') - before )); restarts=$((restarts + 1)); say "block $b: server hung; restart $restarts"
    [ $restarts -le 2 ] || break
    "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; "${PY[@]}" -m bench.board start npu $MODEL < /dev/null >> $OUT/start.txt 2>&1 || break
  done
  touch $OUT/.heat_stop; [[ -n $th ]] && wait $th; heater_off
  say "block $b ($kind) start ${t0} C; rows $(wc -l < $OUT/S197.jsonl | tr -d ' ')"
done
"${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1
"${PY[@]}" -m bench.nd_s197 score $OUT/S197.jsonl $OUT/blocks.tsv $OUT/lane.log $DEF > $OUT/score.json 2>&1
say "$RID done: $(grep '"reading"' $OUT/score.json)"

#!/bin/zsh
# Amendment M9-S202 (D3): calibrate on day 1, predict day 2. One session of 300 ST-1 calls (25 passes) on the default build from a cool
# start, a temperature row before every call. Day 2 starts >= 12 h after day 1 ended. Scorer: python -m bench.nd_s202 score <day1> <day2>.
#   [WAIT_FOR=<pattern>] nohup caffeinate -dimsu zsh results/nd/run_m9_s202.sh sm8650|sm8750 day1|day2 > results/nd/m9_s202_<chip>_<day>.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-}; DAY=${2:-}
case $CHIP in
  sm8650) export ANDROID_SERIAL=ab8f6592; SOC=SM8650; DEF=4; COOL_C=35.1; RID=M9-S202a ;;
  sm8750) export ANDROID_SERIAL=1d9c8f40; SOC=SM8750; DEF=6; COOL_C=42.0; RID=M9-S202b ;;
  *) echo "usage: run_m9_s202.sh sm8650|sm8750 day1|day2"; exit 2 ;;
esac
[[ $DAY == day1 || $DAY == day2 ]] || { echo "usage: run_m9_s202.sh sm8650|sm8750 day1|day2"; exit 2; }
WAIT_FOR=${WAIT_FOR:-"none-xyz-s202"}
ROOT=results/nd/m9_s202_$CHIP; OUT=$ROOT/$DAY; mkdir -p $OUT; LOG=$ROOT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); IDS=reports/data/nd_stress_ids.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
say "$RID $DAY driver start; waiting for: $WAIT_FOR"
grep -q '^### M9-S202 (D3)' reports/nd/m9_cause_prereg.md || { say "M9-S202 not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $IDS | cut -c1-16)" = a3fc2c5309dcc5a5 ] || { say "prompt file differs; stop"; exit 1; }
[ -s $OUT/S202.jsonl ] && { say "$DAY already has rows; an arm is never overwritten; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
if [[ $DAY == day2 ]]; then
  [ -s $ROOT/day1/S202.jsonl ] || { say "day 1 missing; stop"; exit 1; }
  ready=$(( $(stat -f %m $ROOT/day1/S202.jsonl) + 43200 ))
  while [ $(date +%s) -lt $ready ]; do sleep 300; done
fi
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 60; done
last=$(date +%s)
while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - last )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done
say "cooled to $c C"
"${PY[@]}" -m bench.board start npu $MODEL < /dev/null > $OUT/start.txt 2>&1 || { say "start failed; stop"; exit 1; }
"${PY[@]}" -m bench.board log npu < /dev/null > $OUT/lane.log 2>&1
hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/lane.log | head -1); off=$(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/lane.log | head -1)
say "server: $hw; $off"
[[ $hw == "hwinfo: threads $DEF" && $off == "offloaded 29/29 layers" ]] || { say "server not valid; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
"${PY[@]}" -m bench.nd_stress run $IDS --url http://127.0.0.1:8080 --session S202_$DAY --reps 25 --temp-every 1 --out $OUT/S202.jsonl --lane npu \
  < /dev/null > $OUT/client.txt 2>&1; rc=$?
"${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1
say "$RID $DAY end rc=$rc: rows $(wc -l < $OUT/S202.jsonl | tr -d ' '); cpu_max_c=$(temp)"
if [[ $DAY == day2 ]]; then
  "${PY[@]}" -m bench.nd_s202 score $ROOT/day1 $ROOT/day2 > $ROOT/score.json 2>&1
  say "$RID done: $(grep '"reading"' $ROOT/score.json)"
fi

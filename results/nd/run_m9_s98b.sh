#!/bin/zsh
# Amendment M9-S98b (corrected heater: NPU zone >= 80 C): HP (every pass starts on a chip heated to >= 85 C by a CPU heater, stopped before the pass) vs B (back
# to back), pin-swait f7a381369 (on the board since M9-44), 6 threads, 15 x 20 calls, date pinned. HP_a B_a B_b HP_b.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s98b.sh > results/nd/m9_s98b.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
HOT_C=78.0; VALID_C=75.0
OUT=results/nd/m9_hotpause2_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3; P=$B/pin-swait; L=$HOME/nd-m3-build/pin-swait/pkg/llama.cpp; LC=f7a381369
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 19:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S98b driver start"
grep -q '^## Amendment M9-S98b' reports/nd/m9_cause_prereg.md || { say "M9-S98b not in the pre-registration; stop"; exit 1; }
[ -s bench/nd_probs_s83.py ] || { say "bench/nd_probs_s83.py missing; stop"; exit 1; }
# note 1: ST-2 G4 is done
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
[[ "$bs" == "$ls_" ]] || { say "board copy of pin-swait: sha256 mismatch; stop"; exit 1; }
say "pin-swait on the board: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256"
start() { "${PY[@]}" -m bench.board start npu $MODEL $P > $1 2>&1 || { say "start failed ($1); stop"; exit 1; }; grep -q '"ready_after_s": null' $1 && { say "server not healthy ($1); stop"; exit 1; }; }
stop_() { "${PY[@]}" -m bench.board stop > /dev/null 2>&1; }
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
heater_on() { adb shell 'for i in 1 2 3 4; do nohup yes > /dev/null 2>&1 & done' < /dev/null; }
heater_off() { adb shell 'pkill -x yes' < /dev/null; }
heat_to() {   # note 1: thermostat (4 heaters; off at cpu >= 88, on below 82) until npu_max_c >= HOT_C or 20 min
  local t0=$(date +%s) c n tt on=1; heater_on
  while true; do tt=$(temp); c=${tt%% *}; n=${tt##* }
    [[ $c != None ]] && awk "BEGIN{exit !($c > 95.0)}" && { heater_off; echo "SAFETY $c"; return; }
    [[ $n != None ]] && awk "BEGIN{exit !($n >= $HOT_C)}" && break
    [ $(( $(date +%s) - t0 )) -ge 1200 ] && break
    if [[ $c != None ]]; then
      if [ $on = 1 ] && awk "BEGIN{exit !($c >= 88.0)}"; then heater_off; on=0; fi
      if [ $on = 0 ] && awk "BEGIN{exit !($c < 82.0)}"; then heater_on; on=1; fi
    fi
    sleep 1; done
  heater_off; echo "$n $(( $(date +%s) - t0 ))"
}
cool_between_arms() { local t0=$1; while true; do local c=$(temp | cut -d' ' -f1); [[ $c != None ]] && [ $(( $(date +%s) - t0 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && return; sleep 30; done; }
trap 'heater_off' EXIT
last=$(( $(date +%s) - 600 ))
for arm in HP_a B_a B_b HP_b; do
  cond=${arm%_*}
  [ -s $OUT/$arm.jsonl ] && [ $(wc -l < $OUT/$arm.jsonl) -ge 300 ] && { say "arm $arm: done before, skipped"; continue; }
  [ -e $OUT/$arm.jsonl ] && mv $OUT/$arm.jsonl $OUT/$arm.partial.$(date +%s).jsonl
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  cool_between_arms $last; temp > $OUT/$arm.before.txt
  print "pass\ttime\tcpu_c npu_c\theat_reached heat_s" > $OUT/$arm.passes.tsv
  start $OUT/$arm.start.txt; say "arm $arm start (condition $cond)"
  for k in {0..14}; do
    h="-"; [[ $cond == HP ]] && h=$(heat_to)
    [[ $h == SAFETY* ]] && { stop_; say "arm $arm: heater safety stop ($h C cpu); stop"; exit 1; }
    c_now=$(temp | cut -d' ' -f1); [[ $c_now != None ]] && awk "BEGIN{exit !($c_now > 95.0)}" && { heater_off; stop_; say "arm $arm: chip at $c_now C (> 95.0, safety stop, note 1); stop"; exit 1; }
    print "$k\t$(date '+%T')\t$(temp)\t$h" >> $OUT/$arm.passes.tsv
    "${PY[@]}" -m bench.nd_probs_s83 run $REQ --url http://localhost:8080 --lane npu --model $MODEL --build $LC \
        --session $arm --reps 1 --out $OUT/$arm.pass$k.jsonl > $OUT/$arm.pass$k.client.txt 2>&1 < /dev/null
    "${PY[@]}" -c "
import json
with open('$OUT/$arm.jsonl','a') as f:
    for l in open('$OUT/$arm.pass$k.jsonl'):
        if l.strip(): r=json.loads(l); r['rep']=$k; f.write(json.dumps(r)+'\n')" && rm $OUT/$arm.pass$k.jsonl
  done
  print "end\t$(date '+%T')\t$(temp)\t-" >> $OUT/$arm.passes.tsv
  "${PY[@]}" -m bench.board log npu > $OUT/$arm.lane.log 2>&1; stop_; temp > $OUT/$arm.after.txt; last=$(date +%s)
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1); bc=$(grep -c "$LC" $OUT/$arm.lane.log)
  s=$("${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_tune import odd_calls
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
o=odd_calls(rows); e=sum(1 for x in o['odd_calls'] if x['call']<100)
hot=sum(1 for l in list(open('$OUT/$arm.passes.tsv'))[1:16] if l.split('\t')[2].split()[1]!='None' and float(l.split('\t')[2].split()[1])>=$VALID_C)
print('calls',len(rows),'odd',o['odd'],'(first 100:',e,', after:',o['odd']-e,') failed',sum(r.get('status')!='ok' for r in rows),'passes starting with npu >= $VALID_C C:',hot)")
  say "$arm done: $hw; build $LC in $bc lane-log lines; $s"
done
say "M9-S98b done"

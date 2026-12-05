#!/bin/zsh
# Amendment M9-S98c: every pass = a fresh pin-swait server (20 agent prompts); HF passes start on a chip heated by a heater
# llama-server (pinned, ST-1 long ids) to npu >= 80 C; CF passes after cooling to <= 36 C. HF_a CF_a CF_b HF_b, 10 passes each.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s98c.sh > results/nd/m9_s98c.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
COOL_C=36.0; HOT_N=80.0
OUT=results/nd/m9_hotfresh_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; IDS=reports/data/nd_stress_ids.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
P=/data/local/tmp/llm/nd_m3/pin-swait; L=$HOME/nd-m3-build/pin-swait/pkg/llama.cpp; LC=f7a381369
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 19:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S98c driver start"
grep -q '^## Amendment M9-S98c' reports/nd/m9_cause_prereg.md || { say "not registered; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
[[ "$bs" == "$ls_" ]] || { say "pin-swait board copy differs; stop"; exit 1; }
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
stop_() { "${PY[@]}" -m bench.board stop > /dev/null 2>&1; }
startw() { "${PY[@]}" -m bench.board start npu $MODEL ${2:-} > $1 2>&1 && ! grep -q '"ready_after_s": null' $1; }
heat() {   # note 1: heat in 60 s chunks; after each chunk pause the load 5 s and read the IDLE npu temperature; until idle npu >= HOT_N (<= 20 min)
  local t0=$(date +%s) tt c n hp
  startw $OUT/heater.start.txt || { echo "HEATFAIL"; return; }
  while true; do
    "${PY[@]}" -m bench.nd_stress run $IDS --url http://127.0.0.1:8080 --session heat --reps 20 --out $OUT/heater.jsonl --lane npu --temp-every 1000000 > /dev/null 2>&1 < /dev/null &
    hp=$!; local t1=$(date +%s)
    while [ $(( $(date +%s) - t1 )) -lt 60 ]; do tt=$(temp); c=${tt%% *}; [[ $c != None ]] && awk "BEGIN{exit !($c > 95.0)}" && break; sleep 3; done
    kill $hp 2>/dev/null; wait $hp 2>/dev/null; sleep 5
    tt=$(temp); n=${tt##* }
    [[ $n != None ]] && awk "BEGIN{exit !($n >= $HOT_N)}" && break
    [ $(( $(date +%s) - t0 )) -ge 1200 ] && break
  done
  stop_; echo "$(( $(date +%s) - t0 ))"
}
cool_to() { local t0=$(date +%s) c; while true; do c=$(temp | cut -d' ' -f1); [[ $c != None ]] && [ $(( $(date +%s) - t0 )) -ge $1 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && return; sleep 15; done; }
last=$(( $(date +%s) - 600 ))
for arm in HF_a CF_a CF_b HF_b; do
  cond=${arm%_*}
  [ -s $OUT/$arm.jsonl ] && [ $(wc -l < $OUT/$arm.jsonl) -ge 200 ] && { say "arm $arm: done before, skipped"; continue; }
  [ -e $OUT/$arm.jsonl ] && mv $OUT/$arm.jsonl $OUT/$arm.partial.$(date +%s).jsonl
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  cool_to $(( 600 - ($(date +%s) - last) > 0 ? 600 - ($(date +%s) - last) : 0 ))
  print "pass\ttime\tcpu_c npu_c\tprep_s" > $OUT/$arm.passes.tsv
  say "arm $arm start (condition $cond)"
  for k in {0..9}; do
    if [[ $cond == HF ]]; then prep=$(heat); [[ $prep == HEATFAIL ]] && { say "heater start failed; stop"; exit 1; }; else t0=$(date +%s); cool_to 60; prep=$(( $(date +%s) - t0 )); fi
    startw $OUT/$arm.pass$k.start.txt $P || { say "measuring server start failed; stop"; exit 1; }
    print "$k\t$(date '+%T')\t$(temp)\t$prep" >> $OUT/$arm.passes.tsv
    "${PY[@]}" -m bench.nd_probs_s83 run $REQ --url http://localhost:8080 --lane npu --model $MODEL --build $LC \
        --session $arm --reps 1 --out $OUT/$arm.pass$k.jsonl > $OUT/$arm.pass$k.client.txt 2>&1 < /dev/null
    "${PY[@]}" -m bench.board log npu > $OUT/$arm.pass$k.lane.log 2>&1; stop_
    "${PY[@]}" -c "
import json
with open('$OUT/$arm.jsonl','a') as f:
    for l in open('$OUT/$arm.pass$k.jsonl'):
        if l.strip(): r=json.loads(l); r['rep']=$k; r['server_start']=$k; f.write(json.dumps(r)+'\n')" && rm $OUT/$arm.pass$k.jsonl
  done
  last=$(date +%s)
  s=$("${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_tune import odd_calls
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
seen={}; keep=[]
for r in rows:
    n=seen.get(r['server_start'],0); seen[r['server_start']]=n+1
    if n>=2: keep.append(r)
o=odd_calls([{},{}]+keep)
P=[l.split('\t') for l in list(open('$OUT/$arm.passes.tsv'))[1:11]]
hot=sum(1 for p in P if p[2].split()[1]!='None' and float(p[2].split()[1])>=75.0); cool=sum(1 for p in P if p[2].split()[0]!='None' and float(p[2].split()[0])<=40.0)
print('calls',len(rows),'scored',o['calls'],'odd',o['odd'],'failed',sum(r.get('status')!='ok' for r in rows),'passes npu>=75:',hot,'cpu<=40:',cool)")
  hw=$(cat $OUT/$arm.pass*.lane.log | grep -o "hwinfo: threads [0-9]*" | sort | uniq -c | tr '\n' ' ')
  say "$arm done: $hw; $s"
done
say "M9-S98c done"

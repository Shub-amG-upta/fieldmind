#!/bin/zsh
# Amendment M9-S160 (1.4 redo): garbage guard. Stock build, 6 threads, 3B, 20 agent prompts; arms G_a..G_d, 10 passes x 20 first tries each.
# After each pass every garbage call (a null log-prob OR a failed call, HTTP 500) is retried once after a server stop + start. Date pinned. After M9-S104.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s160.sh > results/nd/m9_s160.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=${COOL_C_SM8750:-36.0} ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
OUT=results/nd/m9_s160_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
P=/data/local/tmp/llm/llama.cpp; LC=99b95488c
WAIT_FOR=${WAIT_FOR:-"run_m9_s154.sh"}   # G: after M9-S155 (its driver is run_m9_s154.sh sm8750)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-28 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S160 driver start; waiting for: $WAIT_FOR"
grep -q '^## Amendments M9-S160 to M9-S163' reports/nd/m9_cause_prereg.md || { say "M9-S160 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
[[ "$(adb shell sha256sum /data/local/tmp/llm/$MODEL < /dev/null | cut -c1-16)" == 5aa3ece50ab33d09 ]] || { say "model sha differs; stop"; exit 1; }
adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -q "commit $LC" || { say "stock build missing; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
seg=0
start() { "${PY[@]}" -m bench.board start npu $MODEL $P > $OUT/$arm.seg$seg.start.txt 2>&1 && ! grep -q '"ready_after_s": null' $OUT/$arm.seg$seg.start.txt \
  || { "${PY[@]}" -m bench.board stop > /dev/null 2>&1; say "$arm seg $seg: start failed or never healthy; stop"; exit 1; }; }
restart() { "${PY[@]}" -m bench.board log npu > $OUT/$arm.seg$seg.lane.log 2>&1; "${PY[@]}" -m bench.board stop > /dev/null 2>&1; seg=$((seg + 1)); start; }
# append rows of $1 to the arm file with pass, try (first|retry) and server segment
add() { "${PY[@]}" -c "
import json,sys
with open('$OUT/$arm.jsonl','a') as f:
    for l in open(sys.argv[1]):
        if l.strip(): r=json.loads(l); r.update(pass_=int(sys.argv[2]), try_=sys.argv[3], server_start=int(sys.argv[4])); f.write(json.dumps(r)+'\n')" "$@"; }
last=$(( $(date +%s) - 600 ))
for arm in G_a G_b G_c G_d; do
  [ -s $OUT/$arm.done ] && { say "arm $arm: done before, skipped"; continue; }
  [ -e $OUT/$arm.jsonl ] && mv $OUT/$arm.jsonl $OUT/$arm.partial.$(date +%s).jsonl
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  while true; do t=$(temp | cut -d' ' -f1); [[ $t != None ]] && [ $(( $(date +%s) - last )) -ge 600 ] && awk "BEGIN{exit !($t <= $COOL_C)}" && break; say "cool cpu_max_c=$t waited=$(( $(date +%s) - last ))s"; sleep 30; done
  seg=0; start; say "arm $arm start"
  print "pass\ttime\tcpu_c npu_c\tgarbage\trestart_s" > $OUT/$arm.passes.tsv
  for k in {0..9}; do
    tp=$(temp)
    "${PY[@]}" -m bench.nd_probs run $REQ --url http://localhost:8080 --lane npu --model $MODEL --build $LC --session $arm --reps 1 \
        --out $OUT/$arm.pass$k.jsonl > $OUT/$arm.pass$k.client.txt 2>&1 < /dev/null
    add $OUT/$arm.pass$k.jsonl $k first $seg
    bad=($("${PY[@]}" -c "
import json
for l in open('$OUT/$arm.pass$k.jsonl'):
    r=json.loads(l)
    if r.get('status')!='ok' or any(t.get('logprob') is None for t in (r.get('tokens') or [])): print(r['id'])"))
    rm $OUT/$arm.pass$k.jsonl; rs=""
    for id in $bad; do
      t0=$(date +%s); restart; rs="$rs $(( $(date +%s) - t0 ))"
      "${PY[@]}" -c "import json,sys; d=json.load(open('$REQ')); d['requests']=[q for q in d['requests'] if str(q['id'])==sys.argv[1]]; json.dump(d,open('$OUT/one.json','w'))" $id
      "${PY[@]}" -m bench.nd_probs run $OUT/one.json --url http://localhost:8080 --lane npu --model $MODEL --build $LC --session $arm --reps 1 \
          --out $OUT/$arm.retry.jsonl > $OUT/$arm.retry.client.txt 2>&1 < /dev/null
      add $OUT/$arm.retry.jsonl $k retry $seg; rm $OUT/$arm.retry.jsonl
    done
    print "$k\t$(date '+%T')\t$tp\t${#bad}\t$rs" >> $OUT/$arm.passes.tsv
  done
  "${PY[@]}" -m bench.board log npu > $OUT/$arm.seg$seg.lane.log 2>&1; "${PY[@]}" -m bench.board stop > /dev/null 2>&1; last=$(date +%s)
  s=$("${PY[@]}" -c "
import json
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
g=lambda r: r.get('status')!='ok' or any(t.get('logprob') is None for t in (r.get('tokens') or []))
f=[r for r in rows if r['try_']=='first']; t=[r for r in rows if r['try_']=='retry']
print('first',len(f),'garbage',sum(map(g,f)),'retries',len(t),'garbage',sum(map(g,t)),'failed',sum(r['status']!='ok' for r in rows),'unpinned',sum(r.get('date_string')!='26 Jul 2024' for r in rows))")
  hw=$(cat $OUT/$arm.seg*.lane.log | grep -o "hwinfo: threads [0-9]*" | sort | uniq -c | tr '\n' ' ')
  echo "$s" > $OUT/$arm.done; say "$arm done: $hw; $s"
done
say "M9-S160 done"

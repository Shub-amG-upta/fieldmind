#!/bin/zsh
# Amendment M9-S156 (11.17, v75): M9-S106 retried with the paper's fix, the HMX-only cap (pin-hmxsel, ND_HMX_NHVX=1), whose calls fit
# the client timeout; -np 1 vs -np 2 (the 7.3 exception), 3B, 20 prompts x 5 per client. Copy of run_m9_s106.sh; differences: package,
# env, output, no deadline, waits for M9-S154, reading line at the end. No trap.
#   WAIT_FOR=run_m9_s154.sh nohup caffeinate -dimsu zsh results/nd/run_m9_s156.sh > results/nd/m9_s156.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024" ND_LANE_ENV="ND_HMX_NHVX=1"
COOL_C=35.1
OUT=results/nd/m9_s156_sm8650; P=/data/local/tmp/llm/nd_m3/pin-hmxsel; WAIT_FOR=${WAIT_FOR:-"none-xyz"}; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S156 driver start; waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S156' reports/nd/m9_cause_prereg.md || { say "not registered; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
until [[ "$(adb get-state 2>/dev/null)" == device ]]; do sleep 30; done
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
"${PY[@]}" -c "
import json; d=json.load(open('$REQ')); r=d['requests']; d['requests']=r[10:]+r[:10]; json.dump(d,open('$OUT/req_rot10.json','w'),indent=1)"
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
cool() { local t0=$1 c; while true; do c=$(temp | cut -d' ' -f1); [[ $c != None ]] && [ $(( $(date +%s) - t0 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && return; sleep 30; done; }
client() { "${PY[@]}" -m bench.nd_probs run $1 --url http://localhost:8080 --lane npu --model $MODEL --build 99b95488c --session $2 --reps 5 --out $3 > $3.client.txt 2>&1 < /dev/null; }
last=$(( $(date +%s) - 600 ))
for arm in S1_a S2_a S2_b S1_b; do
  [ -s $OUT/$arm.A.jsonl ] && { say "arm $arm: done before, skipped"; continue; }
  cool $last; temp > $OUT/$arm.before.txt
  np=""; [[ $arm == S2* ]] && np="-np 2"
  ND_LANE_ARGS="$np" "${PY[@]}" -m bench.board start npu $MODEL $P > $OUT/$arm.start.txt 2>&1 && ! grep -q '"ready_after_s": null' $OUT/$arm.start.txt || { say "start failed ($arm); stop"; exit 1; }
  say "arm $arm start (args '$np', env '$ND_LANE_ENV') $(temp)"
  if [[ $arm == S2* ]]; then client $REQ ${arm}A $OUT/$arm.A.jsonl & ca=$!; client $OUT/req_rot10.json ${arm}B $OUT/$arm.B.jsonl & cb=$!; wait $ca $cb
  else client $REQ ${arm}A $OUT/$arm.A.jsonl; fi
  "${PY[@]}" -m bench.board log npu > $OUT/$arm.lane.log 2>&1; "${PY[@]}" -m bench.board stop > /dev/null 2>&1
  temp > $OUT/$arm.after.txt; last=$(date +%s)
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1); slots=$(grep -o "n_slots *= *[0-9]*\|n_parallel *= *[0-9]*" $OUT/$arm.lane.log | head -1)
  s=$("${PY[@]}" -c "
import json,sys,glob; sys.path.insert(0,'.')
from bench.nd_tune import record_hash
out=[]
for f in sorted(glob.glob('$OUT/$arm.[AB].jsonl')):
    rows=[json.loads(l) for l in open(f)]
    by={}
    for r in rows[2:]:
        if r.get('tokens'): by.setdefault(r['id'],set()).add(record_hash(r['tokens']))
    out.append(f.split('.')[-2]+': varying '+str(sum(len(v)>1 for v in by.values()))+' failed '+str(sum(r['status']!='ok' for r in rows))+' of '+str(len(rows)))
print('; '.join(out))")
  say "$arm done: $hw; $slots; $s"
done
r=$("${PY[@]}" -c "
import json,sys,glob; sys.path.insert(0,'.')
from bench.nd_tune import record_hash
def vary(f):
    rows=[json.loads(l) for l in open(f)]; by={}
    for r in rows[2:]:
        if r.get('tokens'): by.setdefault(r['id'],set()).add(record_hash(r['tokens']))
    return sum(len(v)>1 for v in by.values()), sum(r['status']!='ok' for r in rows), len(rows)
s1=[vary(f) for f in sorted(glob.glob('$OUT/S1_*.A.jsonl'))]; s2=[vary(f) for f in sorted(glob.glob('$OUT/S2_*.[AB].jsonl'))]
valid=len(s1)==2 and all(v<=1 for v,_,_ in s1) and len(s2)==4 and all(n>0 and fl<=n//10 for _,fl,n in s2)
print('no reading' if not valid else ('the fix holds with two slots' if all(v<=1 for v,_,_ in s2) else 'two slots break the fix'), s1, s2)")
say "M9-S156 done: $r"

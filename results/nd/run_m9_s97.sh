#!/bin/zsh
# Amendment M9-S97: Llama 3.2 1B, default vs HMX-only cap 1, 300 calls back to back per arm (15 passes x 20 prompts),
# per-pass temperatures, date pinned. B_a C_a C_b B_b. Builds already on the device (sha256 checked); nothing pushed or deleted.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s97.sh sm8550|sm8750 > results/nd/m9_s97_<chip>.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-}
case $CHIP in
  sm8550) export ANDROID_SERIAL=8b898790 ND_HOST_PORT_OFFSET=10; COOL_C=45.0; URL=http://localhost:8090; DEF=4; WAIT_FOR="run_m9_s96.sh" ;;
  sm8750) export ANDROID_SERIAL=1d9c8f40; COOL_C=36.0; URL=http://localhost:8080; DEF=6; WAIT_FOR="run_m9_s86.sh|run_m9_s95.sh|run_st1_sm8750.sh" ;;   # G 20 Nov 00:5x: no longer waits for the chain (board idle since 23:32)
  sm8650) export ANDROID_SERIAL=ab8f6592; COOL_C=35.1; URL=http://localhost:8080; DEF=4; WAIT_FOR="run_m9_s93.sh|run_st1.sh" ;;   # S's cell (M9-S97 SM8650 note)
  *) echo "usage: run_m9_s97.sh sm8550|sm8650|sm8750"; exit 2 ;;
esac
export ND_DATE_STRING="26 Jul 2024" ALLOW_ERRORS=1
OUT=results/nd/m9_1blong_$CHIP; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf
PKG=/data/local/tmp/llm/llama.cpp; HC=/data/local/tmp/llm/nd_m3/pin-hmxcap
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S97 driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S97' reports/nd/m9_cause_prereg.md || { say "M9-S97 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "device is $soc; stop"; exit 1; }
if [[ $CHIP == sm8650 ]] && ! adb shell ls /data/local/tmp/llm/$MODEL < /dev/null > /dev/null 2>&1; then   # S: the 1B is not on the SM8650 yet
  free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt 1500 ] || { say "board free ${free} MB < 1500; stop"; exit 1; }
  adb push device/nd_pkgs/m9_s46_models_backup/$MODEL /data/local/tmp/llm/ < /dev/null | tail -1 >> $LOG; say "1B pushed (board free before ${free} MB)"
fi
[[ "$(adb shell sha256sum /data/local/tmp/llm/$MODEL < /dev/null | cut -c1-16)" == e98128a58563d115 ]] || { say "model sha differs; stop"; exit 1; }
for d in $PKG $HC; do adb shell "LD_LIBRARY_PATH=$d/lib ADSP_LIBRARY_PATH=$d/lib $d/bin/llama-server --version 2>&1" < /dev/null | grep -q 'commit 99b95488c\|commit 29fde96d6' || { say "$d: no build; stop"; exit 1; }; done
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
last=$(( $(date +%s) - 600 ))
for spec in "B_a pin" "C_a cap" "C_b cap" "B_b pin"; do
  arm=${spec%% *}; v=${spec#* }
  [ -s $OUT/$arm.jsonl ] && [ $(wc -l < $OUT/$arm.jsonl) -ge 300 ] && { say "arm $arm: done before, skipped"; continue; }
  [ -e $OUT/$arm.jsonl ] && mv $OUT/$arm.jsonl $OUT/$arm.partial.$(date +%s).jsonl
  while true; do c=$(temp | cut -d' ' -f1); [[ $c != None ]] && [ $(( $(date +%s) - last )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; say "cool cpu_max_c=$c waited=$(( $(date +%s) - last ))s"; sleep 30; done
  case $v in pin) P=$PKG; B=99b95488c; E="";; cap) P=$HC; B=29fde96d6; E="ND_HMX_NHVX=1";; esac
  ND_LANE_ENV="$E" "${PY[@]}" -m bench.board start npu $MODEL $P > $OUT/$arm.start.txt 2>&1 || { say "start failed ($arm); stop"; exit 1; }
  grep -q '"ready_after_s": null' $OUT/$arm.start.txt && { "${PY[@]}" -m bench.board log npu > $OUT/$arm.startfail.lane.log 2>&1; "${PY[@]}" -m bench.board stop > /dev/null 2>&1; say "arm $arm: server never healthy; stop"; exit 1; }
  say "arm $arm start ($v, env '$E', build $B)"
  print "pass\ttime\tcpu_c npu_c" > $OUT/$arm.passes.tsv
  for k in {0..14}; do
    print "$k\t$(date '+%T')\t$(temp)" >> $OUT/$arm.passes.tsv
    "${PY[@]}" -m bench.nd_probs run $REQ --url $URL --lane npu --model $MODEL --build $B --session $arm --reps 1 \
        --out $OUT/$arm.pass$k.jsonl > $OUT/$arm.pass$k.client.txt 2>&1 < /dev/null
    "${PY[@]}" -c "
import json,sys
with open('$OUT/$arm.jsonl','a') as f:
    for l in open('$OUT/$arm.pass$k.jsonl'):
        if l.strip(): r=json.loads(l); r['rep']=$k; f.write(json.dumps(r)+'\n')" && rm $OUT/$arm.pass$k.jsonl
  done
  print "end\t$(date '+%T')\t$(temp)" >> $OUT/$arm.passes.tsv
  "${PY[@]}" -m bench.board log npu > $OUT/$arm.lane.log 2>&1; "${PY[@]}" -m bench.board stop > /dev/null 2>&1; last=$(date +%s)
  s=$("${PY[@]}" -c "
import json,sys,statistics; sys.path.insert(0,'.')
from bench.nd_tune import record_hash, odd_calls
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
by={}
for r in rows[2:]:
    if r.get('tokens'): by.setdefault(r['id'],set()).add(record_hash(r['tokens']))
o=odd_calls(rows); e=sum(1 for x in o['odd_calls'] if x['call']<100)
lat=[r['latency_ms'] for r in rows if r.get('latency_ms')]
print('calls',len(rows),'varying',sum(len(v)>1 for v in by.values()),'odd',o['odd'],'(first 100:',e,', after:',o['odd']-e,') failed',sum(r['status']!='ok' for r in rows),'median_s',round(statistics.median(lat)/1000,3) if lat else None)")
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1); cap=$(grep -o "nd hmxcap: HMX matmuls use [0-9]*" $OUT/$arm.lane.log | head -1)
  say "$arm done: $hw ${cap:+; $cap}; $s; temps $(sed -n '2p;$p' $OUT/$arm.passes.tsv | cut -f3 | tr '\n' ' ')"
done
say "M9-S97 done ($CHIP)"

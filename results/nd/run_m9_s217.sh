#!/bin/zsh
# Amendment M9-S217 (M9-S123 with the second ready-made MediaTek NPU model, Qwen3 0.6B; reports/nd/m9_cause_prereg.md): LiteRT on a non-Qualcomm phone NPU (vivo X300 / MediaTek MT6993, or a
# Pixel with Tensor G5 / G6). One phone per call. Order: probe -> plan -> laptop files equal their registered sha256 -> push +
# sha256 on the phone -> smoke (one call, must show NPU use, else "NPU not reachable on this phone", no reading) -> counted:
#   LITE       M9-S117's 20 GSM8K questions,   60-piece answers, 300 calls, cool start, one process
#   MEDIUM     the same behind filler,         150-piece answers, 600 calls, cool start, one process
#   VERY_HARD  the same behind longer filler,  300-piece answers, TWO processes x 600 calls, straight after MEDIUM (hot)
#   A1         VERY_HARD's prompts, one process, 30 blocks of 20 (runner restarted per block, as M9-S119), cool start
# Cool start (phone) = >= 10 min idle and the hottest CPU-like zone <= 40 C; temperatures every 30 s; watchdog stops the runners
# at a CPU-like zone >= 95 C. Deletes nothing on the laptop; on the phone only its own output files before rewriting them.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s123.sh <serial> > results/nd/m9_s217_<serial>.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
SER=${1:?usage: run_m9_s123.sh <adb serial>}; export ANDROID_SERIAL=$SER
WD_C=95.0; COOL_C=40.0
PY=(env -u PYTHONPATH .venv/bin/python); TF=results/nd/.s217_files.$$
trap 'rm -f $TF' EXIT   # EXIT only: this driver starts no board server, so there is nothing else to stop
BD=/data/local/tmp/llm/nd_phone_q3   # M9-S217: own folder, so M9-S123 / S215's Gemma files are untouched
Q3=$HOME/nd-litert-npu/mediatek/Qwen3-0.6B.mediatek.mt6993.litertlm
JNI_SHA=44f900f3ea6c5224f3395c1548dfa7e825f4412ba3833f994c5c306831a57086   # litertlm-android 0.17.1 JNI, as M9-S117
lsha() { shasum -a 256 $1 | cut -d' ' -f1; }
psha() { adb shell sha256sum $1 < /dev/null 2>/dev/null | awk '{print $1}'; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { echo "phone $SER not connected (USB debugging on?); stop"; exit 1; }
grep -q '^## Amendment M9-S217 ' reports/nd/m9_cause_prereg.md || { echo "M9-S217 not in the pre-registration; stop"; exit 1; }
"${PY[@]}" -m bench.nd_phone_check files $SER > $TF 2>/dev/null || { echo "probe failed; stop"; exit 1; }
PLAN=$(head -1 $TF)
jq_() { .venv/bin/python -c "import json,sys; print(json.loads(sys.argv[1]).get(sys.argv[2]) or '')" "$PLAN" $1; }
VENDOR=$(jq_ vendor); CHIP=$(jq_ chip); BACKEND=$(jq_ backend); MODELF=$(jq_ model)
case "$VENDOR:$CHIP" in
  mediatek:MT6993) MODELF=${Q3:t} ;;   # M9-S217: MediaTek only, Qwen3 0.6B
  *) echo "chip $VENDOR $CHIP is not an M9-S123 phone ($(jq_ note)); stop"; exit 1 ;;
esac
NAME=$(adb shell getprop ro.product.model < /dev/null | tr -d '\r' | tr 'A-Z' 'a-z' | tr -cs 'a-z0-9' '_' | sed 's/_$//')
OUT=results/nd/m9_s217_$NAME; mkdir -p $OUT; LOG=$OUT/run.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
"${PY[@]}" -m bench.nd_phone_check probe $SER > $OUT/probe.json.tmp 2>/dev/null && .venv/bin/python -c "
import json,sys; d=json.load(open(sys.argv[1])); d['plan']=json.loads(sys.argv[2]); json.dump(d,open(sys.argv[3],'w'),indent=1)" $OUT/probe.json.tmp "$PLAN" $OUT/probe.json
say "M9-S217 driver start: $NAME ($VENDOR $CHIP, backend $BACKEND, model $MODELF); watchdog $WD_C C, cool <= $COOL_C C"
# laptop files against their registered hashes (reports/data/nd_phone_files.json; the JNI as M9-S117)
typeset -A SRC
while IFS=$'\t' read -r k v; do SRC[$k]=$v; done < <(tail -n +2 $TF)
SRC[model.litertlm]=$Q3   # M9-S217: the Qwen3 0.6B MT6993 build instead of Gemma 3 1B
for k in ${(k)SRC}; do
  f=${SRC[$k]}; [ -e $f ] || { say "laptop file missing: $f; stop"; exit 1; }
  if [[ $k == jni/* ]]; then want=$JNI_SHA
  else want=$(.venv/bin/python -c "import json,sys; print(json.load(open('reports/data/nd_phone_files.json'))['files'].get(sys.argv[1],{}).get('sha256',''))" ${f:t}); fi
  [[ -n $want ]] || { say "${f:t} has no registered sha256 in reports/data/nd_phone_files.json (register it first); stop"; exit 1; }
  [[ $(lsha $f) == $want ]] || { say "laptop ${f:t} sha256 differs from the registered one; stop"; exit 1; }
done
say "laptop files equal their registered sha256s (${#SRC} files)"
# phone space: what still has to be pushed + 400 MB (two NPU caches and outputs)
need=400; for k in ${(k)SRC}; do [[ $(psha $BD/$k) == $(lsha ${SRC[$k]}) ]] || need=$(( need + $(stat -f %z ${SRC[$k]}) / 1048576 + 1 )); done
free=$(adb shell df -k /data/local/tmp < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt "$need" ] || { say "phone free ${free} MB < ${need} MB needed; stop before any push"; exit 1; }
adb shell mkdir -p $BD/jni $BD/npu $BD/out $BD/cache1 $BD/cache2 < /dev/null
for k in ${(k)SRC}; do
  if [[ $(psha $BD/$k) != $(lsha ${SRC[$k]}) ]]; then
    adb push ${SRC[$k]} $BD/$k < /dev/null > /dev/null; [[ $(psha $BD/$k) == $(lsha ${SRC[$k]}) ]] || { say "$k sha256 differs after push; stop"; exit 1; }; say "pushed $k"
  fi
done
say "phone files equal the laptop's by sha256 (free before push ${free} MB)"
ENVB=""; [[ $BACKEND == google_tensor ]] && ENVB="ND_BACKEND=google_tensor "
RUN="cd $BD && ${ENVB}LD_LIBRARY_PATH=$BD/npu:$BD/jni ADSP_LIBRARY_PATH=$BD/npu CLASSPATH=$BD/runner2.jar timeout 10800 app_process -Djava.library.path=$BD/jni /system/bin NdLiteRtNpu $BD/model.litertlm $BD/npu"
temp() { "${PY[@]}" -m bench.nd_phone_check temps $SER < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
npu_ok() { "${PY[@]}" -c "import sys; sys.path.insert(0,'.'); from bench.nd_phone_check import npu_used; sys.exit(0 if npu_used(open(sys.argv[1], errors='replace').read(), sys.argv[2]) else 1)" $1 $BACKEND; }
cool() { local c; while true; do c=$(temp); [[ -n $c && $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
templog() {   # every 30 s: laptop time + hottest CPU-like zone; the watchdog stops the runners at >= WD_C
  while true; do c=$(temp); echo "$(date '+%F %T') $c" >> $OUT/$1.temps.txt
    if [[ -n $c && $c != None ]] && awk "BEGIN{exit !($c >= $WD_C)}"; then say "WATCHDOG: $c >= $WD_C C, stopping the runners"; adb shell pkill -f NdLiteRtNpu < /dev/null; touch $OUT/$1.watchdog; fi
    sleep 30; done; }
# M9-S123 note 3 (11.44): the phone's real battery, read without root if the phone allows it; one sample per ~1 s from the laptop,
# laptop epoch as the time column, so bench.nd_energy_cut reads it with an identity sync file. Fuel-gauge readings, used as read.
BAT=/sys/class/power_supply/battery
bat_ok() { adb shell "cat $BAT/current_now $BAT/voltage_now" < /dev/null 2>/dev/null | tr -d '\r' | grep -cE '^-?[0-9]+$' | grep -q '^2$'; }
batlog() {   # $1 tier: <tier>.battery/fg.csv (time,current,voltage) + syncs.csv (identity), every ~1 s until killed
  local d=$OUT/$1.battery; mkdir -p $d; : > $d/fg.csv
  while true; do
    local t=$(python3 -c 'import time; print(f"{time.time():.3f}")')
    local iv=($(adb shell "cat $BAT/current_now $BAT/voltage_now" < /dev/null 2>/dev/null | tr -d '\r'))
    [ ${#iv} -eq 2 ] && echo "$t,${iv[1]},${iv[2]}" >> $d/fg.csv
    printf "laptop_before,board_uptime,laptop_after\n%s,%s,%s\n" $t $t $t > $d/syncs.csv
    sleep 1; done; }
if bat_ok; then BATTERY=1; say "battery current / voltage readable without root: logged during every tier"; else BATTERY=0; say "battery current / voltage NOT readable without root: no energy readings on this phone"; fi
while adb shell "ps -A -o ARGS" < /dev/null 2>/dev/null | grep -q NdLiteRtNpu; do say "a runner is already running on the phone; waiting"; sleep 60; done
# stage the prompts exactly as M9-S117 (registered files checked by sha256), VERY_HARD's second process rotated by 10
typeset -A PSHA; PSHA=(reports/data/nd_litert_gsm20.json 12144d6b554a715308e392c2496eb85ea778b9a66ce17eec67f6dcbe37863f8d
  reports/data/nd_s117_medium.json 38e3bd691d1d4bf206797e8c0e39d323277233196125360c8d487d967fd19815
  reports/data/nd_s117_hard.json a543fed8a0476587828312ece272db4caf519a3ca80fa1188680129dd3ee4c8c)
for f in ${(k)PSHA}; do [[ $(lsha $f) == $PSHA[$f] ]] || { say "$f differs from the registered one; stop"; exit 1; }; done
stage() {   # tier requests reps [rotate]
  local d=$OUT/stage_$1; "${PY[@]}" -m bench.nd_litert calls $2 $d $BD/s217_$1 --reps $3 >> $LOG
  adb shell mkdir -p $BD/s217_$1/prompts < /dev/null; adb push $d/prompts/. $BD/s217_$1/prompts/ < /dev/null > /dev/null
  adb push $d/calls.tsv $BD/s217_$1/calls1.tsv < /dev/null > /dev/null
  if [[ ${4:-} == rotate ]]; then
    .venv/bin/python -c "import json,sys; d=json.load(open(sys.argv[1])); d['requests']=d['requests'][10:]+d['requests'][:10]; json.dump(d,open(sys.argv[2],'w'))" $2 $OUT/rot_$1.json
    "${PY[@]}" -m bench.nd_litert calls $OUT/rot_$1.json $d.rot $BD/s217_$1 --reps $3 >> $LOG
    adb push $d.rot/calls.tsv $BD/s217_$1/calls2.tsv < /dev/null > /dev/null
  fi; }
stage LITE reports/data/nd_litert_gsm20.json 15; stage MEDIUM reports/data/nd_s117_medium.json 30; stage VERY_HARD reports/data/nd_s117_hard.json 30 rotate
# A1's 30 blocks of 20 from VERY_HARD's process-1 list (M9-S119: 20 prompts x 30)
mkdir -p $OUT/blocks; split -l 20 -a 2 $OUT/stage_VERY_HARD/calls.tsv $OUT/blocks/c1_
[[ $(ls $OUT/blocks/c1_* | wc -l | tr -d ' ') == 30 ]] || { say "A1 staging did not give 30 blocks; stop"; exit 1; }
adb shell mkdir -p $BD/s217_A1 < /dev/null; adb push $OUT/blocks/. $BD/s217_A1/ < /dev/null > /dev/null
# smoke (not counted): the longest VERY_HARD prompt, 300 pieces, must show NPU use
adb shell "head -1 $BD/s217_VERY_HARD/calls1.tsv > $BD/s217_smoke.tsv; rm -f $BD/out/s217_smoke.jsonl; $RUN $BD/s217_smoke.tsv $BD/out/s217_smoke.jsonl 300 $BD/cache1" < /dev/null > $OUT/smoke.log 2>&1
adb pull $BD/out/s217_smoke.jsonl $OUT/smoke.jsonl < /dev/null > /dev/null 2>&1
if ! grep -q '"status":"ok"' $OUT/smoke.jsonl 2>/dev/null || ! npu_ok $OUT/smoke.log; then
  say "smoke failed or no NPU use shown (smoke.log): NPU not reachable on this phone, no reading"
  echo "{\"phone\": \"$NAME\", \"chip\": \"$CHIP\", \"reading\": \"NPU not reachable on this phone\"}" > $OUT/phone.json; exit 0
fi
say "smoke ok on the NPU: $(grep -o '"latency_ms":[0-9.]*' $OUT/smoke.jsonl)"
last=$(( $(date +%s) - 600 ))
for spec in "LITE 60 cool 1" "MEDIUM 150 cool 1" "VERY_HARD 300 hot 2"; do
  read -r T PIECES MODE NP <<< "$spec"
  [ -s $OUT/$T.done ] && { say "$T done before, skipped"; continue; }
  [[ $MODE == cool ]] && cool $last
  say "$T start ($NP process(es), $PIECES-piece answers, $MODE) cpu_max_c=$(temp)"
  templog $T & tl=$!; bl=""; [ $BATTERY = 1 ] && { batlog $T & bl=$!; }
  pids=()
  for i in $(seq 1 $NP); do
    adb shell "rm -f $BD/out/s217_${T}_$i.jsonl; $RUN $BD/s217_$T/calls$i.tsv $BD/out/s217_${T}_$i.jsonl $PIECES $BD/cache$i" < /dev/null > $OUT/${T}_$i.runner.log 2>&1 &
    pids+=($!); sleep 5
  done
  wait $pids; kill $tl 2>/dev/null; wait $tl 2>/dev/null; [ -n "$bl" ] && { kill $bl 2>/dev/null; wait $bl 2>/dev/null; }; last=$(date +%s)
  for i in $(seq 1 $NP); do
    adb pull $BD/out/s217_${T}_$i.jsonl $OUT/${T}_$i.jsonl < /dev/null > /dev/null 2>&1
    npu_ok $OUT/${T}_$i.runner.log || say "$T process $i: WARNING runner log does not show NPU use (invalid)"
    say "$T process $i end: rows $(wc -l < $OUT/${T}_$i.jsonl 2>/dev/null | tr -d ' ')"
  done
  echo done > $OUT/$T.done
  say "$T end cpu_max_c=$(temp); hottest logged $(sort -k3 -n $OUT/$T.temps.txt 2>/dev/null | tail -1 | awk '{print $3}') C"
done
if [ ! -s $OUT/A1.done ]; then
  cool $last; rm -f $OUT/A1_1.jsonl $OUT/A1.watchdog
  say "A1 start (one process, 30 blocks of 20, 300 pieces) cpu_max_c=$(temp)"
  templog A1 & tl=$!; n=0; bl=""; [ $BATTERY = 1 ] && { batlog A1 & bl=$!; }
  for b in $(ls $OUT/blocks | grep "^c1_"); do
    [ -e $OUT/A1.watchdog ] && { say "A1: watchdog tripped, stop"; break; }
    n=$((n+1))
    adb shell "rm -f $BD/out/s217_A1_1.jsonl; $RUN $BD/s217_A1/$b $BD/out/s217_A1_1.jsonl 300 $BD/cache1" < /dev/null > $OUT/A1_1_b$n.runner.log 2>&1
    adb pull $BD/out/s217_A1_1.jsonl $OUT/A1_1_b$n.jsonl < /dev/null > /dev/null 2>&1
    cat $OUT/A1_1_b$n.jsonl >> $OUT/A1_1.jsonl 2>/dev/null
    npu_ok $OUT/A1_1_b$n.runner.log || say "A1 block $n: WARNING runner log does not show NPU use"
  done
  kill $tl 2>/dev/null; wait $tl 2>/dev/null; [ -n "$bl" ] && { kill $bl 2>/dev/null; wait $bl 2>/dev/null; }; echo done > $OUT/A1.done
  say "A1 end: rows $(wc -l < $OUT/A1_1.jsonl 2>/dev/null | tr -d ' '); hottest $(sort -k3 -n $OUT/A1.temps.txt 2>/dev/null | tail -1 | awk '{print $3}') C"
fi
"${PY[@]}" -m bench.nd_s123 phone $OUT > $OUT/phone.json 2>&1
if [ $BATTERY = 1 ]; then   # M9-S123 note 3: gross J over each tier's logged span (bench.nd_energy_cut's integration), per ok call
  "${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.'); from pathlib import Path; from bench import nd_energy_cut as E
L='fuel-gauge reading (phone battery), used as read'; out={}
for d in sorted(Path('$OUT').glob('*.battery')):
    t=d.name[:-8]; s=E.samples((d/'fg.csv').read_text(), E.offsets((d/'syncs.csv').read_text()))
    calls=sum(sum(json.loads(x).get('status')=='ok' for x in open(f)) for f in Path('$OUT').glob(t+'_*.jsonl') if '_b' not in f.stem[len(t):] or t!='A1')
    out[t]=E.cut(s,{t:(s[0][0],s[-1][0])} if len(s)>1 else {},{t:calls}).get(t,{'why':'too few samples'}); out[t]['label']=L
json.dump({'label':L,'tiers':out},open('$OUT/battery_energy.json','w'),indent=1)" 2>&1 | tail -2
  say "battery energy: $(tr -d '\n ' < $OUT/battery_energy.json | grep -o '"gross_J_per_call":[-0-9.]*' | tr '\n' ' ')"
fi
say "M9-S217 done ($NAME): $(.venv/bin/python -c "import json; d=json.load(open('$OUT/phone.json')); print(d['reading'], {t: v['reading'] for t, v in d['tiers'].items()})" 2>&1)"
say "after both phones: python -m bench.nd_s123 cross results/nd/m9_s217_*/phone.json"


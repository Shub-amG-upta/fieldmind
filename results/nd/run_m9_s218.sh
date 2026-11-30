#!/bin/zsh
# Amendment M9-S218 (ST-4 on the MediaTek NPU: two different models at once, 500-piece answers, two processes + heat; built from M9-S215's driver; reports/nd/m9_cause_prereg.md). Built from M9-S123's driver (files, checks, smoke unchanged): LiteRT on a non-Qualcomm phone NPU (vivo X300 / MediaTek MT6993, or a
# Pixel with Tensor G5 / G6). One phone per call. Order: probe -> plan -> laptop files equal their registered sha256 -> push +
# sha256 on the phone -> smoke (one call, must show NPU use, else "NPU not reachable on this phone", no reading) -> counted:
#   LITE       M9-S117's 20 GSM8K questions,   60-piece answers, 300 calls, cool start, one process
#   MEDIUM     the same behind filler,         150-piece answers, 600 calls, cool start, one process
#   VERY_HARD  the same behind longer filler,  300-piece answers, TWO processes x 600 calls, straight after MEDIUM (hot)
#   A1         VERY_HARD's prompts, one process, 30 blocks of 20 (runner restarted per block, as M9-S119), cool start
# Cool start (phone) = >= 10 min idle and the hottest CPU-like zone <= 40 C; temperatures every 30 s; watchdog stops the runners
# at a CPU-like zone >= 95 C. Deletes nothing on the laptop; on the phone only its own output files before rewriting them.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s123.sh <serial> > results/nd/m9_s123_<serial>.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
SER=${1:?usage: run_m9_s123.sh <adb serial>}; export ANDROID_SERIAL=$SER
WD_C=95.0; COOL_C=40.0
PY=(env -u PYTHONPATH .venv/bin/python); TF=results/nd/.s123_files.$$
trap 'rm -f $TF' EXIT   # EXIT only: this driver starts no board server, so there is nothing else to stop
BD=/data/local/tmp/llm/nd_phone
JNI_SHA=44f900f3ea6c5224f3395c1548dfa7e825f4412ba3833f994c5c306831a57086   # litertlm-android 0.17.1 JNI, as M9-S117
lsha() { shasum -a 256 $1 | cut -d' ' -f1; }
psha() { adb shell sha256sum $1 < /dev/null 2>/dev/null | awk '{print $1}'; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { echo "phone $SER not connected (USB debugging on?); stop"; exit 1; }
grep -q '^## Amendment M9-S218 ' reports/nd/m9_cause_prereg.md || { echo "M9-S218 not in the pre-registration; stop"; exit 1; }
"${PY[@]}" -m bench.nd_phone_check files $SER > $TF 2>/dev/null || { echo "probe failed; stop"; exit 1; }
PLAN=$(head -1 $TF)
jq_() { .venv/bin/python -c "import json,sys; print(json.loads(sys.argv[1]).get(sys.argv[2]) or '')" "$PLAN" $1; }
VENDOR=$(jq_ vendor); CHIP=$(jq_ chip); BACKEND=$(jq_ backend); MODELF=$(jq_ model)
case "$VENDOR:$CHIP" in
  mediatek:MT6993|"google:Tensor G5"|"google:Tensor G6") ;;
  *) echo "chip $VENDOR $CHIP is not an M9-S123 phone ($(jq_ note)); stop"; exit 1 ;;
esac
NAME=$(adb shell getprop ro.product.model < /dev/null | tr -d '\r' | tr 'A-Z' 'a-z' | tr -cs 'a-z0-9' '_' | sed 's/_$//')
OUT=results/nd/m9_s218_$NAME; mkdir -p $OUT; LOG=$OUT/run.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
"${PY[@]}" -m bench.nd_phone_check probe $SER > $OUT/probe.json.tmp 2>/dev/null && .venv/bin/python -c "
import json,sys; d=json.load(open(sys.argv[1])); d['plan']=json.loads(sys.argv[2]); json.dump(d,open(sys.argv[3],'w'),indent=1)" $OUT/probe.json.tmp "$PLAN" $OUT/probe.json
say "M9-S218 driver start: $NAME ($VENDOR $CHIP, backend $BACKEND, model $MODELF); watchdog $WD_C C, cool <= $COOL_C C"
# laptop files against their registered hashes (reports/data/nd_phone_files.json; the JNI as M9-S117)
typeset -A SRC
while IFS=$'\t' read -r k v; do SRC[$k]=$v; done < <(tail -n +2 $TF)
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
typeset -A PSHA; PSHA=(reports/data/nd_s117_hard.json a543fed8a0476587828312ece272db4caf519a3ca80fa1188680129dd3ee4c8c
  reports/data/nd_st3_tep6_700.json a8896a05add8d8f4)
for f in ${(k)PSHA}; do [[ $(lsha $f) == $PSHA[$f]* ]] || { say "$f differs from the registered one; stop"; exit 1; }; done
stage() {   # arm requests reps nproc rot: calls<k>.tsv for process k, its list rotated by (k-1)*rot prompts
  local d=$OUT/stage_$1 k; adb shell mkdir -p $BD/s218_$1/prompts < /dev/null
  for k in $(seq 1 $4); do
    .venv/bin/python -c "import json,sys; d=json.load(open(sys.argv[1])); r=int(sys.argv[3]); d['requests']=d['requests'][r:]+d['requests'][:r]; json.dump(d,open(sys.argv[2],'w'))" $2 $OUT/rot_$1_$k.json $(( (k-1) * $5 ))
    "${PY[@]}" -m bench.nd_litert calls $OUT/rot_$1_$k.json $d.$k $BD/s218_$1 --reps $3 >> $LOG
    adb push $d.$k/prompts/. $BD/s218_$1/prompts/ < /dev/null > /dev/null; adb push $d.$k/calls.tsv $BD/s218_$1/calls$k.tsv < /dev/null > /dev/null
  done; }
stage MIX2 reports/data/nd_s117_hard.json 30 2 10; stage TEPL2 reports/data/nd_st3_tep6_700.json 100 2 3; stage P2H reports/data/nd_s117_hard.json 30 2 10
adb shell "mkdir -p $BD/s123_VERY_HARD; [ -s $BD/s123_VERY_HARD/calls1.tsv ] || cp $BD/s218_MIX2/calls1.tsv $BD/s123_VERY_HARD/calls1.tsv" < /dev/null
# smoke (not counted): the longest VERY_HARD prompt, 300 pieces, must show NPU use
adb shell "head -1 $BD/s123_VERY_HARD/calls1.tsv > $BD/s218_smoke.tsv; rm -f $BD/out/s218_smoke.jsonl; $RUN $BD/s218_smoke.tsv $BD/out/s218_smoke.jsonl 300 $BD/cache1" < /dev/null > $OUT/smoke.log 2>&1
adb pull $BD/out/s218_smoke.jsonl $OUT/smoke.jsonl < /dev/null > /dev/null 2>&1
if ! grep -q '"status":"ok"' $OUT/smoke.jsonl 2>/dev/null || ! npu_ok $OUT/smoke.log; then
  say "smoke failed or no NPU use shown (smoke.log): NPU not reachable on this phone, no reading"
  echo "{\"phone\": \"$NAME\", \"chip\": \"$CHIP\", \"reading\": \"NPU not reachable on this phone\"}" > $OUT/phone.json; exit 0
fi
say "smoke ok on the NPU: $(grep -o '"latency_ms":[0-9.]*' $OUT/smoke.jsonl)"
burn_on()  { local k; for k in $(seq 1 8); do adb shell "nohup sh -c 'while :; do :; done' > /dev/null 2>&1 &" < /dev/null; done; say "H1: 8 busy loops started on the phone CPU"; }
burn_off() { adb shell "pkill -f 'while :; do :; done'" < /dev/null; say "busy loops stopped"; }
last=$(( $(date +%s) - 600 ))
# arm pieces mode nproc   (mode: cool = cool start; heat = cool start + phone CPU busy loops for the whole arm)
# M9-S218: process 2 of MIX2 runs Qwen3 0.6B (M9-S217's phone folder and files, sha256 checked here); every other process runs Gemma 3 1B
BDQ=/data/local/tmp/llm/nd_phone_q3
[[ $(psha $BDQ/model.litertlm) == cc87c8a3df6eb680266a385c22fc3e867824495ff676583716ebe77e6ddd6c97 ]] || { say "Qwen3 model not on the phone at $BDQ (M9-S217 pushes it); stop"; exit 1; }
RUNQ="cd $BDQ && LD_LIBRARY_PATH=$BDQ/npu:$BDQ/jni ADSP_LIBRARY_PATH=$BDQ/npu CLASSPATH=$BDQ/runner2.jar timeout 10800 app_process -Djava.library.path=$BDQ/jni /system/bin NdLiteRtNpu $BDQ/model.litertlm $BDQ/npu"
for spec in "MIX2 300 cool 2 mix" "TEPL2 500 cool 2 g" "P2H 300 heat 2 g"; do
  read -r T PIECES MODE NP MODELS <<< "$spec"
  [ -s $OUT/$T.done ] && { say "$T done before, skipped"; continue; }
  cool $last; rm -f $OUT/$T.watchdog
  [[ $MODE == heat ]] && burn_on
  say "$T start ($NP process(es), $PIECES-piece answers, $MODE) cpu_max_c=$(temp)"
  templog $T & tl=$!
  pids=()
  for i in $(seq 1 $NP); do
    R=$RUN; CD=$BD/cache$i; [[ $MODELS == mix && $i == 2 ]] && { R=$RUNQ; CD=$BDQ/cache_s218; }
    adb shell "mkdir -p $CD; $R $BD/s218_$T/calls$i.tsv $BD/out/s218_${T}_${i}_$(date +%s).jsonl $PIECES $CD" < /dev/null > $OUT/${T}_$i.runner.log 2>&1 &
    pids+=($!); sleep 5
  done
  wait $pids; kill $tl 2>/dev/null; wait $tl 2>/dev/null; [[ $MODE == heat ]] && burn_off; last=$(date +%s)
  for i in $(seq 1 $NP); do
    f=$(adb shell "ls -t $BD/out/s218_${T}_${i}_*.jsonl | head -1" < /dev/null | tr -d '\r'); adb pull $f $OUT/${T}_$i.jsonl < /dev/null > /dev/null 2>&1
    npu_ok $OUT/${T}_$i.runner.log || say "$T process $i: WARNING runner log does not show NPU use (invalid)"
    say "$T process $i end: rows $(wc -l < $OUT/${T}_$i.jsonl 2>/dev/null | tr -d ' ')"
  done
  echo done > $OUT/$T.done
  say "$T end cpu_max_c=$(temp); hottest logged $(sort -k3 -n $OUT/$T.temps.txt 2>/dev/null | tail -1 | awk '{print $3}') C"
done
"${PY[@]}" -m bench.nd_litert_s117 read MIX2=$OUT/MIX2_1.jsonl,$OUT/MIX2_2.jsonl TEPL2=$OUT/TEPL2_1.jsonl,$OUT/TEPL2_2.jsonl P2H=$OUT/P2H_1.jsonl,$OUT/P2H_2.jsonl > $OUT/reading.json 2>&1
say "M9-S218 done: $(.venv/bin/python -c "import json; d=json.load(open('$OUT/reading.json'))['tiers']; print({k: v['reading'] for k, v in d.items()})" 2>&1)"

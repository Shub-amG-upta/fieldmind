#!/bin/zsh
# Amendment M9-S120b (reports/nd/m9_cause_prereg.md, registered with M9-S124-S129): do LiteRT's changes flip right / wrong
# answers on prompts it answers as maths? SM8650. Prompts nd_litert_gsm20.json (12144d6b..., LiteRT answers them in LITE),
# 300-piece answers.  Q2: LiteRT NPU (M9-S117's files and runner), two processes, 30 blocks of 20 per process, cool start.
# QL: llama.cpp NPU Gemma 3 1B (bench.nd_s118, raw text, greedy), one process, 600 calls, cool start, M9-S118 note 1's guard.
# Readings: bench.nd_litert_s119 answers (+ text reading) for each. Deletes nothing except its own files before rewriting them.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s120b.sh > results/nd/m9_s120b_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
LD=${ND_LITERT_DIR:-$HOME/nd-litert-npu}; export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592}; SOC=SM8650; COOL_C=35.1
WAIT_FOR=${WAIT_FOR:-"run_m9_s124.sh"}
typeset -A SHA LSRC
SHA=(runner.jar cf23e870202200a352ade3a2c53258e93a800ad300df0ca530980f328b2bd678
     jni/liblitertlm_jni.so 44f900f3ea6c5224f3395c1548dfa7e825f4412ba3833f994c5c306831a57086
     dispatch/libLiteRtDispatch_Qualcomm.so 22e2d581555617c4a4dabc46ed74833829816e9cd13a0eea27dd4d2178049751
     qnn250/libQnnHtp.so 30e2981965e687d71626c91397867da81247c639e598f49fa5d139cbb21255d0
     qnn250/libQnnHtpPrepare.so 9290ee987dbc8f6924574dd23fff1f109f2f153889035af7b34e41acfdd7e0b8
     qnn250/libQnnSystem.so ca9e5429c77380e1c3f5a401f00288915ec2f6cc478979bafd57c665391d432f
     model.litertlm 85d2ea5199802f913818d53897b3a304bcf983abb993393e6b1749fbdb005552
     qnn250/libQnnHtpV75Skel.so 3e9774b74769915b4f54364f8fc25887b3439561a970dca57c9f4dc9612b38af
     qnn250/libQnnHtpV75Stub.so eca06fdf5bba9d9a291eae6d53ca46c7432e57be6c8e0565a628f2acc353b0a1)
LSRC=(runner.jar $LD/jrunner/runner.jar jni/liblitertlm_jni.so $LD/jrunner/lib/liblitertlm_jni.so
      dispatch/libLiteRtDispatch_Qualcomm.so $LD/dispatch/libLiteRtDispatch_Qualcomm.so
      model.litertlm $LD/Gemma3-1B-IT_q4_ekv1280_sm8650.litertlm)
for k in ${(k)SHA}; do [[ $k == qnn250/* ]] && LSRC[$k]=$LD/qnn250/${k:t}; done
OUT=results/nd/m9_s120b_sm8650; mkdir -p $OUT; LOG=$OUT/run.log
BD=/data/local/tmp/llm/nd_litert_npu; BM=$BD/model.litertlm
RUN="cd $BD && LD_LIBRARY_PATH=$BD/qnn250:$BD/jni ADSP_LIBRARY_PATH=$BD/qnn250 CLASSPATH=$BD/runner.jar timeout 3600 app_process -Djava.library.path=$BD/jni /system/bin NdLiteRtNpu $BM $BD/qnn250"
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
bsha() { adb shell sha256sum $1 < /dev/null 2>/dev/null | awk '{print $1}'; }
lsha() { shasum -a 256 $1 | cut -d' ' -f1; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
npu_ok() { grep -q 'backend=npu' $1 && grep -q 'NPU accelerator registered\.' $1 && grep -q 'libQnnHtp.so' $1 && grep -q 'Loaded qnn shared library' $1 \
  && grep -q 'DispatchDelegate::Initialize' $1 && ! grep -q -i 'Failed to initialize Dispatch API\|Qnn System library version' $1; }
templog() {   # every 30 s: laptop time + cpu_max_c; watchdog stops the runners at >= 95 C
  while true; do c=$(temp); echo "$(date '+%F %T') $c" >> $OUT/$1.temps.txt
    if [[ $c != None ]] && awk "BEGIN{exit !($c >= 95.0)}"; then say "WATCHDOG: cpu_max_c $c >= 95 C, stopping the runners"; adb shell pkill -f NdLiteRtNpu < /dev/null; touch $OUT/$1.watchdog; fi
    sleep 30; done; }
say "M9-S120b driver start ($SOC); waiting for: $WAIT_FOR"
grep -q '^## Amendments M9-S124' reports/nd/m9_cause_prereg.md && grep -q 'M9-S120b — LiteRT answers right' reports/nd/m9_cause_prereg.md || { say "M9-S120b not in the pre-registration; stop"; exit 1; }
typeset -A PSHA; PSHA=(reports/data/nd_litert_gsm20.json 12144d6b554a715308e392c2496eb85ea778b9a66ce17eec67f6dcbe37863f8d)
for f in ${(k)PSHA}; do [[ $(lsha $f) == $PSHA[$f] ]] || { say "$f differs from the registered one; stop"; exit 1; }; done
for k in ${(k)SHA}; do [[ $(lsha $LSRC[$k]) == $SHA[$k] ]] || { say "laptop $LSRC[$k] sha256 differs; stop"; exit 1; }; done
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc, not $SOC; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-perplexity genie-t2t-run app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 30; done
need=300; for k in ${(k)SHA}; do [[ $(bsha $BD/$k) == $SHA[$k] ]] || need=$(( need + $(stat -f %z $LSRC[$k]) / 1048576 + 1 )); done
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt "$need" ] || { say "board free ${free} MB < ${need} MB needed; stop before any push"; exit 1; }
adb shell mkdir -p $BD/qnn250 $BD/jni $BD/dispatch $BD/out $BD/cache1 $BD/cache2 < /dev/null
for k in ${(k)SHA}; do
  if [[ $(bsha $BD/$k) != $SHA[$k] ]]; then
    adb push $LSRC[$k] $BD/$k < /dev/null > /dev/null; [[ $(bsha $BD/$k) == $SHA[$k] ]] || { say "$k sha256 differs after push; stop"; exit 1; }; say "pushed $k"
  fi
done
adb shell "[ -e $BD/qnn250/libLiteRtDispatch_Qualcomm.so ] || ln -s $BD/dispatch/libLiteRtDispatch_Qualcomm.so $BD/qnn250/libLiteRtDispatch_Qualcomm.so" < /dev/null
say "board files equal the registered sha256s (free ${free} MB)"
stage() {   # name requests -> 30 block files of 20 calls per process on the board (process 2: list rotated by 10)
  local d=$OUT/stage_$1
  "${PY[@]}" -m bench.nd_litert calls $2 $d $BD/s119_$1 --reps 30 >> $LOG
  .venv/bin/python -c "import json,sys; d=json.load(open(sys.argv[1])); d['requests']=d['requests'][10:]+d['requests'][:10]; json.dump(d,open(sys.argv[2],'w'))" $2 $d.rot.json
  "${PY[@]}" -m bench.nd_litert calls $d.rot.json $d.rot $BD/s119_$1 --reps 30 >> $LOG
  rm -rf $d/blocks; mkdir -p $d/blocks
  split -l 20 -a 2 $d/calls.tsv $d/blocks/c1_; split -l 20 -a 2 $d.rot/calls.tsv $d/blocks/c2_
  [[ $(ls $d/blocks/c1_* | wc -l | tr -d ' ') == 30 ]] || { say "$1: staging did not give 30 blocks; stop"; exit 1; }
  adb shell mkdir -p $BD/s119_$1/prompts $BD/s119_$1/blocks < /dev/null
  adb push $d/prompts/. $BD/s119_$1/prompts/ < /dev/null > /dev/null; adb push $d/blocks/. $BD/s119_$1/blocks/ < /dev/null > /dev/null; }
stage G reports/data/nd_litert_gsm20.json
# smoke (not counted): the first G prompt with a 300-piece answer, on the NPU
adb shell "head -1 $BD/s119_G/blocks/c1_aa > $BD/s119_smoke.tsv; rm -f $BD/out/s119_smoke.jsonl; $RUN $BD/s119_smoke.tsv $BD/out/s119_smoke.jsonl 300 $BD/cache1" < /dev/null > $OUT/smoke.log 2>&1
adb pull $BD/out/s119_smoke.jsonl $OUT/smoke.jsonl < /dev/null > /dev/null 2>&1
if ! grep -q '"status":"ok"' $OUT/smoke.jsonl 2>/dev/null || ! npu_ok $OUT/smoke.log; then say "smoke failed or not on the NPU (smoke.log): stop before any counted call"; exit 1; fi
say "smoke ok on the NPU: $(.venv/bin/python -c 'import json,sys; sys.path.insert(0,"."); from bench import nd_gsm8k; r=json.loads(open(sys.argv[1]).readline()); print("latency_ms", r["latency_ms"], "final number", nd_gsm8k.final_number(r["reply"]))' $OUT/smoke.jsonl 2>/dev/null)"
proc() {   # arm stage process hold: 30 blocks, appended to $OUT/<arm>_<process>.jsonl
  local arm=$1 st=$2 i=$3 hold=$4 b c n=0
  for b in $(ls $OUT/stage_$st/blocks | grep "^c${i}_"); do
    [ -e $OUT/$arm.watchdog ] && { say "$arm process $i: watchdog tripped, stop"; return; }
    if [[ $hold == hold ]]; then while true; do c=$(temp); [[ $c != None ]] && awk "BEGIN{exit !($c <= $HOLD_C)}" && break; sleep 15; done; fi
    n=$((n+1))
    adb shell "rm -f $BD/out/s119_${arm}_$i.jsonl; $RUN $BD/s119_$st/blocks/$b $BD/out/s119_${arm}_$i.jsonl 300 $BD/cache$i" < /dev/null > $OUT/${arm}_${i}_b$n.runner.log 2>&1
    adb pull $BD/out/s119_${arm}_$i.jsonl $OUT/${arm}_${i}_b$n.jsonl < /dev/null > /dev/null 2>&1
    cat $OUT/${arm}_${i}_b$n.jsonl >> $OUT/${arm}_$i.jsonl 2>/dev/null
    npu_ok $OUT/${arm}_${i}_b$n.runner.log || say "$arm process $i block $n: WARNING runner log does not show NPU use"
  done; }
last=$(( $(date +%s) - 600 ))
for spec in "Q2 G 2 run"; do
  read -r ARM ST NP MODE <<< "$spec"
  [ -s $OUT/$ARM.done ] && { say "$ARM done before, skipped"; continue; }
  cool $last
  rm -f $OUT/${ARM}_1.jsonl $OUT/${ARM}_2.jsonl $OUT/$ARM.watchdog
  say "$ARM start ($NP process(es), $MODE, stage $ST) cpu_max_c=$(temp)"
  templog $ARM & tl=$!
  pids=(); for i in $(seq 1 $NP); do proc $ARM $ST $i $MODE & pids+=($!); sleep 5; done
  wait $pids; kill $tl 2>/dev/null; wait $tl 2>/dev/null
  last=$(date +%s); echo done > $OUT/$ARM.done
  say "$ARM end: rows $(for i in $(seq 1 $NP); do wc -l < $OUT/${ARM}_$i.jsonl 2>/dev/null | tr -d ' '; done | tr '\n' ' ')cpu_max_c=$(temp); hottest $(sort -k3 -n $OUT/$ARM.temps.txt 2>/dev/null | tail -1 | awk '{print $3}') C; median $(sort -k3 -n $OUT/$ARM.temps.txt 2>/dev/null | awk '{a[NR]=$3} END{print a[int((NR+1)/2)]}') C"
done
"${PY[@]}" -m bench.nd_litert_s119 answers reports/data/nd_litert_gsm20.json $OUT/Q2_1.jsonl $OUT/Q2_2.jsonl > $OUT/answers_Q2.json 2>&1
say "Q2 (LiteRT, two processes): $(.venv/bin/python -c "import json; d=json.load(open('$OUT/answers_Q2.json')); print(d['reading'], 'acc', d['accuracy'], 'flips', d['questions_right_wrong_flips'], 'text', d['text'])" 2>&1)"
# ---- QL: llama.cpp NPU, Gemma 3 1B, the same prompts and answer length, one process, cool start
GGUF=gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf; URL=http://127.0.0.1:8080
if [ ! -s $OUT/QL.done ]; then
  cool $last
  ND_LANE_ENV="" "${PY[@]}" -m bench.board start npu $GGUF < /dev/null > $OUT/QL.start.txt 2>&1 || { say "QL: start failed; stop"; exit 1; }
  ok=0; for i in {1..150}; do curl -s -m 2 $URL/health | grep -q ok && { ok=1; break; }; sleep 2; done
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/QL.lane.log 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/QL.lane.log | head -1); say "QL lane: health $ok; $hw; $(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/QL.lane.log | head -1)"
  [[ $ok == 1 && $hw == "hwinfo: threads 4" ]] || { say "QL: lane not valid; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
  rm -f $OUT/QL_1.jsonl; say "QL start cpu_max_c=$(temp)"
  templog QL & tl=$!
  done_n=0; restarts=0
  while true; do
    "${PY[@]}" -m bench.nd_s118 run reports/data/nd_litert_gsm20.json --url $URL --session QL --reps 30 --n-predict 300 --out $OUT/QL_1.jsonl \
      --skip $done_n --stop-after-fails 3 < /dev/null >> $LOG 2>&1; rc=$?
    [ $rc -eq 3 ] || break
    [ -e $OUT/QL.watchdog ] && break
    done_n=$(wc -l < $OUT/QL_1.jsonl | tr -d ' '); restarts=$((restarts + 1)); say "QL: lane hung after $done_n calls; restart $restarts"
    [ $restarts -le 2 ] || break
    "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; ND_LANE_ENV="" "${PY[@]}" -m bench.board start npu $GGUF < /dev/null >> $OUT/QL.start.txt 2>&1
    for i in {1..150}; do curl -s -m 2 $URL/health | grep -q ok && break; sleep 2; done
  done
  kill $tl 2>/dev/null; wait $tl 2>/dev/null
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; echo done > $OUT/QL.done
  say "QL end: rows $(wc -l < $OUT/QL_1.jsonl | tr -d ' '); hottest $(sort -k3 -n $OUT/QL.temps.txt 2>/dev/null | tail -1 | awk '{print $3}') C"
fi
"${PY[@]}" -m bench.nd_litert_s119 answers reports/data/nd_litert_gsm20.json $OUT/QL_1.jsonl > $OUT/answers_QL.json 2>&1
"${PY[@]}" -m bench.nd_litert_s117 read Q2=$OUT/Q2_1.jsonl,$OUT/Q2_2.jsonl QL=$OUT/QL_1.jsonl --calls Q2=600,QL=600 > $OUT/validity.json 2>&1
say "M9-S120b done: Q2 $(.venv/bin/python -c "import json; d=json.load(open('$OUT/answers_Q2.json')); print(d['reading'], d['text'])" 2>&1) | QL $(.venv/bin/python -c "import json; d=json.load(open('$OUT/answers_QL.json')); print(d['reading'], d['text'])" 2>&1)"

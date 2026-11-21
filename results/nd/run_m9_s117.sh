#!/bin/zsh
# Amendment M9-S117 (reports/nd/m9_cause_prereg.md): LiteRT-LM on the Qualcomm NPU under three stress tiers, either board.
#   LITE       20 GSM8K questions (<= 123 tokens),  60-piece answers, 300 calls (x15),  cool start, one process
#   MEDIUM     the same 20 behind filler (<= 508),  150-piece answers, 600 calls (x30), cool start, one process
#   VERY_HARD  the same 20 behind longer filler (<= 844), 300-piece answers, TWO processes at once x 600 calls each,
#              straight after MEDIUM with no cooling (hot); watchdog kills the runners at cpu_max_c >= 95 C
# Runner: NdLiteRtNpu (Java, litertlm-android 0.17.1) via app_process; QNN runtime 2.50.0; Google Maven dispatch 2.3.2.
# Laptop files under $ND_LITERT_DIR (default ~/nd-litert-npu; `results/nd/setup_litert_s117.sh` fetches them), every file
# checked by sha256 on the laptop and after any push. Deletes nothing except its own output files before rewriting them.
#   SM8650: nohup caffeinate -dimsu zsh results/nd/run_m9_s117.sh sm8650 > results/nd/m9_s117_sm8650.out 2>&1 < /dev/null &
#   SM8750: ANDROID_SERIAL=<serial> WAIT_FOR="<your drivers>" nohup caffeinate -dimsu zsh results/nd/run_m9_s117.sh sm8750 \
#             > results/nd/m9_s117_sm8750.out 2>&1 < /dev/null &
set -u
WD_C=${WATCHDOG_C:-95.0}   # VERY_HARD watchdog, cpu_max_c; 95.0 as registered; SM8750: 105.0 (M9-S117 note 1)
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}; LD=${ND_LITERT_DIR:-$HOME/nd-litert-npu}
typeset -A SHA LSRC
SHA=(runner.jar cf23e870202200a352ade3a2c53258e93a800ad300df0ca530980f328b2bd678
     jni/liblitertlm_jni.so 44f900f3ea6c5224f3395c1548dfa7e825f4412ba3833f994c5c306831a57086
     dispatch/libLiteRtDispatch_Qualcomm.so 22e2d581555617c4a4dabc46ed74833829816e9cd13a0eea27dd4d2178049751
     qnn250/libQnnHtp.so 30e2981965e687d71626c91397867da81247c639e598f49fa5d139cbb21255d0
     qnn250/libQnnHtpPrepare.so 9290ee987dbc8f6924574dd23fff1f109f2f153889035af7b34e41acfdd7e0b8
     qnn250/libQnnSystem.so ca9e5429c77380e1c3f5a401f00288915ec2f6cc478979bafd57c665391d432f)
LSRC=(runner.jar $LD/jrunner/runner.jar jni/liblitertlm_jni.so $LD/jrunner/lib/liblitertlm_jni.so
      dispatch/libLiteRtDispatch_Qualcomm.so $LD/dispatch/libLiteRtDispatch_Qualcomm.so)
case $CHIP in
  sm8650) export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592}; SOC=SM8650; COOL_C=35.1; Q=$LD/qnn250
          WAIT_FOR=${WAIT_FOR:-"run_m9_s101j.sh"}
          SHA[model.litertlm]=85d2ea5199802f913818d53897b3a304bcf983abb993393e6b1749fbdb005552
          LSRC[model.litertlm]=$LD/Gemma3-1B-IT_q4_ekv1280_sm8650.litertlm
          SHA[qnn250/libQnnHtpV75Skel.so]=3e9774b74769915b4f54364f8fc25887b3439561a970dca57c9f4dc9612b38af
          SHA[qnn250/libQnnHtpV75Stub.so]=eca06fdf5bba9d9a291eae6d53ca46c7432e57be6c8e0565a628f2acc353b0a1;;
  sm8750) [[ -n ${ANDROID_SERIAL:-} ]] || { echo "set ANDROID_SERIAL to the SM8750's serial"; exit 1; }
          SOC=SM8750; COOL_C=36.0; Q=$LD/qnn250_v79; WAIT_FOR=${WAIT_FOR:-"run_m9_s116.sh"}
          SHA[model.litertlm]=1904ceff9591e7a140df3a672c800e8e7bee8337526484b00f69ccef4fa2d60a
          LSRC[model.litertlm]=$LD/sm8750/Gemma3-1B-IT_q4_ekv1280_sm8750.litertlm
          SHA[qnn250/libQnnHtpV79Skel.so]=860c9d2e7c937c9fb8f8f18daa9a79cab6c566066a2d36f235f6c8708fdc75bd
          SHA[qnn250/libQnnHtpV79Stub.so]=d9f5eca67297125c572995526fc97b1c04cf6b8eb14c81eb0cef5115f58aa766;;
  *) echo "chip must be sm8650 or sm8750"; exit 1;;
esac
for k in ${(k)SHA}; do [[ $k == qnn250/* ]] && LSRC[$k]=$Q/${k:t}; done
OUT=results/nd/m9_s117_$CHIP; mkdir -p $OUT; LOG=$OUT/run.log
BD=/data/local/tmp/llm/nd_litert_npu; BM=$BD/model.litertlm
RUN="cd $BD && LD_LIBRARY_PATH=$BD/qnn250:$BD/jni ADSP_LIBRARY_PATH=$BD/qnn250 CLASSPATH=$BD/runner.jar timeout 10800 app_process -Djava.library.path=$BD/jni /system/bin NdLiteRtNpu $BM $BD/qnn250"   # 3 h cap per runner (a hung NPU session cannot stall the driver)
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
bsha() { adb shell sha256sum $1 < /dev/null 2>/dev/null | awk '{print $1}'; }
lsha() { shasum -a 256 $1 | cut -d' ' -f1; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
npu_ok() { grep -q 'backend=npu' $1 && grep -q 'NPU accelerator registered\.' $1 && grep -q 'libQnnHtp.so' $1 && grep -q 'Loaded qnn shared library' $1 \
  && grep -q 'DispatchDelegate::Initialize' $1 && ! grep -q -i 'Failed to initialize Dispatch API\|Qnn System library version' $1; }
templog() {   # every 30 s: laptop time + cpu_max_c; the watchdog stops the runners at >= 95 C (VERY_HARD only)
  while true; do c=$(temp); echo "$(date '+%F %T') $c" >> $OUT/$1.temps.txt
    if [[ $2 == watch && $c != None ]] && awk "BEGIN{exit !($c >= $WD_C)}"; then say "WATCHDOG: cpu_max_c $c >= $WD_C C, stopping the runners"; adb shell pkill -f NdLiteRtNpu < /dev/null; fi
    sleep 30; done; }
say "M9-S117 driver start ($CHIP, $SOC); watchdog $WD_C C; waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S117' reports/nd/m9_cause_prereg.md || { say "M9-S117 not in the pre-registration; stop"; exit 1; }
[[ $WD_C == 95.0 ]] || grep -q "^\*\*M9-S117 note 1" reports/nd/m9_cause_prereg.md || { say "watchdog $WD_C C needs M9-S117 note 1; stop"; exit 1; }
[[ ${SHA[model.litertlm]} == S8750_MODEL_SHA ]] && { say "SM8750 model sha256 not filled in; stop"; exit 1; }
typeset -A PSHA; PSHA=(reports/data/nd_litert_gsm20.json 12144d6b554a715308e392c2496eb85ea778b9a66ce17eec67f6dcbe37863f8d
  reports/data/nd_s117_medium.json 38e3bd691d1d4bf206797e8c0e39d323277233196125360c8d487d967fd19815
  reports/data/nd_s117_hard.json a543fed8a0476587828312ece272db4caf519a3ca80fa1188680129dd3ee4c8c)
for f in ${(k)PSHA}; do [[ $(lsha $f) == $PSHA[$f] ]] || { say "$f differs from the registered one; stop"; exit 1; }; done
for k in ${(k)SHA}; do [[ $(lsha $LSRC[$k]) == $SHA[$k] ]] || { say "laptop $LSRC[$k] sha256 differs; stop"; exit 1; }; done
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc, not $SOC; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-perplexity genie-t2t-run nd_litert_runner app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 30; done
# space: everything that still has to be pushed, plus 300 MB for the two NPU caches and outputs (G, 21 Nov 22:00: 650 MB free
# on the SM8750 against ~800 MB to push; the old "> 300 MB" check would have stopped mid-push)
need=300; for k in ${(k)SHA}; do [[ $(bsha $BD/$k) == $SHA[$k] ]] || need=$(( need + $(stat -f %z $LSRC[$k]) / 1048576 + 1 )); done
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt "$need" ] || { say "board free ${free} MB < ${need} MB needed (pushes + 300); stop before any push"; exit 1; }
adb shell mkdir -p $BD/qnn250 $BD/jni $BD/dispatch $BD/out $BD/cache1 $BD/cache2 < /dev/null
for k in ${(k)SHA}; do
  if [[ $(bsha $BD/$k) != $SHA[$k] ]]; then
    adb push $LSRC[$k] $BD/$k < /dev/null > /dev/null; [[ $(bsha $BD/$k) == $SHA[$k] ]] || { say "$k sha256 differs after push; stop"; exit 1; }; say "pushed $k"
  fi
done
adb shell "[ -e $BD/qnn250/libLiteRtDispatch_Qualcomm.so ] || ln -s $BD/dispatch/libLiteRtDispatch_Qualcomm.so $BD/qnn250/libLiteRtDispatch_Qualcomm.so" < /dev/null
say "board files equal the registered sha256s (free ${free} MB)"
# stage the three tiers (VERY_HARD's second process gets the list rotated by 10 prompts)
stage() {   # tier requests reps [rotate]
  local d=$OUT/stage_$1; "${PY[@]}" -m bench.nd_litert calls $2 $d $BD/s117_$1 --reps $3 >> $LOG
  adb shell mkdir -p $BD/s117_$1/prompts < /dev/null; adb push $d/prompts/. $BD/s117_$1/prompts/ < /dev/null > /dev/null
  adb push $d/calls.tsv $BD/s117_$1/calls1.tsv < /dev/null > /dev/null
  if [[ ${4:-} == rotate ]]; then
    .venv/bin/python -c "import json,sys; d=json.load(open(sys.argv[1])); d['requests']=d['requests'][10:]+d['requests'][:10]; json.dump(d,open(sys.argv[2],'w'))" $2 $OUT/rot_$1.json
    "${PY[@]}" -m bench.nd_litert calls $OUT/rot_$1.json $d.rot $BD/s117_$1 --reps $3 >> $LOG
    adb push $d.rot/calls.tsv $BD/s117_$1/calls2.tsv < /dev/null > /dev/null
  fi; }
stage LITE reports/data/nd_litert_gsm20.json 15; stage MEDIUM reports/data/nd_s117_medium.json 30; stage VERY_HARD reports/data/nd_s117_hard.json 30 rotate
# smoke (not counted): the longest VERY_HARD prompt with a 300-piece answer
adb shell "head -1 $BD/s117_VERY_HARD/calls1.tsv > $BD/s117_smoke.tsv; rm -f $BD/out/s117_smoke.jsonl; $RUN $BD/s117_smoke.tsv $BD/out/s117_smoke.jsonl 300 $BD/cache1" < /dev/null > $OUT/smoke.log 2>&1
adb pull $BD/out/s117_smoke.jsonl $OUT/smoke.jsonl < /dev/null > /dev/null 2>&1
if ! grep -q '"status":"ok"' $OUT/smoke.jsonl 2>/dev/null || ! npu_ok $OUT/smoke.log; then say "smoke (longest prompt, 300 pieces) failed or not on the NPU (smoke.log): stop before any counted call"; exit 1; fi
say "smoke ok on the NPU: $(grep -o '"latency_ms":[0-9.]*' $OUT/smoke.jsonl)"
last=$(( $(date +%s) - 600 ))
for spec in "LITE 60 cool 1" "MEDIUM 150 cool 1" "VERY_HARD 300 hot 2"; do
  read -r T PIECES MODE NP <<< "$spec"
  [ -s $OUT/$T.done ] && { say "$T done before, skipped"; continue; }
  [[ $MODE == cool ]] && cool $last
  "${PY[@]}" -m bench.board temp > $OUT/$T.before.json 2>/dev/null
  say "$T start ($NP process(es), $PIECES-piece answers, $MODE) cpu_max_c=$(temp)"
  templog $T $([[ $T == VERY_HARD ]] && echo watch || echo log) & tl=$!
  pids=()
  for i in $(seq 1 $NP); do
    adb shell "rm -f $BD/out/s117_${T}_$i.jsonl; $RUN $BD/s117_$T/calls$i.tsv $BD/out/s117_${T}_$i.jsonl $PIECES $BD/cache$i" < /dev/null > $OUT/${T}_$i.runner.log 2>&1 &
    pids+=($!); sleep 5
  done
  wait $pids; kill $tl 2>/dev/null; wait $tl 2>/dev/null
  last=$(date +%s)
  "${PY[@]}" -m bench.board temp > $OUT/$T.after.json 2>/dev/null
  for i in $(seq 1 $NP); do
    adb pull $BD/out/s117_${T}_$i.jsonl $OUT/${T}_$i.jsonl < /dev/null > /dev/null 2>&1
    npu_ok $OUT/${T}_$i.runner.log || say "$T process $i: WARNING runner log does not show NPU use (invalid$([[ $i == 2 ]] && echo '; second NPU process refused?'))"
    say "$T process $i end: rows $(wc -l < $OUT/${T}_$i.jsonl 2>/dev/null | tr -d ' ')"
  done
  echo done > $OUT/$T.done
  say "$T end cpu_max_c=$(temp); hottest logged $(sort -k3 -n $OUT/$T.temps.txt 2>/dev/null | tail -1 | awk '{print $3}') C"
done
"${PY[@]}" -m bench.nd_litert_s117 read LITE=$OUT/LITE_1.jsonl MEDIUM=$OUT/MEDIUM_1.jsonl VERY_HARD=$OUT/VERY_HARD_1.jsonl,$OUT/VERY_HARD_2.jsonl \
  --calls LITE=300,MEDIUM=600,VERY_HARD=600 > $OUT/result.json 2>&1
say "M9-S117 done ($CHIP): $(.venv/bin/python -c "import json; d=json.load(open('$OUT/result.json')); print(d['study'], {t: v['reading'] for t, v in d['tiers'].items()})")"

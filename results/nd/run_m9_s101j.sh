#!/bin/zsh
# Amendment M9-S101 + note 1 (Java runner): LiteRT-LM on the SM8650 NPU (Gemma 3 1B sm8650 model, QNN 2.34.0, Google Maven
# dispatch 2.3.2), runner NdLiteRtNpu (litertlm-android 0.17.1 via app_process), 20 GSM8K questions x 15 reps = 300 calls
# per arm, arms N_a and N_b, a smoke call first (not counted). Uses the files already on the board, each checked by sha256
# against the laptop and the registered values. Deletes nothing except its own smoke/arm output files before rewriting them.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s101j.sh > results/nd/m9_s101j.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592; COOL_C=35.1
OUT=results/nd/m9_litert_npu_java_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
REQ=reports/data/nd_litert_gsm20.json; REQ_SHA=12144d6b554a715308e392c2496eb85ea778b9a66ce17eec67f6dcbe37863f8d
LD=$HOME/nd-litert-npu; BD=/data/local/tmp/llm/nd_litert_npu; BM=$BD/model.litertlm
WAIT_FOR=${WAIT_FOR:-"run_m9_s116.sh|litert_smoke2.sh"}   # both ended 21:19
typeset -A SHA   # board path -> registered sha256 (laptop source in LSRC)
SHA=(runner.jar cf23e870202200a352ade3a2c53258e93a800ad300df0ca530980f328b2bd678
     jni/liblitertlm_jni.so 44f900f3ea6c5224f3395c1548dfa7e825f4412ba3833f994c5c306831a57086
     model.litertlm 85d2ea5199802f913818d53897b3a304bcf983abb993393e6b1749fbdb005552
     qnn250/libQnnHtp.so 30e2981965e687d71626c91397867da81247c639e598f49fa5d139cbb21255d0
     qnn250/libQnnHtpPrepare.so 9290ee987dbc8f6924574dd23fff1f109f2f153889035af7b34e41acfdd7e0b8
     qnn250/libQnnHtpV75Skel.so 3e9774b74769915b4f54364f8fc25887b3439561a970dca57c9f4dc9612b38af
     qnn250/libQnnHtpV75Stub.so eca06fdf5bba9d9a291eae6d53ca46c7432e57be6c8e0565a628f2acc353b0a1
     qnn250/libQnnSystem.so ca9e5429c77380e1c3f5a401f00288915ec2f6cc478979bafd57c665391d432f
     dispatch/libLiteRtDispatch_Qualcomm.so 22e2d581555617c4a4dabc46ed74833829816e9cd13a0eea27dd4d2178049751)
typeset -A LSRC
LSRC=(runner.jar $LD/jrunner/runner.jar jni/liblitertlm_jni.so $LD/jrunner/lib/liblitertlm_jni.so
      model.litertlm $LD/Gemma3-1B-IT_q4_ekv1280_sm8650.litertlm dispatch/libLiteRtDispatch_Qualcomm.so $LD/dispatch/libLiteRtDispatch_Qualcomm.so)
for f in libQnnHtp.so libQnnHtpPrepare.so libQnnHtpV75Skel.so libQnnHtpV75Stub.so libQnnSystem.so; do LSRC[qnn250/$f]=$LD/qnn250/$f; done   # note 2: QNN 2.50
# the dispatch API loads libQnnSystem.so from its own folder: dispatch lib linked into qnn250/, runner given qnn250/ (smokes 18:21, 21:19)
RUN="cd $BD && LD_LIBRARY_PATH=$BD/qnn250:$BD/jni ADSP_LIBRARY_PATH=$BD/qnn250 CLASSPATH=$BD/runner.jar app_process -Djava.library.path=$BD/jni /system/bin NdLiteRtNpu $BM $BD/qnn250"
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
bsha() { adb shell sha256sum $1 < /dev/null 2>/dev/null | awk '{print $1}'; }
lsha() { shasum -a 256 $1 | cut -d' ' -f1; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
say "M9-S101 (Java runner, note 1) driver start; waiting for: $WAIT_FOR"
grep -q '^\*\*M9-S101 note 3' reports/nd/m9_cause_prereg.md || { say "M9-S101 note 3 not in the pre-registration; stop"; exit 1; }
[[ $(lsha $REQ) == $REQ_SHA ]] || { say "prompt file differs from the registered one; stop"; exit 1; }
for f in ${(k)SHA}; do [[ $(lsha $LSRC[$f]) == $SHA[$f] ]] || { say "laptop $f sha256 differs; stop"; exit 1; }; done
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-perplexity genie-t2t-run nd_litert_runner app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 30; done
for f in ${(k)SHA}; do
  if [[ $(bsha $BD/$f) != $SHA[$f] ]]; then
    adb push $LSRC[$f] $BD/$f < /dev/null > /dev/null; [[ $(bsha $BD/$f) == $SHA[$f] ]] || { say "$f sha256 differs after push; stop"; exit 1; }
    say "pushed $f"
  fi
done
adb shell "[ -e $BD/qnn250/libLiteRtDispatch_Qualcomm.so ] || ln -s $BD/dispatch/libLiteRtDispatch_Qualcomm.so $BD/qnn250/libLiteRtDispatch_Qualcomm.so" < /dev/null
say "board files equal the registered sha256s"
"${PY[@]}" -m bench.nd_litert calls $REQ $OUT/stage $BD --reps 15 | tee -a $LOG
adb shell mkdir -p $BD/prompts_gsm $BD/out < /dev/null
sed "s#$BD/prompts/#$BD/prompts_gsm/#" $OUT/stage/calls.tsv > $OUT/stage/calls_gsm.tsv
adb push $OUT/stage/prompts/. $BD/prompts_gsm/ < /dev/null > /dev/null; adb push $OUT/stage/calls_gsm.tsv $BD/calls_gsm.tsv < /dev/null > /dev/null
# smoke: one call, not counted
adb shell "head -1 $BD/calls_gsm.tsv > $BD/smoke_gsm.tsv; rm -f $BD/out/smoke_gsm.jsonl; $RUN $BD/smoke_gsm.tsv $BD/out/smoke_gsm.jsonl 60 $BD/cache" < /dev/null > $OUT/smoke.log 2>&1
adb pull $BD/out/smoke_gsm.jsonl $OUT/smoke.jsonl < /dev/null > /dev/null 2>&1
# note 3: NPU use is shown positively (registration, HTP loaded, dispatch delegate up, no dispatch / QNN-version failure)
npu_ok() { grep -q 'backend=npu' $1 && grep -q 'NPU accelerator registered\.' $1 && grep -q 'libQnnHtp.so' $1 && grep -q 'Loaded qnn shared library' $1 \
  && grep -q 'DispatchDelegate::Initialize' $1 && ! grep -q -i 'Failed to initialize Dispatch API\|Qnn System library version' $1; }
if ! grep -q '"status":"ok"' $OUT/smoke.jsonl 2>/dev/null || ! npu_ok $OUT/smoke.log; then
  say "npu smoke failed (see smoke.log): stop before any counted call"; exit 1
fi
say "npu smoke ok: $(grep -o '"latency_ms":[0-9.]*' $OUT/smoke.jsonl)"
last=$(( $(date +%s) - 600 ))
for arm in N_a N_b; do
  [ -s $OUT/$arm.score.json ] && { say "arm $arm: already done, skipped"; continue; }
  cool $last
  "${PY[@]}" -m bench.board temp > $OUT/$arm.before.json 2>/dev/null
  say "arm $arm start (npu, Java runner, 300 calls) cpu_max_c=$(temp)"
  adb shell "rm -f $BD/out/$arm.jsonl; $RUN $BD/calls_gsm.tsv $BD/out/$arm.jsonl 60 $BD/cache" < /dev/null > $OUT/$arm.runner.log 2>&1; rc=$?
  last=$(date +%s)
  "${PY[@]}" -m bench.board temp > $OUT/$arm.after.json 2>/dev/null
  adb pull $BD/out/$arm.jsonl $OUT/$arm.jsonl < /dev/null > /dev/null 2>&1
  n=$(wc -l < $OUT/$arm.jsonl 2>/dev/null | tr -d ' ')
  npu_ok $OUT/$arm.runner.log || say "arm $arm: WARNING runner log does not show NPU use (note 3 check; invalid)"
  "${PY[@]}" -m bench.nd_litert score $OUT/$arm.jsonl > $OUT/$arm.score.json 2>&1
  say "arm $arm end rc=$rc rows=$n: $(.venv/bin/python -c "import json; d=json.load(open('$OUT/$arm.score.json')); print({k:d.get(k) for k in ('calls','odd','prompts_varying','prompts_text_varying','failed','median_gen_s')})") cpu_max_c=$(temp)"
done
say "M9-S101 (Java runner) done"

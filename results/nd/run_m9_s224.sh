#!/bin/zsh
# Amendment M9-S224 (S designs, G runs, SM8750; reports/nd/m9_cause_prereg.md): LiteRT with two processes at once, newest stack (A2_new)
# then old stack (A2_old) the same night; M9-S211c's design: blocks of 5, each block of each process starts at <= 50 C, 600 calls per
# process, 300 pieces, cool start >= 10 min and <= 42.0 C, NPU check per block; 105 C watchdog (this board's limit). Adapted from
# run_m9_s211c.sh. Deletes nothing (no rm on the board; the old folder's files are only read, its caches/out get new files).
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s224.sh > results/nd/m9_s224.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40}; SOC=SM8750; COOL_C=42.0; HOLD_C=50.0; STOP_C=105.0
L=$HOME/nd-litert-npu
OUT=results/nd/m9_s224_sm8750; mkdir -p $OUT; LOG=$OUT/run.log
BNEW=/data/local/tmp/llm/nd_litert_npu020; BOLD=/data/local/tmp/llm/nd_litert_npu; BM=$BOLD/model.litertlm
MSHA=1904ceff9591e7a140df3a672c800e8e7bee8337526484b00f69ccef4fa2d60a
typeset -A SHAN SRCN SHAO
SHAN=(runner.jar c4ff01d87d6fd83796a5725622944d0550a636055452663dc32834eb17110d59
      jni/liblitertlm_jni.so ee16845de713efb03785dc621ebd5c6870b3a2c16a902696239f00182e3aa8a0
      jni/libLiteRt.so df7fcd5a55a84c5850c256a7f1bcb3c3cc8ee4de4c40426a4fee0d0ef7101cba
      dispatch/libLiteRtDispatch_Qualcomm.so a5cdbc8da207eae2f9822fe6b19c61a8d26a584dbc71bb7a986b82195887a74e
      qnn252/libQnnHtp.so 10cefeda0429dd2ebe022d1b7e026ca6b04c2e7245c14d292b1ac93bc2a49a4b
      qnn252/libQnnHtpPrepare.so 6197d31a0ae498d88e9ee70e922662c408f5b0c517cf0e475ed70e503e36c239
      qnn252/libQnnSystem.so dfad964db348edb8c2f1b5c663029e8a4b3220fe547742de7429a9c172f8c3fd
      qnn252/libQnnHtpV79Skel.so 3c65767ae10b2638be5e6893f284fd410ae76b0fa53ec617817c2ee3b91261ab qnn252/libQnnHtpV79Stub.so f0190e56f2069ad27f88b7b4d22482942da1258da9f7a54a568cdb4d4e387ae3)
SRCN=(runner.jar device/litert_jrunner/runner020.jar)
for k in ${(k)SHAN}; do [[ $k == runner.jar ]] || SRCN[$k]=$L/v020/stage/$k; done
SHAO=(runner.jar cf23e870202200a352ade3a2c53258e93a800ad300df0ca530980f328b2bd678
      jni/liblitertlm_jni.so 44f900f3ea6c5224f3395c1548dfa7e825f4412ba3833f994c5c306831a57086 dispatch/libLiteRtDispatch_Qualcomm.so 22e2d581555617c4a4dabc46ed74833829816e9cd13a0eea27dd4d2178049751
      qnn250/libQnnHtp.so 30e2981965e687d71626c91397867da81247c639e598f49fa5d139cbb21255d0
      qnn250/libQnnHtpPrepare.so 9290ee987dbc8f6924574dd23fff1f109f2f153889035af7b34e41acfdd7e0b8
      qnn250/libQnnSystem.so ca9e5429c77380e1c3f5a401f00288915ec2f6cc478979bafd57c665391d432f
      qnn250/libQnnHtpV79Skel.so 860c9d2e7c937c9fb8f8f18daa9a79cab6c566066a2d36f235f6c8708fdc75bd
      qnn250/libQnnHtpV79Stub.so d9f5eca67297125c572995526fc97b1c04cf6b8eb14c81eb0cef5115f58aa766)
run_cmd() { if [[ $1 == A2_new ]]; then echo "cd $BNEW && LD_LIBRARY_PATH=$BNEW/qnn252:$BNEW/jni ADSP_LIBRARY_PATH=$BNEW/qnn252 CLASSPATH=$BNEW/runner.jar timeout 3600 app_process -Djava.library.path=$BNEW/jni /system/bin NdLiteRtNpu $BM $BNEW/qnn252";
  else echo "cd $BOLD && LD_LIBRARY_PATH=$BOLD/qnn250:$BOLD/jni ADSP_LIBRARY_PATH=$BOLD/qnn250 CLASSPATH=$BOLD/runner.jar timeout 3600 app_process -Djava.library.path=$BOLD/jni /system/bin NdLiteRtNpu $BM $BOLD/qnn250"; fi; }
bdir() { [[ $1 == A2_new ]] && echo $BNEW || echo $BOLD; }
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
bsha() { adb shell sha256sum $1 < /dev/null 2>/dev/null | awk '{print $1}'; }
lsha() { shasum -a 256 $1 | cut -d' ' -f1; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
npu_ok() { grep -q 'backend=npu' $1 && grep -q 'NPU accelerator registered\.' $1 && grep -q 'libQnnHtp.so' $1 && grep -q 'Loaded qnn shared library' $1 \
  && grep -q 'DispatchDelegate::Initialize' $1 && ! grep -q -i 'Failed to initialize Dispatch API\|Qnn System library version' $1; }
templog() { local c; while true; do c=$(temp); echo "$(date '+%F %T') $c" >> $OUT/$1.temps.txt
    if [[ $c != None ]] && awk "BEGIN{exit !($c >= $STOP_C)}"; then say "WATCHDOG: cpu_max_c $c >= $STOP_C C, stopping the runners"; adb shell pkill -f NdLiteRtNpu < /dev/null; touch $OUT/$1.watchdog; fi
    sleep 30; done; }
say "M9-S224 driver start ($SOC)"
grep -q '^## Amendment M9-S224 ' reports/nd/m9_cause_prereg.md || { say "M9-S224 not in the pre-registration; stop"; exit 1; }
[[ $(lsha reports/data/nd_s117_hard.json) == a543fed8a0476587828312ece272db4caf519a3ca80fa1188680129dd3ee4c8c ]] || { say "prompts differ; stop"; exit 1; }
for k in ${(k)SHAN}; do [[ $(lsha $SRCN[$k]) == $SHAN[$k] ]] || { say "laptop $SRCN[$k] sha256 differs; stop"; exit 1; }; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc, not $SOC; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run geniex-bench app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 30; done
[[ $(bsha $BM) == $MSHA ]] || { say "board model sha256 differs; stop"; exit 1; }
for k in ${(k)SHAO}; do [[ $(bsha $BOLD/$k) == $SHAO[$k] ]] || { say "old stack $k on the board differs; stop"; exit 1; }; done
need=300; for k in ${(k)SHAN}; do [[ $(bsha $BNEW/$k) == $SHAN[$k] ]] || need=$(( need + $(stat -f %z $SRCN[$k]) / 1048576 + 1 )); done
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt "$need" ] || { say "board free ${free} MB < ${need} MB needed (pushes + 300); stop before any push"; exit 1; }
adb shell mkdir -p $BNEW/qnn252 $BNEW/jni $BNEW/dispatch $BNEW/out $BNEW/cache1 $BNEW/cache2 $BOLD/out $BOLD/cache1 $BOLD/cache2 < /dev/null
for k in ${(k)SHAN}; do
  if [[ $(bsha $BNEW/$k) != $SHAN[$k] ]]; then
    adb push $SRCN[$k] $BNEW/$k < /dev/null > /dev/null; [[ $(bsha $BNEW/$k) == $SHAN[$k] ]] || { say "$k sha256 differs after push; stop"; exit 1; }; say "pushed $k"
  fi
done
adb shell "[ -e $BNEW/qnn252/libLiteRtDispatch_Qualcomm.so ] || ln -s $BNEW/dispatch/libLiteRtDispatch_Qualcomm.so $BNEW/qnn252/libLiteRtDispatch_Qualcomm.so" < /dev/null
say "board files equal the registered sha256s (new stack pushed, old stack as on the board)"
stage() {   # $1 = arm
  local d=$OUT/stage_$1 BD=$(bdir $1)
  "${PY[@]}" -m bench.nd_litert calls reports/data/nd_s117_hard.json $d $BD/s224_$1 --reps 30 >> $LOG
  .venv/bin/python -c "import json,sys; d=json.load(open(sys.argv[1])); d['requests']=d['requests'][10:]+d['requests'][:10]; json.dump(d,open(sys.argv[2],'w'))" reports/data/nd_s117_hard.json $d.rot.json
  "${PY[@]}" -m bench.nd_litert calls $d.rot.json $d.rot $BD/s224_$1 --reps 30 >> $LOG
  mkdir -p $d/blocks
  split -l 5 -a 3 $d/calls.tsv $d/blocks/c1_; split -l 5 -a 3 $d.rot/calls.tsv $d/blocks/c2_
  [[ $(ls $d/blocks/c1_* | wc -l | tr -d ' ') == 120 ]] || { say "$1: staging did not give 120 blocks; stop"; exit 1; }
  adb shell mkdir -p $BD/s224_$1/prompts $BD/s224_$1/blocks < /dev/null
  adb push $d/prompts/. $BD/s224_$1/prompts/ < /dev/null > /dev/null; adb push $d/blocks/. $BD/s224_$1/blocks/ < /dev/null > /dev/null; }
smoke() { local BD=$(bdir $1) R="$(run_cmd $1)"
  adb shell "head -1 $BD/s224_$1/blocks/c1_aaa > $BD/s224_smoke.tsv; $R $BD/s224_smoke.tsv $BD/out/s224_smoke_$(date +%s).jsonl 300 $BD/cache1" < /dev/null > $OUT/$1.smoke.log 2>&1
  npu_ok $OUT/$1.smoke.log || { say "$1: smoke not on the NPU ($1.smoke.log): stop before any counted call"; exit 1; }
  say "$1 smoke ok on the NPU"; }
proc() {   # arm process
  local arm=$1 i=$2 b n=0 c BD=$(bdir $1) R="$(run_cmd $1)"
  for b in $(ls $OUT/stage_$arm/blocks | grep "^c${i}_"); do
    [ -e $OUT/$arm.watchdog ] && { say "$arm process $i: watchdog tripped, stop"; return; }
    while true; do c=$(temp); [[ $c != None ]] && awk "BEGIN{exit !($c <= $HOLD_C)}" && break; sleep 15; done
    n=$((n+1)); local of=$BD/out/s224_${arm}_${i}_b$n.jsonl
    adb shell "$R $BD/s224_$arm/blocks/$b $of 300 $BD/cache$i" < /dev/null > $OUT/${arm}_${i}_b$n.runner.log 2>&1
    adb pull $of $OUT/${arm}_${i}_b$n.jsonl < /dev/null > /dev/null 2>&1
    cat $OUT/${arm}_${i}_b$n.jsonl >> $OUT/${arm}_$i.jsonl 2>/dev/null
    npu_ok $OUT/${arm}_${i}_b$n.runner.log || say "$arm process $i block $n: WARNING runner log does not show NPU use"
  done; }
last=$(( $(date +%s) - 600 ))
for ARM in A2_new A2_old; do
  [ -s $OUT/$ARM.done ] && { say "$ARM done before, skipped"; continue; }
  [ -e $OUT/$ARM.watchdog ] && { say "$ARM stopped by the watchdog before, not rerun"; continue; }
  [ -d $OUT/stage_$ARM/blocks ] || stage $ARM
  cool $last; smoke $ARM; last=$(date +%s); cool $last
  say "$ARM start (2 processes) cpu_max_c=$(temp)"
  templog $ARM & tl=$!
  pids=(); for i in 1 2; do proc $ARM $i & pids+=($!); sleep 5; done
  wait $pids; kill $tl 2>/dev/null; wait $tl 2>/dev/null
  last=$(date +%s); echo done > $OUT/$ARM.done
  say "$ARM end: rows $(for i in 1 2; do wc -l < $OUT/${ARM}_$i.jsonl 2>/dev/null | tr -d ' '; done | tr '\n' ' ')cpu_max_c=$(temp); hottest $(grep -v None $OUT/$ARM.temps.txt 2>/dev/null | sort -k3 -n | tail -1 | awk '{print $3}') C"
done
"${PY[@]}" -m bench.nd_litert_s117 read A2_new=$OUT/A2_new_1.jsonl,$OUT/A2_new_2.jsonl A2_old=$OUT/A2_old_1.jsonl,$OUT/A2_old_2.jsonl > $OUT/validity.json 2>&1
say "M9-S224 done: $(tr -d '\n' < $OUT/validity.json | cut -c1-900)"

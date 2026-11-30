#!/bin/zsh
# Amendment M9-S211c (A2 with a 50 C start gate per block, both processes; reports/nd/m9_cause_prereg.md), SM8650: M9-S119's A1 (one process) and A2 (two processes at once) on the
# NEWEST LiteRT stack: litertlm-android 0.20.0 (JNI + its libLiteRt.so from litert 2.4.0), libLiteRtDispatch_Qualcomm 2.4.1,
# qnn-runtime 2.52.0; runner = the same NdLiteRtNpu.java source compiled for 0.20.0 (javac 25 --release 21, D8 9.5.34).
# Same model file (85d2ea51...), prompts (nd_s117_hard.json), blocks (30 x 20 calls per process, one runner per block),
# 300-piece answers, cool starts (>= 10 min idle, cpu <= 35.1 C), 95 C watchdog, NPU check on every block log.
# Board folder /data/local/tmp/llm/nd_litert_npu020 (new; the old nd_litert_npu is not touched). Deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s211.sh > results/nd/m9_s211_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
LD=${ND_LITERT020:-$HOME/nd-litert-npu/v020/stage}; export ANDROID_SERIAL=ab8f6592; SOC=SM8650; COOL_C=35.1
HOLD_C=50.0     # DESIGN (M9-S211c, as M9-S119 A3): each block of each process starts only at cpu_max_c <= 50 C (range 45-55)
typeset -A SHA LSRC
SHA=(runner.jar c4ff01d87d6fd83796a5725622944d0550a636055452663dc32834eb17110d59
     jni/liblitertlm_jni.so ee16845de713efb03785dc621ebd5c6870b3a2c16a902696239f00182e3aa8a0
     jni/libLiteRt.so df7fcd5a55a84c5850c256a7f1bcb3c3cc8ee4de4c40426a4fee0d0ef7101cba
     dispatch/libLiteRtDispatch_Qualcomm.so a5cdbc8da207eae2f9822fe6b19c61a8d26a584dbc71bb7a986b82195887a74e
     qnn252/libQnnHtp.so 10cefeda0429dd2ebe022d1b7e026ca6b04c2e7245c14d292b1ac93bc2a49a4b
     qnn252/libQnnHtpPrepare.so 6197d31a0ae498d88e9ee70e922662c408f5b0c517cf0e475ed70e503e36c239
     qnn252/libQnnSystem.so dfad964db348edb8c2f1b5c663029e8a4b3220fe547742de7429a9c172f8c3fd
     qnn252/libQnnHtpV75Skel.so f6f6d9c0130ad13a47ea6693143baa62569bbaa35e0f7b5c5365782046d76d70
     qnn252/libQnnHtpV75Stub.so ed5584de3c74901a74aca989aeab4081a67e22f9fb6cfcc34a56e8efb4441a5e)
for k in ${(k)SHA}; do LSRC[$k]=$LD/$k; done
OUT=results/nd/m9_s211c_sm8650; mkdir -p $OUT; LOG=$OUT/run.log
BD=/data/local/tmp/llm/nd_litert_npu020; BM=/data/local/tmp/llm/nd_litert_npu/model.litertlm; MSHA=85d2ea5199802f913818d53897b3a304bcf983abb993393e6b1749fbdb005552
RUN="cd $BD && LD_LIBRARY_PATH=$BD/qnn252:$BD/jni ADSP_LIBRARY_PATH=$BD/qnn252 CLASSPATH=$BD/runner.jar timeout 3600 app_process -Djava.library.path=$BD/jni /system/bin NdLiteRtNpu $BM $BD/qnn252"
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
bsha() { adb shell sha256sum $1 < /dev/null 2>/dev/null | awk '{print $1}'; }
lsha() { shasum -a 256 $1 | cut -d' ' -f1; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
npu_ok() { grep -q 'backend=npu' $1 && grep -q 'NPU accelerator registered\.' $1 && grep -q 'libQnnHtp.so' $1 && grep -q 'Loaded qnn shared library' $1 \
  && grep -q 'DispatchDelegate::Initialize' $1 && ! grep -q -i 'Failed to initialize Dispatch API\|Qnn System library version' $1; }
templog() { while true; do c=$(temp); echo "$(date '+%F %T') $c" >> $OUT/$1.temps.txt
    if [[ $c != None ]] && awk "BEGIN{exit !($c >= 95.0)}"; then say "WATCHDOG: cpu_max_c $c >= 95 C, stopping the runners"; adb shell pkill -f NdLiteRtNpu < /dev/null; touch $OUT/$1.watchdog; fi
    sleep 30; done; }
say "M9-S211c driver start ($SOC)"
grep -q '^## Amendment M9-S211c ' reports/nd/m9_cause_prereg.md || { say "M9-S211c not in the pre-registration; stop"; exit 1; }
[[ $(lsha reports/data/nd_s117_hard.json) == a543fed8a0476587828312ece272db4caf519a3ca80fa1188680129dd3ee4c8c ]] || { say "prompts differ; stop"; exit 1; }
for k in ${(k)SHA}; do [[ $(lsha $LSRC[$k]) == $SHA[$k] ]] || { say "laptop $LSRC[$k] sha256 differs; stop"; exit 1; }; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc, not $SOC; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-perplexity genie-t2t-run app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 30; done
[[ $(bsha $BM) == $MSHA ]] || { say "board model sha256 differs; stop"; exit 1; }
adb shell mkdir -p $BD/qnn252 $BD/jni $BD/dispatch $BD/out $BD/cache1 $BD/cache2 < /dev/null
for k in ${(k)SHA}; do
  if [[ $(bsha $BD/$k) != $SHA[$k] ]]; then
    adb push $LSRC[$k] $BD/$k < /dev/null > /dev/null; [[ $(bsha $BD/$k) == $SHA[$k] ]] || { say "$k sha256 differs after push; stop"; exit 1; }; say "pushed $k"
  fi
done
adb shell "[ -e $BD/qnn252/libLiteRtDispatch_Qualcomm.so ] || ln -s $BD/dispatch/libLiteRtDispatch_Qualcomm.so $BD/qnn252/libLiteRtDispatch_Qualcomm.so" < /dev/null
say "board files equal the registered sha256s"
stage() {
  local d=$OUT/stage_$1
  "${PY[@]}" -m bench.nd_litert calls $2 $d $BD/s211c_$1 --reps 30 >> $LOG
  .venv/bin/python -c "import json,sys; d=json.load(open(sys.argv[1])); d['requests']=d['requests'][10:]+d['requests'][:10]; json.dump(d,open(sys.argv[2],'w'))" $2 $d.rot.json
  "${PY[@]}" -m bench.nd_litert calls $d.rot.json $d.rot $BD/s211c_$1 --reps 30 >> $LOG
  mkdir -p $d/blocks
  split -l 5 -a 3 $d/calls.tsv $d/blocks/c1_; split -l 5 -a 3 $d.rot/calls.tsv $d/blocks/c2_   # S211c: blocks of 5
  [[ $(ls $d/blocks/c1_* | wc -l | tr -d ' ') == 120 ]] || { say "$1: staging did not give 120 blocks; stop"; exit 1; }
  adb shell mkdir -p $BD/s211c_$1/prompts $BD/s211c_$1/blocks < /dev/null
  adb push $d/prompts/. $BD/s211c_$1/prompts/ < /dev/null > /dev/null; adb push $d/blocks/. $BD/s211c_$1/blocks/ < /dev/null > /dev/null; }
[ -d $OUT/stage_VH/blocks ] || stage VH reports/data/nd_s117_hard.json
adb shell "head -1 $BD/s211c_VH/blocks/c1_aaa > $BD/s211_smoke.tsv; $RUN $BD/s211_smoke.tsv $BD/out/s211_smoke_$(date +%s).jsonl 300 $BD/cache1" < /dev/null > $OUT/smoke.log 2>&1
npu_ok $OUT/smoke.log || { say "smoke not on the NPU (smoke.log): stop before any counted call"; exit 1; }
say "smoke ok on the NPU"
proc() {
  local arm=$1 i=$2 b n=0 c
  for b in $(ls $OUT/stage_VH/blocks | grep "^c${i}_"); do
    [ -e $OUT/$arm.watchdog ] && { say "$arm process $i: watchdog tripped, stop"; return; }
    while true; do c=$(temp); [[ $c != None ]] && awk "BEGIN{exit !($c <= $HOLD_C)}" && break; sleep 15; done   # S211c: block starts only at <= HOLD_C
    n=$((n+1)); local of=$BD/out/s211c_${arm}_${i}_b$n.jsonl
    adb shell "$RUN $BD/s211c_VH/blocks/$b $of 300 $BD/cache$i" < /dev/null > $OUT/${arm}_${i}_b$n.runner.log 2>&1
    adb pull $of $OUT/${arm}_${i}_b$n.jsonl < /dev/null > /dev/null 2>&1
    cat $OUT/${arm}_${i}_b$n.jsonl >> $OUT/${arm}_$i.jsonl 2>/dev/null
    npu_ok $OUT/${arm}_${i}_b$n.runner.log || say "$arm process $i block $n: WARNING runner log does not show NPU use"
  done; }
last=$(( $(date +%s) - 600 ))
for spec in "A2 2"; do
  read -r ARM NP <<< "$spec"
  [ -s $OUT/$ARM.done ] && { say "$ARM done before, skipped"; continue; }
  cool $last
  say "$ARM start ($NP process(es)) cpu_max_c=$(temp)"
  templog $ARM & tl=$!
  pids=(); for i in $(seq 1 $NP); do proc $ARM $i & pids+=($!); sleep 5; done
  wait $pids; kill $tl 2>/dev/null; wait $tl 2>/dev/null
  last=$(date +%s); echo done > $OUT/$ARM.done
  say "$ARM end: rows $(for i in $(seq 1 $NP); do wc -l < $OUT/${ARM}_$i.jsonl 2>/dev/null | tr -d ' '; done | tr '\n' ' ')cpu_max_c=$(temp); hottest $(sort -k3 -n $OUT/$ARM.temps.txt 2>/dev/null | tail -1 | awk '{print $3}') C"
done
"${PY[@]}" -m bench.nd_litert_s117 read A2=$OUT/A2_1.jsonl,$OUT/A2_2.jsonl > $OUT/validity.json 2>&1
say "M9-S211c done: A2 $(.venv/bin/python -c "import json; d=json.load(open('$OUT/validity.json'))['tiers']; print(d['A2']['reading'], [ (f['calls'], f['odd'], f['prompts_varying']) for f in d['A2']['files']])")"

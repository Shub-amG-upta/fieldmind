#!/bin/zsh
# Amendments M9-27 (F4 relock), M9-28 (W100 on master), M9-29 (W100 with Qwen3) on the SM8750, after M9-25.
# Deletes our finished build folders pin-syncht, pin-sreadback, pin-spoll (standing OK) to make room; pushes F4 and
# master+W (lib + bin/llama-server; sha256 and --version checked); 12 arms.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_27_29_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REQ=reports/data/nd_m9_first20.json; LLAMA=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; QWEN=Qwen3-1.7B-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3
typeset -A SRC=(srelock pin-srelock mswait master-swait) C=(srelock 5d0ba8451 mswait 8ddbfd97e)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-15 14:00:00' +%s)
say "M9-27..29 driver start; waiting for the builds and M9-25"
for b in srelock mswait; do until [ -s ~/nd-m3-build/${SRC[$b]}/MANIFEST.sha256 ] && [ -e ~/nd-m3-build/${SRC[$b]}/pkg/llama.cpp/lib/libggml-htp-v79.so ]; do sleep 30; done; done
while pgrep -f "results/nd/run_m9_25.sh" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
for d in pin-syncht pin-sreadback pin-spoll; do adb shell "[ -d $B/$d ] && rm -r $B/$d" < /dev/null && say "deleted $B/$d (finished build; standing OK)"; done
for b in srelock mswait; do
  L=~/nd-m3-build/${SRC[$b]}/pkg/llama.cpp; P=$B/pin-$b
  free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
  need=$(du -sk $L/lib $L/bin/llama-server | awk '{s+=$1} END {print int(s/1024)+50}')
  say "board free ${free} MB, need about ${need} MB for $b"; [ "$free" -gt "$need" ] || { say "not enough space; stop"; exit 1; }
  adb shell mkdir -p $P/bin < /dev/null
  adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
  bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
  ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
  [[ "$bs" == "$ls_" ]] || { say "$b push: sha256 mismatch; stop"; exit 1; }
  ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
  say "$b pushed: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256; $ver"
  [[ $ver == "commit ${C[$b]}" ]] || { say "$b version check failed; stop"; exit 1; }
done
mv=$(adb shell "LD_LIBRARY_PATH=$B/master-adde94c/lib ADSP_LIBRARY_PATH=$B/master-adde94c/lib $B/master-adde94c/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $mv == "commit adde94c11" ]] || { say "master control package is '$mv'; stop"; exit 1; }
last=$(date +%s)
#        arm   model  build      pkg
ARMS=(R_a  $LLAMA 5d0ba8451 $B/pin-srelock   B0_a $LLAMA 99b95488c -   R_b  $LLAMA 5d0ba8451 $B/pin-srelock   B0_b $LLAMA 99b95488c -
      MW_a $LLAMA 8ddbfd97e $B/pin-mswait    M0_a $LLAMA adde94c11 $B/master-adde94c   MW_b $LLAMA 8ddbfd97e $B/pin-mswait   M0_b $LLAMA adde94c11 $B/master-adde94c
      QW_a $QWEN  f7a381369 $B/pin-swait     Q0_a $QWEN  99b95488c -   QW_b $QWEN f7a381369 $B/pin-swait     Q0_b $QWEN  99b95488c -)
for arm model build pkg in $ARMS; do
  [[ $pkg == - ]] && pkg=""
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  print "probs $REQ $model npu $arm $OUT/$arm.jsonl $build $pkg" > $OUT/$arm.jobs
  say "arm $arm model ${model%%-*} build $build pkg '${pkg:-pinned}'"
  DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*" $OUT/$arm.lane.log | head -1); bh=$(grep -m1 -o "build [0-9]* ([0-9a-f]*)" $OUT/$arm.lane.log)
  s=$(env -u PYTHONPATH .venv/bin/python -c "
import json,sys,statistics; sys.path.insert(0,'.')
from bench.nd_probs import analyse
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
print(list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'], sum(r['status']!='ok' for r in rows), round(statistics.median(r['latency_ms'] for r in rows if r['status']=='ok')/1000,2))")
  say "$arm done: $hw; $bh; primary share, failed, median s: $s"
done
say "M9-27..29 done"

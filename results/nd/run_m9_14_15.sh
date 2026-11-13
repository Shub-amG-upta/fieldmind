#!/bin/zsh
# Amendments M9-14 (current llama.cpp master on the SM8750) and M9-15 (Qwen3 thread sweep, SM8750, pinned build).
# Waits for M9-8 pass B and M9-9 to end, pushes the master build (every file checked by sha256), then runs both.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
REQ=reports/data/nd_m9_first20.json; LLAMA=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; QWEN=Qwen3-1.7B-Q4_0-pure-embq8.gguf
BUILD=adde94c11; PKG=/data/local/tmp/llm/nd_m3/master-adde94c; LPKG=~/nd-m3-build/master-adde94c/pkg/llama.cpp
M14=results/nd/m9_master_sm8750; M15=results/nd/m9_threads_qwen3_sm8750; mkdir -p $M14 $M15
say() { echo "$(date '+%F %T') $*" | tee -a $1; }
say $M14/m9.log "M9-14/15 driver start; waiting for M9-8 pass B and M9-9 to end"
while pgrep -f "run_m9_8_resume.sh|run_m9_9.sh|run_sm8750_when_connected.sh" > /dev/null; do sleep 60; done
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say $M14/m9.log "SM8750 not connected; stop"; exit 1; }

# push the master build and check every file
adb shell mkdir -p /data/local/tmp/llm/nd_m3 < /dev/null
adb push $LPKG $PKG < /dev/null | tail -1 | tee -a $M14/m9.log
b=$(adb shell "cd $PKG && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
l=$(cd $LPKG && find . -type f | sort | xargs shasum -a 256 | tr -s ' ')
[[ "$b" == "$l" ]] || { say $M14/m9.log "master push: sha256 mismatch; stop"; exit 1; }
ver=$(adb shell "LD_LIBRARY_PATH=$PKG/lib ADSP_LIBRARY_PATH=$PKG/lib $PKG/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
say $M14/m9.log "master pushed: $(echo "$l" | wc -l | tr -d ' ') files equal by sha256; $ver"
[[ $ver == "commit $BUILD" ]] || { say $M14/m9.log "master version check failed; stop"; exit 1; }

run_arm() {  # out_dir log name env model build pkg session
  local OUT=$1 name=$2 envs=$3 model=$4 build=$5 pkg=$6 sess=$7 LOG=$1/m9.log
  [ -s $OUT/$name.analysis.json ] && { say $LOG "arm $name: already done, skipped (resume)"; return 0; }
  if [ $(date +%s) -ge $DEADLINE ]; then say $LOG "deadline reached: $name not run"; return 1; fi
  print "probs $REQ $model npu $sess $OUT/$name.jsonl $build $pkg" > $OUT/$name.jobs
  say $LOG "arm $name env='$envs'"
  ND_LANE_ENV="$envs" DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$name.jobs $LOG
  local rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say $LOG "arm $name: queue rc=$rc; stop"; exit 1; }
  if [ -s $OUT/$name.jsonl ]; then
    env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$name.jsonl > $OUT/$name.analysis.json 2>&1
    hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*" $OUT/$name.lane.log | head -1)
    s=$(.venv/bin/python -c "import json; print(list(json.load(open('$OUT/$name.analysis.json')).values())[0]['jitter']['share_bit_identical'])")
    say $LOG "$name done: $hw; bit-identical share $s"
  fi
  return 0
}
last=$(date +%s)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-14 12:00:00' +%s)
for arm in A:D A:1 A:6 A:3 B:3 B:6 B:1 B:D; do
  p=${arm%%:*}; n=${arm#*:}; envs=""; [[ $n != D ]] && envs="GGML_HEXAGON_NHVX=$n"
  run_arm $M14 M${p}_nhvx${n} "$envs" $LLAMA $BUILD $PKG M${p}${n} || break
done
say $M14/m9.log "M9-14 done"
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-14 18:00:00' +%s)
for arm in A4 A1 A6 A3 A5 A2 B2 B5 B3 B6 B1 B4; do
  p=${arm[1]}; n=${arm[2]}
  run_arm $M15 T${p}${n}_nhvx${n} "GGML_HEXAGON_NHVX=$n" $QWEN 99b95488c "" T${p}${n} || break
done
env -u PYTHONPATH .venv/bin/python results/nd/m9_threads_sm8750/analysis.py --nmax 6 $M15 | tee -a $M15/m9.log
say $M15/m9.log "M9-15 done"

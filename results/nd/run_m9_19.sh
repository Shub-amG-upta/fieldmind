#!/bin/zsh
# Amendment M9-19: hash test on the SM8750. Waits for the probe build and for M9-17, pushes bin/llama-server and lib/
# (sha256 and --version checked), runs a 3-call setup check (H0, not read), then arms H6 and H1.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_hash_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REQ=reports/data/nd_m9_first3.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
C=b46361cd6; L=~/nd-m3-build/pin-ndhash/pkg/llama.cpp; P=/data/local/tmp/llm/nd_m3/pin-ndhash
PROBE="GGML_HEXAGON_PROFILE=3 GGML_HEXAGON_OPTRACE=16384"
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-14 23:00:00' +%s)
say "M9-19 driver start; waiting for the probe build and M9-17"
until [ -s ~/nd-m3-build/pin-ndhash/MANIFEST.sha256 ] && [ -e $L/lib/libggml-htp-v79.so ]; do sleep 30; done
while pgrep -f "results/nd/run_m9_17.sh" > /dev/null; do sleep 30; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
need=$(du -sk $L/lib $L/bin/llama-server | awk '{s+=$1} END {print int(s/1024)+50}')
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
say "board free ${free} MB, need about ${need} MB"
[ "$free" -gt "$need" ] || { say "not enough board space; stop (nothing deleted)"; exit 1; }
adb shell mkdir -p $P/bin < /dev/null
adb push $L/lib $P/ < /dev/null | tail -1 | tee -a $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 | tee -a $LOG
b=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
l=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
[[ "$b" == "$l" ]] || { say "probe push: sha256 mismatch; stop"; exit 1; }
ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
say "probe pushed: $(echo "$l" | wc -l | tr -d ' ') files equal by sha256; $ver"
[[ $ver == "commit $C" ]] || { say "probe version check failed; stop"; exit 1; }
last=$(date +%s)
for arm in H0 H6 H1; do
  [ -s $OUT/$arm.jsonl ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  case $arm in H0) env="$PROBE"; reps=1;; H6) env="$PROBE"; reps=5;; H1) env="$PROBE GGML_HEXAGON_NHVX=1"; reps=5;; esac
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $C $P" > $OUT/$arm.jobs
  say "arm $arm env '$env' reps $reps"
  ND_LANE_ENV="$env" REPS=$reps DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  adb pull /data/local/tmp/llm/logs/lane_npu.log $OUT/$arm.lane.log < /dev/null | tail -1
  n=$(grep -c "trace-evt UNKNOWN" $OUT/$arm.lane.log); hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*\|hvx [0-9]*, hmx [0-9]*" $OUT/$arm.lane.log | head -1)
  say "arm $arm: queue rc=$rc, hash events $n, $hw, log $(du -h $OUT/$arm.lane.log | cut -f1)"
  [ $rc -eq 0 ] || { say "arm $arm: queue failed; stop"; exit 1; }
  if [[ $arm == H0 ]]; then
    [ "$n" -gt 0 ] || { say "H0: no hash events in the log; stop"; exit 1; }
    grep -c '"status": "ok"' $OUT/H0.jsonl | read ok; say "H0 setup check: $ok of 3 calls ok"
    [ "$ok" -ge 2 ] || { say "H0: calls failing (timeouts?); stop"; exit 1; }
  fi
done
env -u PYTHONPATH .venv/bin/python $OUT/analysis.py $OUT/H6 $OUT/H1 > $OUT/result.json 2>&1
say "M9-19 done: $(.venv/bin/python -c "import json; print(json.load(open('$OUT/result.json')).get('verdict'))" 2>&1)"

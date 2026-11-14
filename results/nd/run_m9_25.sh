#!/bin/zsh
# Amendment M9-25: garbage at scale on the SM8750, Shubham's FaultExplainer runner (fieldmind-bc), arms B0, W, then P only
# if M9-24 read 1. One fresh lane per arm; cooling as nd_queue. Never deletes anything.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
OUT=results/nd/m9_garbage_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
BC=~/projects/fieldmind-bc; REQ=$BC/reports/data/ext_faultexplainer_requests.json
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; B=/data/local/tmp/llm/nd_m3
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= 36.0)}" && break; sleep 30; done; say "cooled to $c C"; }
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-15 08:00:00' +%s)
say "M9-25 driver start; waiting for M9-24"
while pgrep -f "results/nd/run_m9_24.sh" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
w0=$(date +%s); until [ -s results/nd/m9_poll_sm8750/result.json ] || [ $(( $(date +%s) - w0 )) -ge 3600 ]; do sleep 30; done   # written by G when M9-24 is read
reading=$(grep -o '"reading": "[^"]*"' results/nd/m9_poll_sm8750/result.json 2>/dev/null | head -1)
arms=(B0 W); [[ $reading == *"poll fixes it"* ]] && arms+=(P)
say "M9-24 reading: '${reading:-none}'; arms: $arms"
last=$(( $(date +%s) - 600 ))
for arm in $arms; do
  [ -s $OUT/$arm.jsonl ] && [ $(wc -l < $OUT/$arm.jsonl) -ge 108 ] && { say "arm $arm done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  case $arm in B0) pkg=""; build=99b95488c;; W) pkg=$B/pin-swait; build=f7a381369;; P) pkg=$B/pin-spoll; build=1897ac77c;; esac
  if [[ -n $pkg ]]; then
    ver=$(adb shell "LD_LIBRARY_PATH=$pkg/lib ADSP_LIBRARY_PATH=$pkg/lib $pkg/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
    [[ $ver == "commit $build" ]] || { say "arm $arm: package $pkg is '$ver', not $build; stop"; exit 1; }
  fi
  cool $last
  "${PY[@]}" -m bench.board temp > $OUT/$arm.before.json
  "${PY[@]}" -m bench.board start npu $MODEL ${pkg:-} > $OUT/$arm.start.txt 2>&1 || { say "start failed $arm"; exit 1; }
  say "arm $arm build $build: run"
  (cd $BC && env -u PYTHONPATH .venv/bin/python bench/ext_faultexplainer.py run $REQ --url http://localhost:8080 --model $MODEL --label m9_25_$arm --out ~/projects/fieldmind/$OUT/$arm.jsonl) > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
  "${PY[@]}" -m bench.board temp > $OUT/$arm.after.json
  adb pull /data/local/tmp/llm/logs/lane_npu.log $OUT/$arm.lane.log < /dev/null > /dev/null
  "${PY[@]}" -m bench.board stop > /dev/null; last=$(date +%s)
  h=$(cd $BC && env -u PYTHONPATH .venv/bin/python bench/ext_faultexplainer.py health ~/projects/fieldmind/$OUT/$arm.jsonl 2>&1 | tr -d '\n' | tr -s ' ' | cut -c1-300)
  bh=$(grep -m1 -o "build [0-9]* ([0-9a-f]*)" $OUT/$arm.lane.log); hw=$(grep -m1 -o "hvx [0-9]*, hmx [0-9]*" $OUT/$arm.lane.log)
  say "arm $arm done rc=$rc rows=$(wc -l < $OUT/$arm.jsonl); $bh; $hw; health: $h"
done
say "M9-25 done"

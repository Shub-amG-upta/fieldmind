#!/bin/zsh
# Amendment M9-S38b (reports/nd/m9_cause_prereg.md): the M9-S38 prompt-length sweep on the SM8750, 12 lengths 50-2,500 tokens, Llama 3.2 3B Q4_0,
# pinned build, NPU lane at GGML_HEXAGON_NHVX=5, SM8750. Two passes (LA: order A, LB: order B = reversed), a new server for
# each. Run from the nd-paper repo root on the laptop the SM8750 is plugged into. Never deletes anything.
#   nohup caffeinate -dimsu zsh results/nd/run_length_sm8750.sh > results/nd/length_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40}
OUT=results/nd/length_sm8750; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); REQ=reports/data/nd_length_sources.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
ENVS="GGML_HEXAGON_NHVX=5"; URL=http://127.0.0.1:8080
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= 36.0)}" && break; sleep 30; done; say "cooled to $c C"; }
say "length sweep driver start"
grep -q '^## Amendment M9-S38b' reports/nd/m9_cause_prereg.md 2>/dev/null || { say "pre-registration missing; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc, not SM8750; stop"; exit 1; }
while pgrep -f "run_m9_37.sh|run_chain_1115.sh" > /dev/null; do sleep 60; done
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a llama-server is running; waiting"; sleep 60; done
last=$(( $(date +%s) - 600 ))
for pass in LA LB; do
  out=$OUT/$pass.jsonl; [ -s $out ] && { say "$pass done before, skipped"; continue; }
  cool $last
  ND_LANE_ENV="$ENVS" "${PY[@]}" -m bench.board start npu $MODEL < /dev/null > $OUT/$pass.start.txt 2>&1 || { say "$pass: start failed; stop"; exit 1; }
  ok=0; for i in {1..150}; do curl -s -m 2 $URL/health | grep -q ok && { ok=1; break; }; sleep 2; done
  [ $ok = 1 ] || { say "$pass: lane not healthy; stop"; exit 1; }
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$pass.lane.log 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$pass.lane.log | head -1); off=$(grep -o 'offloaded [0-9/]* layers' $OUT/$pass.lane.log | head -1)
  say "$pass start: $hw; $off; temp $(temp)"
  [[ $hw == "hwinfo: threads 5" ]] || { say "$pass: thread count not 5; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
  if [ ! -s $OUT/ids.json ]; then
    "${PY[@]}" -m bench.nd_length_sweep prepare $REQ --url $URL --out $OUT/ids.json < /dev/null >> $LOG 2>&1 || { say "prepare failed; stop"; exit 1; }
  fi
  ord=${pass#L}
  "${PY[@]}" -m bench.nd_length_sweep run $OUT/ids.json --url $URL --session $pass --order $ord --reps 5 --out $out < /dev/null >> $LOG 2>&1
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null
  last=$(date +%s); say "$pass end: rows $(wc -l < $out), temp $(temp)"
done
"${PY[@]}" -m bench.nd_length_sweep analyse $OUT/LA.jsonl $OUT/LB.jsonl > $OUT/summary.json 2>&1
say "length sweep driver done: $(.venv/bin/python -c 'import json; print(json.load(open("'$OUT'/summary.json"))["reading"])' 2>/dev/null)"

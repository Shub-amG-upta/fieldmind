#!/bin/zsh
# Amendment M9-S58 (#45): M9-S50's length sweep on the SM8650 with M9-46's distinct-prefix sources (prepare
# --distinct-within 60): D (pinned, 4 threads), W100 (f7a381369, 4 threads), T1 (pinned, 1 thread); passes D_LA W100_LA
# T1_LA T1_LB W100_LB D_LB, a fresh server each. Pushes nothing, deletes nothing. Waits for S44-S55, S57 and the probe (order 17 Nov 15:50).
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s58.sh > results/nd/m9_s58.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592; COOL=35.1; WAIT_FOR="run_m9_s4[4-9].sh|run_m9_s5[0-5].sh|run_m9_s57.sh|run_probe_m9_s47.sh|run_m9_s62.sh|run_m9_s61.sh"
OUT=results/nd/m9_distinct_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python); REQ=reports/data/nd_length_sources_distinct.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
URL=http://127.0.0.1:8080; B=/data/local/tmp/llm/nd_m3
typeset -A C=(D 99b95488c W100 f7a381369 T1 99b95488c)
typeset -A P=(D /data/local/tmp/llm/llama.cpp W100 $B/pin-swait T1 /data/local/tmp/llm/llama.cpp)
typeset -A T=(D 4 W100 4 T1 1)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL)}" && break; sleep 30; done; say "cooled to $c C"; }
ver() { adb shell "LD_LIBRARY_PATH=$1/lib ADSP_LIBRARY_PATH=$1/lib $1/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1; }
say "M9-S58 driver start; waiting for: $WAIT_FOR and any board process"
grep -q '^## Amendment M9-S58' reports/nd/m9_cause_prereg.md || { say "M9-S58 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
for s in D W100; do v=$(ver ${P[$s]}); [[ $v == "commit ${C[$s]}" ]] || { say "$s package is not ${C[$s]} ($v); stop"; exit 1; }; done
say "builds checked: D and T1 ${C[D]}, W100 ${C[W100]}"
last=$(( $(date +%s) - 600 ))
for arm in D_LA W100_LA T1_LA T1_LB W100_LB D_LB; do
  s=${arm%_*}; pass=${arm#*_}; out=$OUT/$arm.jsonl
  [ -s $out ] && { say "$arm done before, skipped"; continue; }
  [ $(date +%s) -lt $DEADLINE ] || { say "deadline: $arm not run"; break; }
  cool $last
  envs=""; [[ ${T[$s]} == 1 ]] && envs="GGML_HEXAGON_NHVX=1"
  ND_LANE_ENV="$envs" "${PY[@]}" -m bench.board start npu $MODEL ${P[$s]} < /dev/null > $OUT/$arm.start.txt 2>&1 || { say "$arm: start failed; stop"; exit 1; }
  ok=0; for i in {1..150}; do curl -s -m 2 $URL/health | grep -q ok && { ok=1; break; }; sleep 2; done
  [ $ok = 1 ] || { say "$arm: lane not healthy; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$arm.lane.log 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1); off=$(grep -o 'offloaded [0-9/]* layers' $OUT/$arm.lane.log | head -1)
  say "$arm start: ${C[$s]}; $hw; $off; temp $(temp)"
  [[ $hw == "hwinfo: threads ${T[$s]}" ]] || { say "$arm: thread count not ${T[$s]}; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
  if [ ! -s $OUT/ids.json ]; then
    "${PY[@]}" -m bench.nd_length_sweep prepare $REQ --url $URL --out $OUT/ids.json --distinct-within 60 < /dev/null >> $LOG 2>&1 || { say "prepare failed; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
  fi
  "${PY[@]}" -m bench.nd_length_sweep run $OUT/ids.json --url $URL --session $arm --order ${pass#L} --reps 5 --build ${C[$s]} --out $out < /dev/null >> $LOG 2>&1
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null
  last=$(date +%s); say "$arm end: rows $(wc -l < $out | tr -d ' '), temp $(temp)"
done
"${PY[@]}" results/nd/score_m9_s58.py $OUT > $OUT/result.json 2>&1
say "M9-S58 done: $(.venv/bin/python -c 'import json; print(json.load(open("'$OUT'/result.json"))["readings"])' 2>/dev/null)"

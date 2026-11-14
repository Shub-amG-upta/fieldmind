#!/bin/zsh
# Task #11 (reports/nd/speed_2605_prereg.md): prompt-reading speed on the SM8650, NPU and CPU lanes, under our settings
# (D) and arXiv 2605.27435's (B: -b 128 -ub 128; F: -fa off; BF: both), palindromic D B F BF BF F B D per lane.
#   nohup caffeinate -dimsu zsh results/nd/run_speed_sm8650.sh > results/nd/speed.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592}
OUT=results/nd/speed_sm8650; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
typeset -A PORT=(npu 8080 cpu 8081)
typeset -A ARGS=(D "" B "-b 128 -ub 128" F "-fa off" BF "-b 128 -ub 128 -fa off")
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 120 ] && awk "BEGIN{exit !($c <= 35.1)}" && break; sleep 20; done; say "cooled to $c C"; }
say "speed driver start"
[ -f reports/nd/speed_2605_prereg.md ] || { say "pre-registration missing; stop"; exit 1; }
while pgrep -f "queue_s_sm8650.sh|queue_s2_sm8650.sh|run_m9_s8.sh|run_m9_22.sh|run_m9_13_resume.sh|run_m9_s8.sh|run_6c_sm8650.sh|run_h5_npu.sh" > /dev/null; do sleep 60; done
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
last=0
for lane in npu cpu; do
  for arm in D_a B_a F_a BF_a BF_b F_b B_b D_b; do
    out=$OUT/${lane}_${arm}.jsonl; [ -s $out ] && { say "$lane $arm done before, skipped"; continue; }
    s=${arm%_*}; cool $last
    "${PY[@]}" -m bench.board stop < /dev/null > /dev/null
    ND_LANE_ARGS="${ARGS[$s]}" "${PY[@]}" -m bench.board start $lane $MODEL < /dev/null > $OUT/${lane}_${arm}.start.txt 2>&1 || { say "$lane $arm: start failed; stop"; exit 1; }
    ok=0; for i in {1..150}; do curl -s -m 2 http://127.0.0.1:${PORT[$lane]}/health | grep -q ok && { ok=1; break; }; sleep 2; done
    [ $ok = 1 ] || { say "$lane $arm: lane not healthy; stop"; exit 1; }
    "${PY[@]}" -m bench.board log $lane < /dev/null > $OUT/${lane}_${arm}.lane.log 2>&1
    say "$lane $arm args '${ARGS[$s]}' start, temp $(temp); $(grep -o 'offloaded [0-9/]* layers' $OUT/${lane}_${arm}.lane.log | head -1)"
    "${PY[@]}" -m bench.nd_speed run $REQ --url http://127.0.0.1:${PORT[$lane]} --lane $lane --arm $arm --reps 2 --out $out < /dev/null >> $LOG 2>&1
    last=$(date +%s); say "$lane $arm end rows $(wc -l < $out)"
  done
done
"${PY[@]}" -m bench.board stop < /dev/null > /dev/null
"${PY[@]}" -m bench.nd_speed analyse $OUT/*.jsonl > $OUT/summary.json 2>&1
say "speed driver done: $(.venv/bin/python -c 'import json; print(json.load(open("'$OUT'/summary.json"))["reading"])' 2>/dev/null)"

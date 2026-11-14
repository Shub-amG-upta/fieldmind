#!/bin/zsh
# Fuel-gauge power and energy readings on the SM8650 (reports/power_fuelgauge_sm8650.md): the advisor's instruction
# (14 Nov 2026, 12:18: "use that data itself as the power"). Method copied from Gagan's SM8750 driver
# (nd-paper 9c814bb, results/nd/run_energy_sm8750.sh): logger as root every ~100 ms, warm-up calls not measured,
# 30 s idle, the calls back to back, 30 s idle. Arms (Llama 3.2 3B, NPU at 2 HVX threads as in the H5 runs):
#   W4  NPU 4-bit, one-word check, first 25 TEP requests (94 calls)
#   W8  NPU 8-bit, one-word check, the same 94 calls
#   R4  NPU 4-bit, ranking call (original diagnostician prompt), first 15 set H requests
#   R8  NPU 8-bit, ranking call, the same 15
#   CW4 CPU lane 4-bit, one-word check, first 8 TEP requests (30 calls)
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${BOARD_SERIAL:-ab8f6592}
OUT=results/power_fg_sm8650; LOG=$OUT/run.log; D=/data/local/tmp/llm/energy
VPY=$PWD/.venv/bin/python; PY=(env -u PYTHONPATH $VPY)
Q4=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; Q8=Llama-3.2-3B-Instruct-Q8_0-pure.gguf
TEP=reports/data/reading_requests_tep.json; SETH=reports/data/echo_4bit_requests.json
typeset -A PORT=(npu 8080 cpu 8081)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
lt() { python3 -c 'import time; print(f"{time.time():.3f}")'; }
sync_clock() { local a b c; a=$(lt); b=$(adb shell cat /proc/uptime < /dev/null | tr -d '\r' | cut -d' ' -f1); c=$(lt); echo "$a,$b,$c"; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | $VPY -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
# Cooling: at least 300 s since the last arm and CPU at or below idle + 5 C (SM8650 idle 30.6 C measured 12:24 today
# by results/run_h5_npu.sh, so 35.6 C), at most 900 s.
cool() {
  local t0=$(date +%s) c
  while true; do
    c=$(temp); now=$(date +%s)
    if [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 300 ] && awk "BEGIN{exit !($c <= 35.6)}"; then break; fi
    [ $((now-t0)) -ge 900 ] && break
    sleep 20
  done
  say "cooled to $c C"
}
calls() {  # arm url lane model out limit
  local arm=$1 url=$2 lane=$3 model=$4 out=$5 lim=$6
  case $arm in
    W*|CW*) "${PY[@]}" bench/reading_test.py run per_case $TEP --url $url --lane $lane --model $model --label fg_$arm --out $out --limit $lim ;;
    R*)     "${PY[@]}" bench/echo_4bit.py run prior $SETH --url $url --lane $lane --model $model --label fg_$arm --forms original --out $out --limit $lim ;;
  esac
}
"${PY[@]}" -m bench.board stop < /dev/null > /dev/null
[[ -z "$(adb shell pidof llama-server < /dev/null | tr -d '\r')" ]] || { say "a llama-server is still running; stop"; exit 1; }
[[ "$(adb shell su 0 id -u < /dev/null | tr -d '\r')" == 0 ]] || { say "su 0 not available; stop"; exit 1; }
adb shell mkdir -p $D < /dev/null; adb push $OUT/fg_log.sh $D/ < /dev/null | tail -1
[[ "$(adb shell sha256sum $D/fg_log.sh < /dev/null | cut -d' ' -f1)" == "$(shasum -a 256 $OUT/fg_log.sh | cut -d' ' -f1)" ]] || { say "logger push: sha256 mismatch; stop"; exit 1; }
say "fuel-gauge driver start, board $ANDROID_SERIAL $(adb shell getprop ro.soc.model < /dev/null | tr -d '\r')"
last=0
for spec in "W4|npu|$Q4|25" "W8|npu|$Q8|25" "R4|npu|$Q4|15" "R8|npu|$Q8|15" "CW4|cpu|$Q4|8"; do
  parts=("${(@s:|:)spec}"); arm=$parts[1]; lane=$parts[2]; model=$parts[3]; lim=$parts[4]
  [ -s $OUT/$arm.json ] && { say "arm $arm done before, skipped"; continue; }
  cool $last
  "${PY[@]}" -m bench.board temp < /dev/null > $OUT/$arm.before.json
  if [ $lane = npu ]; then envs="GGML_HEXAGON_NHVX=2"; else envs=""; fi
  ND_LANE_ENV="$envs" "${PY[@]}" -m bench.board start $lane $model < /dev/null > $OUT/$arm.start.txt 2>&1 || { say "start failed $arm"; exit 1; }
  if [ $lane = npu ]; then
    "${PY[@]}" -m bench.board log npu < /dev/null | grep -i -E "hwinfo|offloaded|HTP0 model buffer" >> $OUT/$arm.start.txt
    grep -q "hwinfo: threads 2, hvx 2" $OUT/$arm.start.txt || { say "$arm: lane log lacks 2 HVX threads; stop"; exit 1; }
  fi
  url=http://127.0.0.1:${PORT[$lane]}
  say "arm $arm lane $lane model $model: warm-up (not measured)"
  calls $arm $url $lane $model $OUT/$arm.warmup.jsonl 1 > $OUT/$arm.warmup.txt 2>&1 < /dev/null
  s1=$(sync_clock)
  adb shell "su 0 sh -c 'nohup sh $D/fg_log.sh $D/$arm.csv $D/$arm.stop > /dev/null 2>&1 &'" < /dev/null
  sleep 1; i0=$(lt); sleep 30; c0=$(lt)
  say "arm $arm: calls"
  calls $arm $url $lane $model $OUT/$arm.jsonl $lim > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
  c1=$(lt); sleep 30; i1=$(lt)
  adb shell "su 0 sh -c 'touch $D/$arm.stop'" < /dev/null; sleep 1
  s2=$(sync_clock)
  adb pull $D/$arm.csv $OUT/$arm.csv < /dev/null | tail -1
  "${PY[@]}" -m bench.board temp < /dev/null > $OUT/$arm.after.json
  "${PY[@]}" -m bench.board log $lane < /dev/null > $OUT/$arm.lane.log 2>&1
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; last=$(date +%s)
  print "{\"arm\":\"$arm\",\"lane\":\"$lane\",\"env\":\"$envs\",\"model\":\"$model\",\"client_rc\":$rc,\"idle0\":[$i0,$c0],\"calls\":[$c0,$c1],\"idle1\":[$c1,$i1],\"sync_start\":\"$s1\",\"sync_end\":\"$s2\"}" > $OUT/$arm.json
  say "arm $arm done rc=$rc rows=$(wc -l < $OUT/$arm.jsonl) samples=$(wc -l < $OUT/$arm.csv)"
done
say "fuel-gauge driver done"

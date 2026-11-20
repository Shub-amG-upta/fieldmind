#!/bin/zsh
# Amendment M9-S50 (#32): M9-S38's length sweep on the SM8650 at the default 4 threads with D (pinned 99b95488c), W80
# (77c7f07ee) and W100 (f7a381369): passes D_LA W80_LA W100_LA W100_LB W80_LB D_LB, a fresh server each.
# Pushes W80 to nd_m3/pin-swait80 (sha256 + --version checked) and deletes only that folder at the end. Waits for M9-S49 and M9-S52 (order changed before any run).
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s50.sh > results/nd/m9_s50.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592; COOL=35.1; WAIT_FOR="run_m9_s4[4-9].sh|run_m9_s52.sh"
OUT=results/nd/m9_waitlong_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python); REQ=reports/data/nd_length_sources.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
URL=http://127.0.0.1:8080; B=/data/local/tmp/llm/nd_m3
PKG80=/Users/shubhamgupta/Desktop/field-mind/device/nd_pkgs/m9_42/pin-swait80   # unpacked from the M9-42 zip, manifest checked
typeset -A C=(D 99b95488c W80 77c7f07ee W100 f7a381369)
typeset -A P=(D /data/local/tmp/llm/llama.cpp W80 $B/pin-swait80 W100 $B/pin-swait)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL)}" && break; sleep 30; done; say "cooled to $c C"; }
ver() { adb shell "LD_LIBRARY_PATH=$1/lib ADSP_LIBRARY_PATH=$1/lib $1/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1; }
say "M9-S50 driver start; waiting for: $WAIT_FOR and any llama-server / test-backend-ops"
grep -q '^## Amendment M9-S50' reports/nd/m9_cause_prereg.md || { say "M9-S50 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
for s in D W100; do v=$(ver ${P[$s]}); [[ $v == "commit ${C[$s]}" ]] || { say "$s package is not ${C[$s]} ($v); stop"; exit 1; }; done
pushed80=0
if [[ "$(ver $B/pin-swait80)" != "commit ${C[W80]}" ]]; then
  L=$PKG80/pkg/llama.cpp
  (cd $L && shasum -a 256 -c ../../MANIFEST.sha256 > /dev/null 2>&1) || { say "W80 local package fails its manifest; stop"; exit 1; }
  free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -ge 400 ] || { say "board free ${free} MB < 400 MB; stop"; exit 1; }
  adb shell mkdir -p $B/pin-swait80/bin < /dev/null; adb push $L/lib $B/pin-swait80/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $B/pin-swait80/bin/ < /dev/null | tail -1 >> $LOG
  bs=$(adb shell "cd $B/pin-swait80 && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
  ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
  [[ "$bs" == "$ls_" ]] || { say "W80 push: sha256 mismatch; stop"; exit 1; }
  pushed80=1
fi
[[ "$(ver $B/pin-swait80)" == "commit ${C[W80]}" ]] || { say "W80 version check failed; stop"; exit 1; }
say "builds checked: D ${C[D]}, W80 ${C[W80]} (pushed by this driver: $pushed80), W100 ${C[W100]}"
last=$(( $(date +%s) - 600 ))
for arm in D_LA W80_LA W100_LA W100_LB W80_LB D_LB; do
  s=${arm%_*}; pass=${arm#*_}; out=$OUT/$arm.jsonl
  [ -s $out ] && { say "$arm done before, skipped"; continue; }
  [ $(date +%s) -lt $DEADLINE ] || { say "deadline: $arm not run"; break; }
  cool $last
  "${PY[@]}" -m bench.board start npu $MODEL ${P[$s]} < /dev/null > $OUT/$arm.start.txt 2>&1 || { say "$arm: start failed; stop"; exit 1; }
  ok=0; for i in {1..150}; do curl -s -m 2 $URL/health | grep -q ok && { ok=1; break; }; sleep 2; done
  [ $ok = 1 ] || { say "$arm: lane not healthy; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$arm.lane.log 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1); off=$(grep -o 'offloaded [0-9/]* layers' $OUT/$arm.lane.log | head -1)
  say "$arm start: ${C[$s]}; $hw; $off; temp $(temp)"
  [[ $hw == "hwinfo: threads 4" ]] || { say "$arm: thread count not 4; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
  if [ ! -s $OUT/ids.json ]; then
    "${PY[@]}" -m bench.nd_length_sweep prepare $REQ --url $URL --out $OUT/ids.json < /dev/null >> $LOG 2>&1 || { say "prepare failed; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
  fi
  "${PY[@]}" -m bench.nd_length_sweep run $OUT/ids.json --url $URL --session $arm --order ${pass#L} --reps 5 --build ${C[$s]} --out $out < /dev/null >> $LOG 2>&1
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null
  last=$(date +%s); say "$arm end: rows $(wc -l < $out | tr -d ' '), temp $(temp)"
done
[ $pushed80 = 1 ] && { adb shell "rm -r $B/pin-swait80" < /dev/null; say "deleted $B/pin-swait80 (pushed by this driver)"; }
"${PY[@]}" -m bench.nd_length_sweep waitlong $OUT/D_LA.jsonl $OUT/D_LB.jsonl $OUT/W80_LA.jsonl $OUT/W80_LB.jsonl $OUT/W100_LA.jsonl $OUT/W100_LB.jsonl > $OUT/waitlong.json 2>&1
"${PY[@]}" -m bench.nd_length_sweep analyse $OUT/*_L?.jsonl > $OUT/summary.json 2>&1
say "M9-S50 done: $(.venv/bin/python -c 'import json; print(json.load(open("'$OUT'/waitlong.json"))["readings"])' 2>/dev/null)"

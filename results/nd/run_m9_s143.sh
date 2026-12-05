#!/bin/zsh
# Amendment M9-S143 (reports/nd/m9_cause_prereg.md; SM8650, S): M9-S137 on ST-1's long prompts. pin-hmxinl at the default 4 threads;
# palindromic arms D_a Ia_a Id_a Io_a I7_a C_a C_b I7_b Io_b Id_b Ia_b D_b (as M9-S137); each arm = ST-1's 12 prompts (saved token ids,
# 1,400 / 2,500 tokens) x 5, back to back, one server per arm, cooling <= 35.1 C and >= 10 min before every start. Scored by
# bench.nd_s137 with d_min 6 (of 12). Deletes nothing; no trap (each arm stops its own server).
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s143.sh > results/nd/m9_s143_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592}; COOL=35.1; DEF=4; V=v75; ID=M9-S143
WAIT_FOR=${WAIT_FOR:-"run_m9_s135.sh|run_m9_s137.sh|run_m9_s139.sh"}
OUT=results/nd/m9_s143_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python); MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; NPU=http://127.0.0.1:8080
PR=reports/data/nd_stress_ids.json; BT=results/nd/m9_s137_build.txt
B=/data/local/tmp/llm/nd_m3; P=$B/pin-hmxinl; L=$HOME/nd-m3-build/pin-hmxinl/pkg/llama.cpp
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); [[ -n $c && $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL)}" && break; sleep 30; done; say "cooled to $c C"; }
healthy() { local i; for i in {1..150}; do curl -s -m 2 $NPU/health | grep -q ok && return 0; sleep 2; done; return 1; }
say "$ID driver start; waiting for: $WAIT_FOR"
grep -q "^## Amendment M9-S143" reports/nd/m9_cause_prereg.md || { say "$ID not in the pre-registration; stop"; exit 1; }
[[ $(shasum -a 256 $PR | cut -d' ' -f1) == $(grep -o 'nd_stress_ids.json (sha256 [0-9a-f]*' reports/nd/m9_cause_prereg.md | tail -1 | awk '{print $3}') ]] || { say "$PR differs from the registered one; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[ -s $BT ] && [ -s $HOME/nd-m3-build/pin-hmxinl/MANIFEST.sha256 ] && [ -e $L/lib/libggml-htp-$V.so ] || { say "not run: pin-hmxinl or $BT missing; stop"; exit 0; }
LC=$(head -1 $BT | cut -c1-9)
(cd $L && shasum -a 256 -c ../../MANIFEST.sha256 > /dev/null 2>&1) || { say "pin-hmxinl fails its manifest; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
bs=$(adb shell "cd $P 2>/dev/null && find . -type f | sort | xargs sha256sum" < /dev/null 2>/dev/null | tr -d '\r' | tr -s ' ')
if [[ "$bs" != "$ls_" ]]; then
  free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt 500 ] || { say "board free ${free} MB < 500 MB; stop"; exit 1; }
  adb shell mkdir -p $P/bin < /dev/null; adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
  bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
  [[ "$bs" == "$ls_" ]] || { say "pin-hmxinl push: sha256 mismatch; stop"; exit 1; }
fi
ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $ver == "commit $LC"* ]] || { say "pin-hmxinl version check failed ($ver, want $LC); stop"; exit 1; }
say "pin-hmxinl on the board equals the laptop's by sha256; $ver"
last=$(( $(date +%s) - 600 ))
for spec in "D_a none" "Ia_a act" "Id_a deq" "Io_a out" "I7_a act+deq+out" "C_a cap" "C_b cap" "I7_b act+deq+out" "Io_b out" "Id_b deq" "Ia_b act" "D_b none"; do
  arm=${spec%% *}; v=${spec#* }
  [ -s $OUT/$arm.done ] && { say "arm $arm: done before, skipped"; continue; }
  cool $last; "${PY[@]}" -m bench.board temp < /dev/null > $OUT/$arm.before.json 2>/dev/null
  envs=""; [[ $v == cap ]] && envs="ND_HMX_NHVX=1"; [[ $v != none && $v != cap ]] && envs="ND_HMX_INLINE=$v"
  ND_LANE_ENV="$envs" "${PY[@]}" -m bench.board start npu $MODEL $P < /dev/null > $OUT/$arm.start.txt 2>&1 || { say "$arm: NPU start failed; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; exit 1; }
  healthy || { say "$arm: NPU lane not healthy; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; exit 1; }
  say "arm $arm ($v) env '$envs' start, cpu $(temp) C"
  "${PY[@]}" -m bench.nd_stress run $PR --url $NPU --session $arm --reps 5 --out $OUT/$arm.jsonl --lane npu < /dev/null > $OUT/$arm.client.txt 2>&1
  "${PY[@]}" -m bench.board temp < /dev/null > $OUT/$arm.after.json 2>/dev/null
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$arm.lane.log 2>&1
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; last=$(date +%s)
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1); [[ $hw == "hwinfo: threads $DEF" ]] || say "$arm: thread count not $DEF ($hw): arm not valid"
  grep -m1 "nd hmxinline" $OUT/$arm.lane.log | tee -a $LOG > /dev/null || say "$arm: 'nd hmxinline' line MISSING from the lane log"
  echo done > $OUT/$arm.done
  say "$arm done: $("${PY[@]}" -c "import json,sys; sys.path.insert(0,'.'); from bench.nd_s135 import arm_stats; print(arm_stats([json.loads(l) for l in open('$OUT/$arm.jsonl')]))")"
done
"${PY[@]}" -m bench.nd_s137 read $OUT $DEF 6 > $OUT/reading.json 2>&1
say "$ID done: $("${PY[@]}" -c "import json; r=json.load(open('$OUT/reading.json')); print(r.get('validity'), r.get('stage'), r.get('reading'))" 2>&1)"

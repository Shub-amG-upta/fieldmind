#!/bin/zsh
# Amendment M9-S207 (reports/nd/m9_cause_prereg.md): long answers. ST-1's 12 prompts x 10, 256 answer tokens, Llama 3.2 3B Q4_0,
# arms D_a C_a C_b D_b (D pinned package default threads; C pin-hmxcap ND_HMX_NHVX=1), one start per arm after the cool gate
# (>= 10 min and cpu_max_c <= cool). Runner / scorer bench/nd_s207.py. Deletes nothing; no trap.
#   [WAIT_FOR=<pattern>] nohup caffeinate -dimsu zsh results/nd/run_m9_s207.sh sm8650|sm8750 > results/nd/m9_s207_<chip>.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}
case $CHIP in
  sm8650) export ANDROID_SERIAL=ab8f6592; SOC=SM8650; DEF=4; COOL_C=35.1; RID=M9-S207; V=v75 ;;
  sm8750) export ANDROID_SERIAL=1d9c8f40; SOC=SM8750; DEF=6; COOL_C=42.0; RID=M9-S207b; V=v79 ;;
  *) echo "usage: run_m9_s207.sh sm8650|sm8750"; exit 2 ;;
esac
WAIT_FOR=${WAIT_FOR:-"none-xyz-s207"}
OUT=results/nd/m9_s207_$CHIP; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; CAP=/data/local/tmp/llm/nd_m3/pin-hmxcap
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
say "$RID driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S207' reports/nd/m9_cause_prereg.md || { say "$RID not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 reports/data/nd_stress_ids.json | cut -c1-16)" = a3fc2c5309dcc5a5 ] || { say "prompt file differs; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$SOC not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc; stop"; exit 1; }
adb shell ls $CAP/lib/libggml-htp-$V.so < /dev/null > /dev/null 2>&1 || { say "pin-hmxcap ($V) not on the board; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run test-backend-ops < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done
last=$(( $(date +%s) - 600 ))
for arm in D_a C_a C_b D_b; do
  [ -s $OUT/$arm.jsonl ] && { say "arm $arm: done before, skipped"; continue; }
  while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - last )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done
  if [[ $arm == C* ]]; then ND_LANE_ENV="ND_HMX_NHVX=1" "${PY[@]}" -m bench.board start npu $MODEL $CAP > $OUT/$arm.start.txt 2>&1 < /dev/null
  else "${PY[@]}" -m bench.board start npu $MODEL > $OUT/$arm.start.txt 2>&1 < /dev/null; fi || { say "arm $arm: start failed; stop"; exit 1; }
  "${PY[@]}" -m bench.board log npu > $OUT/$arm.lane.log 2>&1 < /dev/null
  cap=$(grep -c "nd hmxcap: HMX matmuls use 1 HVX threads" $OUT/$arm.lane.log); hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1)
  say "arm $arm start: $hw; cap line $cap; cpu_max_c=$c"
  [[ $hw == "hwinfo: threads $DEF" ]] && { [[ $arm == C* && $cap -ge 1 ]] || [[ $arm == D* && $cap == 0 ]]; } || { say "arm $arm: lane check failed; stop"; "${PY[@]}" -m bench.board stop > /dev/null; exit 1; }
  "${PY[@]}" -m bench.nd_s207 run $arm $OUT > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
  "${PY[@]}" -m bench.board log npu > $OUT/$arm.lane.log 2>&1 < /dev/null
  "${PY[@]}" -m bench.board stop > /dev/null 2>&1; last=$(date +%s)
  say "arm $arm end rc=$rc: $(tail -1 $OUT/$arm.client.txt | cut -c1-200); cpu_max_c=$(temp)"
done
"${PY[@]}" -m bench.nd_s207 score $OUT > $OUT/reading.json 2>&1
say "$RID done: $(grep '"reading"' $OUT/reading.json | tail -1)"

#!/bin/zsh
# Amendment M9-S203 (A3): ALFWorld, 20 valid_unseen games, Llama 3.2 3B on the SM8650 NPU lane; 10 runs D C C D D C C D D C
# (D = pinned package, default 4 threads; C = pin-hmxcap with ND_HMX_NHVX=1), one server start per run, >= 10 min and cpu_max_c <= 35.1 C
# before every run (as M9-S193). Harness bench/nd_s203.py under ~/alfworld-venv312 (Python 3.12; TextWorld fails on 3.13). Deletes nothing.
# M9-S203b (8 Elite): the same with chip sm8750 (6 threads, cool 42.0 C, pin-hmxcap v79).
#   [WAIT_FOR=<pattern>] nohup caffeinate -dimsu zsh results/nd/run_m9_s203.sh [sm8650|sm8750] > results/nd/m9_s203_<chip>.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}
case $CHIP in
  sm8650) export ANDROID_SERIAL=ab8f6592 COOL_C=35.1; SOC=SM8650; DEF=4; RID=M9-S203; HEAD='^### M9-S203 (A3)' ;;
  sm8750) export ANDROID_SERIAL=1d9c8f40 COOL_C=42.0; SOC=SM8750; DEF=6; RID=M9-S203b; HEAD='^### M9-S203b' ;;
  *) echo "usage: run_m9_s203.sh [sm8650|sm8750]"; exit 2 ;;
esac
export ND_DATE_STRING="26 Jul 2024" ALFWORLD_DATA=${ALFWORLD_DATA:-$HOME/alfworld-data}
WAIT_FOR=${WAIT_FOR:-"none-xyz-s203"}; DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-12-01 20:00:00' +%s)
OUT=results/nd/m9_s203_$CHIP; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); AW=(env -u PYTHONPATH $HOME/alfworld-venv312/bin/python)
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; CAP=/data/local/tmp/llm/nd_m3/pin-hmxcap
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
say "$RID driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q "$HEAD" reports/nd/m9_cause_prereg.md || { say "$RID not in the pre-registration; stop"; exit 1; }
n=$("${AW[@]}" -c "
import os,hashlib; from bench.nd_s203 import games
d='$ALFWORLD_DATA'; g=[os.path.relpath(x,d) for x in games(d)]
print(len(g), hashlib.sha256(chr(10).join(g).encode()).hexdigest())" 2>/dev/null)
[[ $n == "20 552e819276eb373c9f23286d73c0ce7c45147650b8d7cb7270d287cff3de7c2c" ]] || { say "not run: harness not ready or game list differs ($n)"; exit 0; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$SOC not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc; stop"; exit 1; }
[ "$(adb shell sha256sum $CAP/lib/libggml-hexagon.so < /dev/null | cut -c1-16)" = fec6e353f829c62f ] || { say "pin-hmxcap differs or missing; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done
last=$(( $(date +%s) - 600 )); i=0
for kind in D C C D D C C D D C; do
  i=$((i + 1))
  [[ $kind == D ]] && label=D$(echo "D C C D D C C D D C" | tr ' ' '\n' | head -$i | grep -c D) || label=C$(echo "D C C D D C C D D C" | tr ' ' '\n' | head -$i | grep -c C)
  [ -s $OUT/$label.jsonl ] && [ $(wc -l < $OUT/$label.jsonl) -ge 20 ] && { say "run $label: done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $label not run"; break; }
  while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - last )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done
  if [[ $kind == C ]]; then ND_LANE_ENV="ND_HMX_NHVX=1" "${PY[@]}" -m bench.board start npu $MODEL $CAP > $OUT/$label.start.txt 2>&1 < /dev/null
  else "${PY[@]}" -m bench.board start npu $MODEL > $OUT/$label.start.txt 2>&1 < /dev/null; fi || { say "run $label: start failed; stop"; exit 1; }
  "${PY[@]}" -m bench.board log npu > $OUT/$label.lane.log 2>&1 < /dev/null
  cap=$(grep -c "nd hmxcap: HMX matmuls use 1 HVX threads" $OUT/$label.lane.log); hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$label.lane.log | head -1)
  say "run $label start: $hw; cap line $cap; cpu_max_c=$c"
  [[ $hw == "hwinfo: threads $DEF" ]] && { [[ $kind == C && $cap -ge 1 ]] || [[ $kind == D && $cap == 0 ]]; } || { say "run $label: lane check failed; stop"; "${PY[@]}" -m bench.board stop > /dev/null; exit 1; }
  "${AW[@]}" -m bench.nd_s203 run $label $OUT --data $ALFWORLD_DATA > $OUT/$label.client.txt 2>&1 < /dev/null; rc=$?
  "${PY[@]}" -m bench.board stop > /dev/null 2>&1; last=$(date +%s)
  say "run $label end rc=$rc: games $(wc -l < $OUT/$label.jsonl 2>/dev/null | tr -d ' '); cpu_max_c=$(temp)"
done
"${AW[@]}" -m bench.nd_s203 score $OUT > $OUT/reading.json 2>&1
say "$RID done: $(grep '"reading"' $OUT/reading.json)"

#!/bin/zsh
# Amendment M9-9 (reports/nd/m9_cause_prereg.md): which HMX matrix-multiply loop carries the v79 variation.
# Waits for M9-8 (run_m9_8.sh) to end and the board to be free, then 6 arms through bench/nd_queue.sh.
# Run from the repo root: nohup caffeinate -dimsu zsh results/nd/run_m9_9.sh > results/nd/m9_loop_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_loop_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-14 10:00:00' +%s)
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
REQ=reports/data/nd_m9_first20.json

say "M9-9 driver start; waiting for M9-8 to end"
while pgrep -f "results/nd/run_m9_8.sh" > /dev/null; do sleep 30; done
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
say "board free (uptime $(adb shell cat /proc/uptime < /dev/null | cut -d' ' -f1) s)"
last=$(date +%s)

ARMS=(
  "U0||"
  "U32F||-ub 32 -fa off"
  "U32||-ub 32"
  "U64F||-ub 64 -fa off"
  "U4F||-ub 4 -fa off"
  "U0b||"
)
for a in $ARMS; do
  name=${a%%|*}; rest=${a#*|}; envs=${rest%%|*}; args=${rest#*|}
  if [ $(date +%s) -ge $DEADLINE ]; then say "deadline reached: $name and later arms not run"; break; fi
  print "probs $REQ $MODEL npu $name $OUT/$name.jsonl" > $OUT/$name.jobs
  say "arm $name env='$envs' args='$args'"
  ND_LANE_ENV="$envs" ND_LANE_ARGS="$args" DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$name.jobs $LOG
  rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $name: queue rc=$rc; stopping M9-9"; exit 1; }
  if [ -s $OUT/$name.jsonl ]; then
    env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$name.jsonl > $OUT/$name.analysis.json 2>&1
    hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*" $OUT/$name.lane.log | head -1)
    ub=$(grep -o "n_ubatch *= *[0-9]*" $OUT/$name.lane.log | head -1); fa=$(grep -o "flash_attn *= *[a-z]*" $OUT/$name.lane.log | head -1)
    s=$(.venv/bin/python -c "import json; print(list(json.load(open('$OUT/$name.analysis.json')).values())[0]['jitter']['share_bit_identical'])")
    say "$name done: $hw; $ub; $fa; bit-identical share $s"
  fi
done
say "M9-9 done"

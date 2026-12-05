#!/bin/zsh
# Amendment M9-8 (reports/nd/m9_cause_prereg.md): HVX thread sweep, Llama 3.2 3B, NHVX = 1..6, two passes in a fixed order.
# Waits for M9-7 B (run_m9_7b.sh) to end and the board to be free, then runs 12 arms through bench/nd_queue.sh.
# Run from the repo root: nohup caffeinate -dimsu zsh results/nd/run_m9_8.sh > results/nd/m9_threads_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_threads_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-14 07:00:00' +%s)
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
REQ=reports/data/nd_m9_first20.json

say "M9-8 resume (amendment M9-10); waiting for Shubham handoff A+B to end"
while pgrep -f "run_qidk_handoff_A_B.sh" > /dev/null; do sleep 30; done
while pgrep -f "results/nd/run_m9_7b.sh" > /dev/null; do sleep 30; done
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
say "board free (uptime $(adb shell cat /proc/uptime < /dev/null | cut -d' ' -f1) s)"
last=$(date +%s)   # M9-7 B just ended; the queue's >=10 min cooling rule counts from here

for arm in A4 A1 A6 A3 A5 A2 B2 B5 B3 B6 B1 B4; do
  [ -s $OUT/T${arm[1]}${arm[2]}_nhvx${arm[2]}.analysis.json ] && { say "arm T${arm[1]}${arm[2]}: already done, skipped (resume)"; continue; }
  p=${arm[1]}; n=${arm[2]}; name=T${p}${n}_nhvx${n}
  if [ $(date +%s) -ge $DEADLINE ]; then say "deadline reached: $name and later arms not run"; break; fi
  print "probs $REQ $MODEL npu T${p}${n} $OUT/$name.jsonl" > $OUT/$name.jobs
  say "arm $name env='GGML_HEXAGON_NHVX=$n'"
  ND_LANE_ENV="GGML_HEXAGON_NHVX=$n" DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$name.jobs $LOG
  rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $name: queue rc=$rc; stopping M9-8"; exit 1; }
  if [ -s $OUT/$name.jsonl ]; then
    env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$name.jsonl > $OUT/$name.analysis.json 2>&1
    hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*" $OUT/$name.lane.log | head -1)
    s=$(.venv/bin/python -c "import json; print(list(json.load(open('$OUT/$name.analysis.json')).values())[0]['jitter']['share_bit_identical'])")
    say "$name done: $hw; bit-identical share $s"
  fi
done
env -u PYTHONPATH .venv/bin/python results/nd/m9_threads_sm8750/analysis.py $OUT | tee -a $LOG
say "M9-8 done"
zsh results/nd/run_m9_9.sh

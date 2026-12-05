#!/bin/zsh
# Amendment M9-5 (reports/nd/m9_cause_prereg.md): H-cool (5 single-pass jobs, cooled before each) and H-hot (warm-up, then NHVX=2 with no cooling).
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
OUT=results/nd/m9_temp_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-13 14:00:00' +%s)
M=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; REQ=reports/data/nd_m9_first20.json
while pgrep -f "run_m9_after_s2f3.sh|run_m9_overnight.sh" >/dev/null; do sleep 60; done
say "M9-5 start; board uptime $(adb shell cat /proc/uptime < /dev/null | cut -d' ' -f1) s"
last=$(date +%s)
for p in 1 2 3 4 5; do
  print "probs $REQ $M npu HC$p $OUT/HC_pass$p.jsonl" > $OUT/HC_pass$p.jobs
  say "H-cool pass $p"
  REPS=1 COOL_C=36.0 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/HC_pass$p.jobs $LOG || { say "H-cool pass $p failed"; exit 1; }
  last=$(date +%s)
done
print "probs $REQ $M npu HW $OUT/HH_warmup.jsonl" > $OUT/HH_warmup.jobs
say "H-hot warm-up"
COOL_C=36.0 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/HH_warmup.jobs $LOG || { say "warm-up failed"; exit 1; }
print "probs $REQ $M npu HH $OUT/HH_nhvx2.jsonl" > $OUT/HH_nhvx2.jobs
say "H-hot NHVX=2, no cooling"
ND_LANE_ENV="GGML_HEXAGON_NHVX=2" COOL_C=999 DEADLINE=$DEADLINE LAST_END=0 zsh bench/nd_queue.sh $OUT/HH_nhvx2.jobs $LOG || { say "H-hot failed"; exit 1; }
for f in $OUT/*.jsonl; do env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $f > ${f:r}.analysis.json 2>&1; done
env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/HC_pass*.jsonl > $OUT/HC_pooled.analysis.json 2>&1
say "M9-5 done"

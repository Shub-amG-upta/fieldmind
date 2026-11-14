#!/bin/zsh
# Amendment M9-18: cold-start check on the SM8750, 5 fresh sessions at U4F settings (-ub 4 -fa off, 6 HVX), 3 prompts x 3.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1 REPS=3
OUT=results/nd/m9_coldstart_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REQ=reports/data/nd_m9_first3.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
[[ -z "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]] || { say "a llama-server is running; stop"; exit 1; }
for s in S1 S2 S3 S4 S5; do print "probs $REQ $MODEL npu $s $OUT/$s.jsonl"; done > $OUT/sessions.jobs
say "M9-18 start: 5 sessions, ND_LANE_ARGS='-ub 4 -fa off', REPS=3"
ND_LANE_ARGS="-ub 4 -fa off" DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-14 13:25:00' +%s) LAST_END=$(( $(date +%s) - 600 )) \
  zsh bench/nd_queue.sh $OUT/sessions.jobs $LOG
say "M9-18 done"

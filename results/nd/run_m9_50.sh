#!/bin/zsh
# Amendment M9-50 (E2, "are the differences wrong?"): SM8750, Llama 3.2 3B Q4_0, pinned 99b95488c, the 20 agent prompts
# x 5 on three arms: C (CPU lane), N3 (NPU, GGML_HEXAGON_NHVX=3), N6 (NPU, default 6 threads). Analysis
# bench.nd_reference. Pushes nothing, deletes nothing. Waits for M9-49.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_50.sh > results/nd/m9_50.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_reference_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-19 18:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-50 driver start; waiting for M9-49"
grep -q '^## Amendment M9-50' reports/nd/m9_cause_prereg.md || { say "M9-50 not in the pre-registration; stop"; exit 1; }
while pgrep -f "run_m9_49.sh|run_m9_48.sh|run_m9_47.sh" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done
last=$(( $(date +%s) - 600 ))
for spec in "C cpu 0" "N3 npu 3" "N6 npu 6"; do
  arm=${spec%% *}; rest=${spec#* }; lane=${rest%% *}; thr=${rest#* }
  [ -s $OUT/$arm.jsonl ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  envs=""; [[ $thr == 3 ]] && envs="GGML_HEXAGON_NHVX=3"
  print "probs $REQ $MODEL $lane $arm $OUT/$arm.jsonl 99b95488c" > $OUT/$arm.jobs
  say "arm $arm lane $lane env '$envs'"
  ND_LANE_ENV="$envs" REPS=5 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*" $OUT/$arm.lane.log | head -1); say "$arm done: ${hw:-cpu lane}; rows $(wc -l < $OUT/$arm.jsonl | tr -d ' ')"
done
env -u PYTHONPATH .venv/bin/python -m bench.nd_reference analyse $OUT/C.jsonl $OUT/N3.jsonl $OUT/N6.jsonl > $OUT/result.json 2>&1
say "M9-50 done: $(.venv/bin/python -c 'import json; print(json.load(open("'$OUT'/result.json"))["reading"])' 2>/dev/null)"

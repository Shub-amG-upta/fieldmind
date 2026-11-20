#!/bin/zsh
# Amendment M9-S51 (#33): GSM8K (M8b's 100 questions, 5 passes per session) on the SM8650 at the default 4 threads:
# D (pinned 99b95488c) against W (100 us wait, pin-swait f7a381369). Sessions D_s1, W_s1, W_s2, D_s2, a fresh server
# each. Twin of G's run_m9_41.sh. Waits for M9-S50. Never pushes or deletes anything.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s51.sh > results/nd/m9_s51.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 COOL_C=35.1 ALLOW_ERRORS=1
OUT=results/nd/m9_gsm8k_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_gsm8k100_requests.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; W=/data/local/tmp/llm/nd_m3/pin-swait
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S51 driver start; waiting for M9-S50 and the earlier SM8650 drivers"
grep -q '^## Amendment M9-S51' reports/nd/m9_cause_prereg.md || { say "M9-S51 not in the pre-registration; stop"; exit 1; }
while pgrep -f "run_m9_s4[4-9].sh|run_m9_s50.sh|run_m9_s57.sh" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
v=$(adb shell "LD_LIBRARY_PATH=$W/lib ADSP_LIBRARY_PATH=$W/lib $W/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $v == "commit f7a381369" ]] || { say "W package on the board is not f7a381369 ($v); stop"; exit 1; }
say "W package checked: $v"
last=$(( $(date +%s) - 600 ))
for s in D_s1 W_s1 W_s2 D_s2; do
  [ -s $OUT/$s.jsonl ] && [ $(wc -l < $OUT/$s.jsonl) -ge 500 ] && { say "$s done before, skipped"; continue; }
  case ${s%_*} in D) job="99b95488c";; W) job="f7a381369 $W";; esac
  print "repeat $REQ $MODEL npu ${s#*_} $OUT/$s.jsonl $job" > $OUT/$s.jobs
  REPS=5 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$s.jobs $LOG; last=$(date +%s)
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$s.lane.log | head -1)
  [[ $hw == "hwinfo: threads 4" ]] && say "$s: $hw (valid)" || say "$s: WARNING lane log reads '$hw', not 4 threads"
done
"${PY[@]}" -m bench.nd_gsm8k score $REQ $OUT/D_s1.jsonl $OUT/D_s2.jsonl > $OUT/score_D.json 2>&1
"${PY[@]}" -m bench.nd_gsm8k score $REQ $OUT/W_s1.jsonl $OUT/W_s2.jsonl > $OUT/score_W.json 2>&1
say "M9-S51 done"

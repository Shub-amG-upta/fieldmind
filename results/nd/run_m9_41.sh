#!/bin/zsh
# Amendment M9-41: GSM8K (M8b's 100 questions, 5 passes per session) on the SM8750 at the default (6 threads) and the
# fix (GGML_HEXAGON_NHVX=3). Sessions D_s1, F_s1, F_s2, D_s2, a fresh server each. Waits for M9-40. Never deletes anything.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_41.sh > results/nd/m9_41.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_gsm8k_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_gsm8k100_requests.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-17 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-41 driver start; waiting for M9-40"
grep -q '^## Amendment M9-41' reports/nd/m9_cause_prereg.md || { say "M9-41 not in the pre-registration; stop"; exit 1; }
while pgrep -f "results/nd/run_m9_40.sh" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
last=$(( $(date +%s) - 600 ))
for s in D_s1 F_s1 F_s2 D_s2; do
  case ${s%_*} in D) envs=""; want=6;; F) envs="GGML_HEXAGON_NHVX=3"; want=3;; esac
  print "repeat $REQ $MODEL npu ${s#*_} $OUT/$s.jsonl 99b95488c" > $OUT/$s.jobs
  ND_LANE_ENV="$envs" REPS=5 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$s.jobs $LOG; last=$(date +%s)
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$s.lane.log | head -1)
  [[ $hw == "hwinfo: threads $want" ]] && say "$s: $hw (valid)" || say "$s: WARNING lane log reads '$hw', not $want threads"
done
"${PY[@]}" -m bench.nd_gsm8k score $REQ $OUT/D_s1.jsonl $OUT/D_s2.jsonl > $OUT/score_D.json 2>&1
"${PY[@]}" -m bench.nd_gsm8k score $REQ $OUT/F_s1.jsonl $OUT/F_s2.jsonl > $OUT/score_F.json 2>&1
say "M9-41 done"

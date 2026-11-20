#!/bin/zsh
# Amendment M9-45 (#31): heat against CPU clock speed on the SM8750. 100 us wait build (pin-swait, f7a381369), 6 threads,
# M9-44's 300-call arms. Arms F_c (free clocks, cool start), P_c (CPU pinned, cool start), P_h (pinned, hot start: no
# cooling after P_c), F_h (free, hot start: no cooling after P_h). Clocks are read back after pinning and restored on any
# exit (trap). A sampler logs temperature and clocks every 20 s. Pushes nothing, deletes nothing. Waits for M9-S53/S54.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_45.sh > results/nd/m9_45.out 2>&1 < /dev/null &
# If the driver dies without its trap (kill -9, laptop sleep), restore the clocks by hand:
#   zsh results/nd/pin_clocks.sh restore results/nd/m9_clockheat_sm8750/clocks_saved.txt
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 ALLOW_ERRORS=1
OUT=results/nd/m9_clockheat_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3; F0=1996800; F6=2438400; SAVED=$OUT/clocks_saved.txt
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-19 12:00:00' +%s)
say "M9-45 driver start; waiting for M9-S53 and M9-S54"
grep -q '^## Amendment M9-45' reports/nd/m9_cause_prereg.md || { say "M9-45 not in the pre-registration; stop"; exit 1; }
while pgrep -f "run_m9_s53.sh|run_m9_s54.sh" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
v=$(adb shell "LD_LIBRARY_PATH=$B/pin-swait/lib ADSP_LIBRARY_PATH=$B/pin-swait/lib $B/pin-swait/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $v == "commit f7a381369" ]] || { say "W100 package on the board is not f7a381369 ($v); stop"; exit 1; }
zsh results/nd/pin_clocks.sh save $SAVED >> $LOG || { say "could not read the clocks; stop"; exit 1; }
restore() { zsh results/nd/pin_clocks.sh restore $SAVED >> $LOG 2>&1 && say "clocks restored to the saved values (read back equal)" || say "WARNING: clock restore did not read back equal; check by hand"; }
trap 'restore; touch $OUT/.stop_sampler; exit' INT TERM
trap 'restore; touch $OUT/.stop_sampler' EXIT
last=$(( $(date +%s) - 600 ))
for spec in "F_c free cool" "P_c pin cool" "P_h pin hot" "F_h free hot"; do
  arm=${spec%% *}; rest=${spec#* }; clk=${rest%% *}; start=${rest#* }
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  if [[ $clk == pin ]]; then zsh results/nd/pin_clocks.sh pin $F0 $F6 >> $LOG 2>&1 || { say "arm $arm: pin did not read back; stop"; exit 1; }; say "arm $arm: CPU pinned at $F0 / $F6 kHz (read back equal)"
  else restore; fi
  if [[ $start == hot ]]; then cool_c=200; le=$(( $(date +%s) - 600 )); else cool_c=36.0; le=$last; fi
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl f7a381369 $B/pin-swait" > $OUT/$arm.jobs
  rm -f $OUT/.stop_sampler $OUT/.stop_sampler.heat; zsh results/nd/clock_temp_sampler.sh $OUT/$arm.samples.tsv $OUT/$arm.jsonl $OUT/.stop_sampler &
  say "arm $arm clocks $clk start $start (COOL_C $cool_c)"
  COOL_C=$cool_c REPS=15 DEADLINE=$DEADLINE LAST_END=$le zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  touch $OUT/.stop_sampler
  if [ -e $OUT/.stop_sampler.heat ]; then
    env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.heatstop.analysis.json 2>&1
    say "arm $arm: HEAT STOP (cpu_max_c above ${HEAT_STOP_C:-98.0} C; queue rc=$rc), rows kept: $(wc -l < $OUT/$arm.jsonl | tr -d ' '); no further arm started"; exit 1
  fi
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*" $OUT/$arm.lane.log | head -1); bh=$(grep -m1 -o "build [0-9]* ([0-9a-f]*)" $OUT/$arm.lane.log)
  s=$(env -u PYTHONPATH .venv/bin/python -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_tune import odd_calls
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
o=odd_calls(rows); c=[x['call'] for x in o['odd_calls']]
print('odd', o['odd'], 'of', o['calls'], 'first100', sum(1 for x in c if x<100), 'first', c[0] if c else None, 'failed', sum(r['status']!='ok' for r in rows))")
  t0=$(env -u PYTHONPATH .venv/bin/python -c "import json; print(json.load(open('$OUT/$arm.before.json'))['cpu_max_c'])")
  hotnote=""; [[ $start == hot ]] && { awk "BEGIN{exit !($t0 >= 70)}" && hotnote="hot start ok" || hotnote="NOT HOT (start below 70 C)"; }
  say "$arm done: $hw; $bh; start cpu_max_c $t0 $hotnote; $s"
done
say "M9-45 done"

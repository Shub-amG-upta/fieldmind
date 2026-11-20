#!/bin/zsh
# Amendment M9-44: odd-call rate of the 100 us wait on the SM8750 (W100_a, T3 control, W100_b; 300 calls each).
# Uses pin-swait already on the board (f7a381369) and the pinned package. Pushes nothing, deletes nothing. Waits for M9-S46.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_44.sh > results/nd/m9_44.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_w100rate_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-18 12:00:00' +%s)
say "M9-44 driver start; waiting for M9-S46"
grep -q '^## Amendment M9-44' reports/nd/m9_cause_prereg.md || { say "M9-44 not in the pre-registration; stop"; exit 1; }
while pgrep -f "results/nd/run_m9_s46.sh sm8750" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
v=$(adb shell "LD_LIBRARY_PATH=$B/pin-swait/lib ADSP_LIBRARY_PATH=$B/pin-swait/lib $B/pin-swait/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $v == "commit f7a381369" ]] || { say "W100 package on the board is not f7a381369 ($v); stop"; exit 1; }
last=$(( $(date +%s) - 600 ))
for spec in "W100_a f7a381369 $B/pin-swait 6" "T3 99b95488c - 3" "W100_b f7a381369 $B/pin-swait 6"; do
  arm=${spec%% *}; rest=${spec#* }; build=${rest%% *}; rest=${rest#* }; pkg=${rest%% *}; thr=${rest#* }
  [[ $pkg == - ]] && pkg=""
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  envs=""; [[ $thr == 6 ]] || envs="GGML_HEXAGON_NHVX=$thr"
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $build $pkg" > $OUT/$arm.jobs
  say "arm $arm build $build pkg '${pkg:-pinned}' env '$envs'"
  ND_LANE_ENV="$envs" REPS=15 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*" $OUT/$arm.lane.log | head -1); bh=$(grep -m1 -o "build [0-9]* ([0-9a-f]*)" $OUT/$arm.lane.log)
  s=$(env -u PYTHONPATH .venv/bin/python -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_probs import analyse
from bench.nd_tune import record_hash, odd_calls
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
by={}
for r in rows[2:]:
    if r.get('tokens'): by.setdefault(r['id'],set()).add(record_hash(r['tokens']))
o=odd_calls(rows)
print(list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'], 'varying', sum(len(v)>1 for v in by.values()), 'odd', o['odd'], 'of', o['calls'], 'failed', sum(r['status']!='ok' for r in rows))")
  say "$arm done: $hw; $bh; share, prompts varying, odd calls, failed: $s"
done
say "M9-44 done"

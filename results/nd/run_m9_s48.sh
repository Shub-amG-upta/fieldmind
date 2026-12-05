#!/bin/zsh
# Amendment M9-S48 (#28): micro-batch 4 against 5 (the HMX switch) on the SM8650, twin of M9-37 (Gagan's run_m9_37.sh
# with the SM8650 serial, cooling, board check and wait list). Pinned build, server-argument arms; no build. Never deletes anything.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 COOL_C=35.1 ALLOW_ERRORS=1
OUT=results/nd/m9_hmxswitch_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-18 12:00:00' +%s)
say "M9-S48 driver start (SM8650); waiting for M9-S44, M9-S45b, M9-S46"
grep -q '^## Amendment M9-S48' reports/nd/m9_cause_prereg.md || { say "M9-S48 not in the pre-registration; stop"; exit 1; }
while pgrep -f "run_m9_s44.sh|run_m9_s45.sh|run_m9_s46.sh" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc, not SM8650; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
last=$(date +%s)
for arm in UB4_a UB5_a UB5_b UB4_b; do
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  case $arm in UB4_*) args="-ub 4";; UB5_*) args="-ub 5";; esac
  build=99b95488c; pkg=""
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $build $pkg" > $OUT/$arm.jobs
  say "arm $arm build $build args '$args'"
  ND_LANE_ARGS="$args" DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; arm failed, continuing"; continue; }
  env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw="$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*" $OUT/$arm.lane.log | head -1); $(grep -o "n_ubatch *= *[0-9]*" $OUT/$arm.lane.log | head -1)"
  bh=$(grep -m1 -o "build [0-9]* ([0-9a-f]*)" $OUT/$arm.lane.log)
  s=$(env -u PYTHONPATH .venv/bin/python -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_probs import analyse
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
print(list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'])")
  say "$arm done: $hw; $bh; primary share $s"
done
say "M9-S48 done"

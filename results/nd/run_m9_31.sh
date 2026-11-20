#!/bin/zsh
# Amendment M9-31: op fusion off (FU0) and op batch 1 (OB1), pinned build, with the pinned control, SM8750. Env-only arms; no build.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_fusion_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-15 20:00:00' +%s)
say "M9-31 driver start; waiting for M9-30"
grep -q '^## Amendment M9-31' reports/nd/m9_cause_prereg.md || { say "M9-31 not in the pre-registration; stop"; exit 1; }
while pgrep -f "results/nd/run_m9_30.sh" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
last=$(date +%s)
for arm in FU0_a OB1_a B0_a B0_b OB1_b FU0_b; do
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  case $arm in FU0_*) envs="GGML_HEXAGON_OPFUSION=0";; OB1_*) envs="GGML_HEXAGON_OPBATCH=1";; B0_*) envs="";; esac
  build=99b95488c; pkg=""
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $build $pkg" > $OUT/$arm.jobs
  say "arm $arm build $build env '$envs'"
  ND_LANE_ENV="$envs" DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; arm failed, continuing"; continue; }
  env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw="$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*" $OUT/$arm.lane.log | head -1); $(grep -o "n-ops [0-9]*" $OUT/$arm.lane.log | head -1)"
  bh=$(grep -m1 -o "build [0-9]* ([0-9a-f]*)" $OUT/$arm.lane.log)
  s=$(env -u PYTHONPATH .venv/bin/python -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_probs import analyse
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
print(list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'])")
  say "$arm done: $hw; $bh; primary share $s"
done
say "M9-31 done"

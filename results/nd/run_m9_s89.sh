#!/bin/zsh
# Amendment M9-S89 (no-build fallback): the 3-thread fix (pinned 99b95488c, GGML_HEXAGON_NHVX=3), 300 calls per arm,
# T_a T_b, 20 prompts x 15, date pinned (ND_DATE_STRING), SM8750. No push, no deletion.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s89.sh sm8750 > results/nd/m9_s89_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-}
case $CHIP in
  sm8750) export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0; DEF=6; V=v79
          WAIT_FOR="run_m9_s86.sh" ;;   # after M9-S86
  *) echo "usage: run_m9_s83.sh sm8650|sm8750"; exit 2 ;;
esac
export ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
OUT=results/nd/m9_t3long_$CHIP; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-19 19:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S89 driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S89' reports/nd/m9_cause_prereg.md || { say "M9-S89 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
last=$(( $(date +%s) - 600 ))
for spec in "T_a t3" "T_b t3"; do
  arm=${spec%% *}; v=${spec#* }
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  if [[ $v == pin || $v == t3 ]]; then print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl 99b95488c" > $OUT/$arm.jobs
  else print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $LC $P" > $OUT/$arm.jobs; fi
  say "arm $arm build ${v}"
  envs=""; [[ $v == ls ]] && envs="ND_HMX_NHVX=3"; [[ $v == t3 ]] && envs="GGML_HEXAGON_NHVX=3"
  say "$arm env '$envs'"
  ND_LANE_ENV="$envs" REPS=15 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  "${PY[@]}" -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1)
  [[ $hw == "hwinfo: threads $DEF" ]] || say "$arm: thread count not $DEF ($hw): arm not valid"
  n=$(grep -c "\"date_string\": \"$ND_DATE_STRING\"\|$ND_DATE_STRING" $OUT/$arm.jsonl); say "$arm: rows carrying the pinned date: $n"
  s=$("${PY[@]}" -c "
import json,sys,statistics; sys.path.insert(0,'.')
from bench.nd_probs import analyse
from bench.nd_tune import record_hash, odd_calls
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
by={}
for r in rows[2:]:
    if r.get('tokens'): by.setdefault(r['id'],set()).add(record_hash(r['tokens']))
lat=[r['latency_ms'] for r in rows if r.get('latency_ms')]
print('share', list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'], 'varying', sum(len(v)>1 for v in by.values()), 'odd', odd_calls(rows)['odd'], 'failed', sum(r['status']!='ok' for r in rows), 'at', sum('@' in (r.get('reply') or '') for r in rows), 'median_s', round(statistics.median(lat)/1000,3) if lat else None)")
  say "$arm done: $hw; $s"
done
say "M9-S89 done"

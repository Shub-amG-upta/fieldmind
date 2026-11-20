#!/bin/zsh
# Amendment M9-S72: Llama 3.2 3B Q8_0 on the NPU lane, default (6 HVX threads) vs 3 threads, the pinned build
# (99b95488c), 20 agent prompts x 5 per arm: D_a, T_a, T_b, D_b. SM8750 only:
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s72.sh > results/nd/m9_s72_sm8750.out 2>&1 < /dev/null &
# The model is already on the board (bench.board start checks its sha256). Pushes nothing, deletes nothing.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_q8_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q8_0-pure.gguf
PY=(env -u PYTHONPATH .venv/bin/python)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-19 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S72 driver start (sm8750)"
grep -q '^## Amendment M9-S72' reports/nd/m9_cause_prereg.md || { say "M9-S72 not in the pre-registration; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "sm8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
last=$(( $(date +%s) - 600 ))
for spec in "D_a -" "T_a 3" "T_b 3" "D_b -"; do
  arm=${spec%% *}; nt=${spec#* }
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  pgrep -f "run_m9_s[0-9]*\.sh sm8750" > /dev/null && { say "another SM8750 driver is running; stop before $arm"; exit 1; }
  while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run nd_litert_runner < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done
  envs=""; [[ $nt == - ]] || envs="GGML_HEXAGON_NHVX=$nt"
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl 99b95488c" > $OUT/$arm.jobs
  say "arm $arm env '$envs'"
  ND_LANE_ENV="$envs" REPS=5 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  "${PY[@]}" -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*" $OUT/$arm.lane.log | head -1)
  off=$(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/$arm.lane.log | head -1)
  s=$("${PY[@]}" -m bench.nd_stats one $OUT/$arm.jsonl | .venv/bin/python -c "import json,sys; d=json.load(sys.stdin); print('calls',d['calls'],'odd',d['odd'],'prompts varying',d['prompts_varying'],'failed',d['failed'])")
  sh=$("${PY[@]}" -c "import json; d=json.load(open('$OUT/$arm.analysis.json')); print(list(d.values())[0]['jitter']['share_bit_identical'])" 2>/dev/null)
  say "$arm done: $hw; ${off:-no offload line}; share $sh; $s"
done
say "M9-S72 done (sm8750)"

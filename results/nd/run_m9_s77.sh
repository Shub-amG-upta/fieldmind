#!/bin/zsh
# Amendment M9-S77 (SM8650 twin of M9-S76): Llama 3.2 3B Q4_0 on the NPU lane, default (4 HVX threads) vs 1 thread, the pinned build
# (99b95488c), 100 agent prompts x 3 per arm: D_a, T_a, T_b, D_b. SM8650 (S), after M9-S69:
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s77.sh > results/nd/m9_s77_sm8650.out 2>&1 < /dev/null &
# The model is already on the board (bench.board start checks its sha256). Pushes nothing, deletes nothing.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 COOL_C=35.1 ALLOW_ERRORS=1
OUT=results/nd/m9_req100_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
REQ=reports/data/nd_requests.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
PY=(env -u PYTHONPATH .venv/bin/python)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-19 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S77 driver start (sm8650)"
grep -q '^## Amendment M9-S77' reports/nd/m9_cause_prereg.md || { say "M9-S77 not in the pre-registration; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "sm8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while pgrep -f "run_m9_s69.sh|run_m9_s75.sh|run_m9_s71.sh" > /dev/null; do sleep 60; done
last=$(( $(date +%s) - 600 ))
for spec in "D_a -" "T_a 1" "T_b 1" "D_b -"; do
  arm=${spec%% *}; nt=${spec#* }
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run nd_litert_runner < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done
  envs=""; [[ $nt == - ]] || envs="GGML_HEXAGON_NHVX=$nt"
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl 99b95488c" > $OUT/$arm.jobs
  say "arm $arm env '$envs'"
  ND_LANE_ENV="$envs" REPS=3 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  "${PY[@]}" -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*" $OUT/$arm.lane.log | head -1)
  off=$(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/$arm.lane.log | head -1)
  s=$("${PY[@]}" -m bench.nd_stats one $OUT/$arm.jsonl | .venv/bin/python -c "import json,sys; d=json.load(sys.stdin); print('calls',d['calls'],'odd',d['odd'],'prompts varying',d['prompts_varying'],'failed',d['failed'])")
  sh=$("${PY[@]}" -c "import json; d=json.load(open('$OUT/$arm.analysis.json')); print(list(d.values())[0]['jitter']['share_bit_identical'])" 2>/dev/null)
  say "$arm done: $hw; ${off:-no offload line}; share $sh; $s"
done
say "M9-S77 done (sm8650)"

#!/bin/zsh
# Amendment M9-S64 (#59): llama.cpp on the Adreno GPU (OpenCL) and on the CPU, the same pinned build (99b95488c) and model
# as the NPU runs, 20 agent prompts x 5 per arm: G_a (gpu lane), C_a (cpu lane), C_b, G_b. One board per call:
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s64.sh sm8650|sm8750 > results/nd/m9_s64_<chip>.out 2>&1 < /dev/null &
# Waits for the drivers queued before it on that board, by exact name (no pattern that could match a driver that waits for
# this one). Pushes nothing, deletes nothing. If the gpu lane does not start, it stops before any counted call.
set -u
cd "${0:A:h}/../.."
CHIP=${1:?usage: run_m9_s64.sh sm8650|sm8750}
case $CHIP in
  sm8650) export ANDROID_SERIAL=ab8f6592 COOL_C=35.1
          WAIT_FOR="run_probe_m9_s47.sh|run_m9_s61.sh|run_m9_s58.sh|run_m9_s63.sh|run_m9_s67.sh|run_m9_s69.sh" ;;
  sm8750) export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0
          WAIT_FOR="run_m9_s61.sh|run_m9_s63.sh|run_m9_s67.sh" ;;   # SM8750 order: S64 before S69
  *) echo "usage: run_m9_s64.sh sm8650|sm8750"; exit 2 ;;
esac
export ALLOW_ERRORS=1
OUT=results/nd/m9_gpucpu_$CHIP; mkdir -p $OUT; LOG=$OUT/m9.log
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
PY=(env -u PYTHONPATH .venv/bin/python)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S64 driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S64' reports/nd/m9_cause_prereg.md || { say "M9-S64 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done
# smoke: the gpu lane starts and offloads every layer, or nothing is run
"${PY[@]}" -m bench.board start gpu $MODEL < /dev/null > $OUT/smoke.start.txt 2>&1; rc=$?
"${PY[@]}" -m bench.board log gpu < /dev/null > $OUT/smoke.lane.log 2>&1
"${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1
off=$(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/smoke.lane.log | head -1); dev=$(grep -c -i 'opencl' $OUT/smoke.lane.log)
say "gpu smoke: start rc $rc; $off; OpenCL lines $dev"
n=${${off#offloaded }%%/*}; tot=${${off#*/}%% *}
[[ $rc -eq 0 && -n $off && $n == $tot && $dev -gt 0 ]] || { say "gpu lane did not start or did not offload every layer; stop before any counted call"; exit 1; }
last=$(( $(date +%s) - 600 ))
for spec in "G_a gpu" "C_a cpu" "C_b cpu" "G_b gpu"; do
  arm=${spec%% *}; lane=${spec#* }
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  print "probs $REQ $MODEL $lane $arm $OUT/$arm.jsonl 99b95488c" > $OUT/$arm.jobs
  say "arm $arm lane $lane"
  REPS=5 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  "${PY[@]}" -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  off=$(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/$arm.lane.log | head -1)
  s=$("${PY[@]}" -m bench.nd_stats one $OUT/$arm.jsonl | .venv/bin/python -c "import json,sys; d=json.load(sys.stdin); print('calls',d['calls'],'odd',d['odd'],'prompts varying',d['prompts_varying'],'failed',d['failed'])")
  sh=$("${PY[@]}" -c "import json; d=json.load(open('$OUT/$arm.analysis.json')); print(list(d.values())[0]['jitter']['share_bit_identical'])" 2>/dev/null)
  say "$arm done ($lane): ${off:-no offload line}; share $sh; $s"
done
say "M9-S64 done ($CHIP)"

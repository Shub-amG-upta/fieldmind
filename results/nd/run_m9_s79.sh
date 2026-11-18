#!/bin/zsh
# Amendment M9-S79: Phi-3.5-mini-instruct at -c 2048 (Q4_0 pure, pinned recipe) on the NPU lane, pinned 99b95488c,
# 20 agent prompts x 5 per arm. SM8750: D_a T_a T_b D_b (T = 3 threads). SM8650: D_a T_a W_a W_b T_b D_b (T = 1 thread,
# W = the 100 us wait build pin-swait f7a381369 at 4 threads, already in the SM8650's nd_m3 folder from M9-53).
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s79.sh sm8650|sm8750 > results/nd/m9_s74_<chip>.out 2>&1 < /dev/null &
# The model must already be on the board and in bench.board.CANDIDATES (bench.board start checks its sha256).
# Pushes nothing, deletes nothing.
set -u
cd "${0:A:h}/../.."
CHIP=${1:?usage: run_m9_s79.sh sm8650|sm8750}
MODEL=${PHI_MODEL:-Phi-3.5-mini-instruct-Q4_0-pure-embq8.gguf}
case $CHIP in
  sm8650) export ANDROID_SERIAL=ab8f6592 COOL_C=35.1
          WAIT_FOR="run_probe_m9_s47.sh|run_m9_s61.sh|run_m9_s58.sh|run_m9_s63.sh|run_m9_s67.sh|run_m9_s64.sh|run_m9_s65.sh|run_m9_s68.sh"   # S 14:54: after #57 only; s56 / s69 wait for this one
          ARMS=("D_a -" "T_a 1" "W_a w" "W_b w" "T_b 1" "D_b -") ;;
  sm8750) export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0
          WAIT_FOR="run_m9_s78.sh"   # after M9-S78; #63 handled per arm (no mutual wait)
          ARMS=("D_a -" "T_a 3" "T_b 3" "D_b -") ;;
  *) echo "usage: run_m9_s79.sh sm8650|sm8750"; exit 2 ;;
esac
export ALLOW_ERRORS=1
OUT=results/nd/m9_phi2048_$CHIP; mkdir -p $OUT; LOG=$OUT/m9.log
REQ=reports/data/nd_m9_first20.json; WB=/data/local/tmp/llm/nd_m3/pin-swait; WC=f7a381369
PY=(env -u PYTHONPATH .venv/bin/python)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S79 driver start ($CHIP, $MODEL); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S79' reports/nd/m9_cause_prereg.md || { say "M9-S79 not in the pre-registration; stop"; exit 1; }
"${PY[@]}" -c "import bench.board as b, sys; sys.exit(0 if '$MODEL' in b.CANDIDATES else 1)" || { say "$MODEL not in bench.board.CANDIDATES; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
adb shell ls /data/local/tmp/llm/$MODEL < /dev/null > /dev/null 2>&1 || { say "$MODEL is not on the board; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run nd_litert_runner < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done
last=$(( $(date +%s) - 600 ))
for spec in "${ARMS[@]}"; do
  pgrep -f "run_m9_s71.sh|run_m9_s66.sh" > /dev/null && { say "#63 / #66 driver running: stop before $spec, resume later"; exit 0; }
  arm=${spec%% *}; nt=${spec#* }
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  envs=""; build="99b95488c"; extra=""
  [[ $nt == - || $nt == w ]] || envs="GGML_HEXAGON_NHVX=$nt"
  [[ $nt == w ]] && { build=$WC; extra=" $WB"; }
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $build$extra" > $OUT/$arm.jobs
  say "arm $arm env '$envs' build $build"
  ND_LANE_ENV="$envs" ND_LANE_ARGS="-c 2048" REPS=5 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  "${PY[@]}" -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*" $OUT/$arm.lane.log | head -1)
  off=$(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/$arm.lane.log | head -1)
  s=$("${PY[@]}" -m bench.nd_stats one $OUT/$arm.jsonl | .venv/bin/python -c "import json,sys; d=json.load(sys.stdin); print('calls',d['calls'],'odd',d['odd'],'prompts varying',d['prompts_varying'],'failed',d['failed'])")
  sh=$("${PY[@]}" -c "import json; d=json.load(open('$OUT/$arm.analysis.json')); print(list(d.values())[0]['jitter']['share_bit_identical'])" 2>/dev/null)
  ctx=$(grep -o "n_ctx[a-z_]* *= *[0-9]*" $OUT/$arm.lane.log | head -1)
  say "$arm done: $hw; ${off:-no offload line}; ${ctx:-no n_ctx line}; share $sh; $s"
done
say "M9-S79 done ($CHIP)"

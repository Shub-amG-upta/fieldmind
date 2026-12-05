#!/bin/zsh
# nd m9 amendments M9-2 (Qwen3, 20 prompts) and M9-3 (Llama, 100 prompts) on the SM8750 (reports/nd/m9_cause_prereg.md).
# Model swaps (rm and push) are done by hand before each phase, not by this script: PHASE=qwen3 or PHASE=llama100.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
export COOL_C=36.0
PHASE=$1
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-13 14:00:00' +%s)   # amendment M9-4
if [ $PHASE = qwen3 ]; then
  OUT=results/nd/m9_qwen3_sm8750; MODEL=Qwen3-1.7B-Q4_0-pure-embq8.gguf; REQ=reports/data/nd_m9_first20.json
  ARMS=("QB0_baseline||" "QB1_nhvx1|GGML_HEXAGON_NHVX=1|" "QB6_nhvx2|GGML_HEXAGON_NHVX=2|" "QB0b_baseline_again||"
        "QB5_mm_select1|GGML_HEXAGON_MM_SELECT=1|" "QB3_fa_off||-fa off")
else
  OUT=results/nd/m9_llama100_sm8750; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; REQ=reports/data/nd_requests.json
  ARMS=("LB0_baseline||" "LB6_nhvx2|GGML_HEXAGON_NHVX=2|" "LB1_nhvx1|GGML_HEXAGON_NHVX=1|" "LB0b_baseline_again||")
fi
mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "phase $PHASE start, model $MODEL, board uptime $(adb shell cat /proc/uptime | cut -d' ' -f1) s"
[[ -n "$(adb shell pidof llama-server | tr -d '\r')" ]] && { say "llama-server already running on the board; not starting"; exit 1; }
last=$(date +%s)
for a in $ARMS; do
  name=${a%%|*}; rest=${a#*|}; envs=${rest%%|*}; args=${rest#*|}
  if [ $(date +%s) -ge $DEADLINE ]; then say "deadline reached: $name and later arms not run"; break; fi
  print "probs $REQ $MODEL npu ${name%%_*} $OUT/$name.jsonl" > $OUT/$name.jobs
  say "arm $name env='$envs' args='$args'"
  ND_LANE_ENV="$envs" ND_LANE_ARGS="$args" DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$name.jobs $LOG
  rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $name: queue rc=$rc; stopping"; exit 1; }
  [ -s $OUT/$name.jsonl ] && env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$name.jsonl > $OUT/$name.analysis.json 2>&1
done
say "phase $PHASE done"

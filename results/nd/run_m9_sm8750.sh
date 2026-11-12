#!/bin/zsh
# nd module 9 on the SM8750 (reports/nd/m9_cause_prereg.md, amendment M9-1): one Hexagon backend setting per arm, word-probability probe.
# 1. wait until m6 is completely finished: no m6 driver, no benchmark run, and no llama-server on the board for 5 min
#    in a row (the other session may still rerun dev_B03 with --again)
# 2. run the arms in priority order through bench/nd_queue.sh (unchanged), one jobs file each, with ND_LANE_ENV /
#    ND_LANE_ARGS for bench.board start. Before every arm: the board must be free again (no llama-server).
# 3. no arm starts after DEADLINE (20:30 laptop time)
# Run from the repo root: nohup caffeinate -dimsu zsh results/nd/run_m9.sh > results/nd/m9_cause/driver.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
OUT=results/nd/m9_cause_sm8750; mkdir -p $OUT
LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-13 09:00:00' +%s)
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
REQ=reports/data/nd_m9_first20.json

board_busy() {   # 0 = busy: an m6 process on the laptop or a llama-server on the board
  pgrep -f "^zsh results/nd/run_m6|scripts/benchmark\.sh|bench/benchmark\.py" >/dev/null && return 0
  [[ -n "$(adb shell pidof llama-server 2>/dev/null | tr -d '\r')" ]] && return 0
  return 1
}
wait_free() {
  local free=0
  while [ $free -lt 5 ]; do
    if board_busy; then free=0; else free=$((free + 1)); fi
    sleep 60
  done
}

say "m9 SM8750 driver start (serial $ANDROID_SERIAL); waiting for the board to be idle for 5 min"
wait_free
say "board idle; m9 begins (board uptime $(adb shell cat /proc/uptime | cut -d' ' -f1) s)"
last=$(date +%s)   # the cooling rule counts 10 min from here

ARMS=(
  "B0_baseline||"
  "B1_nhvx1|GGML_HEXAGON_NHVX=1|"
  "B3_fa_off||-fa off"
  "B0b_baseline_again||"
  "B5_mm_select1|GGML_HEXAGON_MM_SELECT=1|"
  "B6_nhvx2|GGML_HEXAGON_NHVX=2|"
  "B2_nhmx0|GGML_HEXAGON_NHMX=0|"
  "B4_fa_select1|GGML_HEXAGON_FA_SELECT=1|"
)
export COOL_C=36.0   # amendment M9-1: SM8750 idles at 34.6-35.7 degC
for a in $ARMS; do
  name=${a%%|*}; rest=${a#*|}; envs=${rest%%|*}; args=${rest#*|}
  if [ $(date +%s) -ge $DEADLINE ]; then say "deadline reached: $name and later arms not run"; break; fi
  if board_busy; then say "board busy before $name; waiting until idle"; wait_free; fi
  print "probs $REQ $MODEL npu ${name%%_*} $OUT/$name.jsonl" > $OUT/$name.jobs
  say "arm $name env='$envs' args='$args'"
  ND_LANE_ENV="$envs" ND_LANE_ARGS="$args" DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$name.jobs $LOG
  rc=$?
  last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $name: queue rc=$rc; stopping m9"; exit 1; }
  [ -s $OUT/$name.jsonl ] && env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$name.jsonl > $OUT/$name.analysis.json 2>&1
done
say "m9 driver done"

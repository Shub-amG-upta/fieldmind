#!/bin/zsh
# Fuel-gauge readings on the SM8650, method of reports/nd/energy_fuelgauge_prereg.md unchanged (M9-S34, M9-S36:
# run_energy2_sm8750.sh with the SM8650 serial, the SM8650 cooling rule 35.1 C, and the board check).
# Usage: run_energy2_sm8750.sh OUT_DIR TAG "name|lane|env|pkg" ...   (env and pkg may be empty; 60 calls per arm)
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592
OUT=$1; TAG=$2; shift 2; mkdir -p $OUT; LOG=$OUT/run.log; D=/data/local/tmp/llm/energy
# Optional (M9-S144..S151, 22 Nov; unset = the M9-34 / M9-36 behaviour, unchanged): ENERGY_REQ (requests file), ENERGY_REPS (passes),
# ENERGY_CLIENT (probs = bench.nd_probs on prompt text; stress = bench.nd_stress on saved token ids), WAIT_FOR (driver names to wait for).
REQ=${ENERGY_REQ:-reports/data/nd_m9_first20.json}; REPS=${ENERGY_REPS:-3}; CLIENT=${ENERGY_CLIENT:-probs}; WAIT_FOR=${WAIT_FOR:-none-xyz}
cp results/nd/energy_fuelgauge_sm8750/fg_log.sh $OUT/fg_log.sh
PY=(env -u PYTHONPATH .venv/bin/python)
MODEL=${ENERGY_MODEL:-Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf}   # M9-S180: optional model override; unset = the 3B, unchanged
typeset -A PORT=(npu 8080 cpu 8081)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
lt() { python3 -c 'import time; print(f"{time.time():.3f}")'; }
sync_clock() {   # prints laptop_before,board_uptime,laptop_after
  local a b c; a=$(lt); b=$(adb shell cat /proc/uptime < /dev/null | tr -d '\r' | cut -d' ' -f1); c=$(lt); echo "$a,$b,$c"
}
cool() {
  while true; do
    c=$("${PY[@]}" -m bench.board temp 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])')
    now=$(date +%s); echo "$(date '+%F %T') cool cpu_max_c=$c waited=$((now-$1))s" >> $LOG
    if [[ $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= 35.1)}"; then return; fi
    sleep 30
  done
}
say "$TAG energy driver start (requests $REQ, reps $REPS, client $CLIENT); waiting for: $WAIT_FOR"
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc, not SM8650; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
adb shell mkdir -p $D < /dev/null; adb push $OUT/fg_log.sh $D/ < /dev/null | tail -1
[[ "$(adb shell sha256sum $D/fg_log.sh < /dev/null | cut -d' ' -f1)" == "$(shasum -a 256 $OUT/fg_log.sh | cut -d' ' -f1)" ]] || { say "logger push: sha256 mismatch; stop"; exit 1; }
[[ "$(adb shell su 0 id -u < /dev/null | tr -d '\r')" == 0 ]] || { say "su 0 not available; stop"; exit 1; }
last=$(( $(date +%s) - 600 ))
for spec in "$@"; do
  arm=${spec%%|*}; r=${spec#*|}; lane=${r%%|*}; r=${r#*|}; envs=${r%%|*}; pkg=${r#*|}
  [ -s $OUT/$arm.json ] && { say "arm $arm done before, skipped"; continue; }
  cool $last
  "${PY[@]}" -m bench.board temp > $OUT/$arm.before.json
  ND_LANE_ENV="$envs" "${PY[@]}" -m bench.board start $lane $MODEL ${pkg:-} > $OUT/$arm.start.txt 2>&1 || { say "start failed $arm"; exit 1; }
  say "arm $arm lane $lane env '$envs' pkg '${pkg:-pinned}': warm-up"
  "${PY[@]}" -m bench.nd_probs run reports/data/nd_m9_first3.json --url http://localhost:${PORT[$lane]} --lane $lane \
     --model $MODEL --build 99b95488c --session $arm-warm --reps 1 --out $OUT/$arm.warmup.jsonl > $OUT/$arm.warmup.txt 2>&1 < /dev/null
  s1=$(sync_clock)
  adb shell "su 0 sh -c 'nohup sh $D/fg_log.sh $D/$arm.csv $D/$arm.stop > /dev/null 2>&1 &'" < /dev/null
  sleep 1; i0=$(lt); sleep 30; c0=$(lt)
  say "arm $arm: calls"
  if [[ $CLIENT == stress ]]; then
    "${PY[@]}" -m bench.nd_stress run $REQ --url http://localhost:${PORT[$lane]} --lane $lane --session $arm --reps $REPS \
       --out $OUT/$arm.jsonl > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
  else
    "${PY[@]}" -m bench.nd_probs run $REQ --url http://localhost:${PORT[$lane]} --lane $lane \
       --model $MODEL --build ${${pkg:t}:-99b95488c} --session $arm --reps $REPS --out $OUT/$arm.jsonl > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
  fi
  c1=$(lt); sleep 30; i1=$(lt)
  adb shell "su 0 sh -c 'touch $D/$arm.stop'" < /dev/null; sleep 1
  s2=$(sync_clock)
  adb pull $D/$arm.csv $OUT/$arm.csv < /dev/null | tail -1
  "${PY[@]}" -m bench.board temp > $OUT/$arm.after.json
  "${PY[@]}" -m bench.board log $lane > $OUT/$arm.lane.log 2>&1
  "${PY[@]}" -m bench.board stop > /dev/null; last=$(date +%s)
  print "{\"arm\":\"$arm\",\"lane\":\"$lane\",\"env\":\"$envs\",\"pkg\":\"${pkg:-pinned}\",\"client_rc\":$rc,\"idle0\":[$i0,$c0],\"calls\":[$c0,$c1],\"idle1\":[$c1,$i1],\"sync_start\":\"$s1\",\"sync_end\":\"$s2\"}" > $OUT/$arm.json
  say "arm $arm done rc=$rc rows=$(wc -l < $OUT/$arm.jsonl) samples=$(wc -l < $OUT/$arm.csv)"
done
say "$TAG energy done"

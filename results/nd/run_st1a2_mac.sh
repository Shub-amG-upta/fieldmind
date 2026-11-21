#!/bin/zsh
# ST-1a2 (Amendment ST-1a2 + runner notes): the Apple Neural Engine at maximum stress on G's 24 GB Mac. No board.
# Arms, order fixed, >= 10 min idle with no load between arms:
#   C_a  3B cool   20 x 15, cap 60
#   H    3B hot    20 x 30, cap 60
#   P    3B hot    two runner processes at once, 20 x 15 each, prompt lists offset by 10 (P_1, P_2)
#   L    3B hot    20 x 75 = 1,500, cap 60
#   A    3B hot    20 x 15, cap = min(400, context - longest prompt) = 209 (all 20 prompts fit)
#   H1   1B hot    20 x 30, cap 60
#   C_b  3B cool   20 x 15, cap 60
# Heat ("hot" arms): `yes` on every CPU core + llama.cpp Metal (-ngl 99, Qwen2.5-3B Q4_0, a different model) generating
# 512-token answers non-stop; started 10 min before the arm, stopped at its end. No root, so thermal state comes from
# `pmset -g therm` (the runner, every 12 calls); `sudo powermetrics` is not available ("no thermal reading").
# Resumes: an arm whose file(s) already hold the full row count is skipped; a partial file stops the driver.
#   nohup caffeinate -dimsu zsh results/nd/run_st1a2_mac.sh > results/nd/st1a2_mac.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
V=~/fieldmind-build/venv-coreml313/bin/python
M3=~/fieldmind-build/anemll_models/llama32_3b_ctx1024_0.2.0
M1=~/fieldmind-build/anemll_models/llama32_1b_ctx1024_0.3.4
O=results/nd/st1a2_mac; P=$O/prompt_ids.json; LOG=$O/run.log; mkdir -p $O
LS=~/fieldmind-build/llama.cpp/build-host/bin/llama-server; GG=~/fieldmind-build/gguf/Qwen2.5-3B-Instruct-Q4_0-pure-embq8.gguf
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
grep -q "ST-1a2 runner notes" reports/nd/m9_cause_prereg.md || { say "ST-1a2 runner notes not in the pre-registration; stop"; exit 1; }
[ -s $P ] || { say "no $P; stop"; exit 1; }
run_arm() {   # model session reps cap out [offset]
  PYTHONPATH=. $V bench/nd_ane_llm.py run $1 $P --session $2 --reps $3 --cap $4 --out $5 --offset ${6:-0} >> $LOG 2>&1
}
heat_pids=()
heat_on() {
  for i in $(seq 1 $(sysctl -n hw.ncpu)); do yes > /dev/null & heat_pids+=($!); done
  $LS -m $GG --host 127.0.0.1 --port 8099 -c 4096 -np 1 -ngl 99 --cache-ram 0 > $O/gpu_server.log 2>&1 & heat_pids+=($!)
  for _ in $(seq 1 60); do curl -s -o /dev/null http://127.0.0.1:8099/health && break; sleep 2; done
  ( while true; do curl -s -o /dev/null -X POST http://127.0.0.1:8099/completion -H 'Content-Type: application/json' \
      -d '{"prompt":"Write a long, detailed technical essay about steam boilers, drum level control and combustion.","n_predict":512,"cache_prompt":false,"temperature":0}'; \
      echo x >> $O/gpu_calls.txt; done ) & heat_pids+=($!)
  say "heat on: ${#heat_pids} processes (yes x $(sysctl -n hw.ncpu), Metal llama-server, client loop); warming 10 min"
  sleep 600
}
heat_off() {
  for p in $heat_pids; do pkill -P $p 2>/dev/null; kill $p 2>/dev/null; done; wait $heat_pids 2>/dev/null; heat_pids=()
  pkill -f "llama-server -m $GG" 2>/dev/null; pkill -x yes 2>/dev/null
  say "heat off; GPU completions so far: $(wc -l < $O/gpu_calls.txt 2>/dev/null || echo 0)"
}
trap 'heat_off; exit 1' INT TERM
done_rows() { [ -s $1 ] && wc -l < $1 || echo 0; }
say "ST-1a2 driver start"
first=1
#    arm  model reps cap hot
for spec in "C_a 3 15 60 0" "H 3 30 60 1" "P 3 15 60 1" "L 3 75 60 1" "A 3 15 209 1" "H1 1 30 60 1" "C_b 3 15 60 0"; do
  set -- ${=spec}; arm=$1; mdl=$2; reps=$3; cap=$4; hot=$5; want=$((reps * 20))
  [[ $mdl == 3 ]] && M=$M3 || M=$M1
  if [[ $arm == P ]]; then
    if [ $(done_rows $O/P_1.jsonl) -ge $want ] && [ $(done_rows $O/P_2.jsonl) -ge $want ]; then say "arm P done before, skipped"; continue; fi
    { [ -s $O/P_1.jsonl ] || [ -s $O/P_2.jsonl ]; } && { say "arm P has a partial file; stop (no silent rerun)"; exit 1; }
  else
    if [ $(done_rows $O/$arm.jsonl) -ge $want ]; then say "arm $arm done before, skipped"; continue; fi
    [ -s $O/$arm.jsonl ] && { say "arm $arm has a partial file ($(done_rows $O/$arm.jsonl) rows); stop (no silent rerun)"; exit 1; }
  fi
  [ $first -eq 0 ] && { say "idle 10 min (no load)"; sleep 600; }
  first=0
  [ $hot -eq 1 ] && heat_on
  say "arm $arm start: model ${mdl}B reps $reps cap $cap hot $hot"
  if [[ $arm == P ]]; then
    run_arm $M P_1 $reps $cap $O/P_1.jsonl 0 & p1=$!
    run_arm $M P_2 $reps $cap $O/P_2.jsonl 10 & p2=$!
    wait $p1; r1=$?; wait $p2; r2=$?; rc=$(( r1 + r2 ))
    say "arm P end rc=$rc rows=$(done_rows $O/P_1.jsonl)+$(done_rows $O/P_2.jsonl)"
  else
    run_arm $M $arm $reps $cap $O/$arm.jsonl; rc=$?
    say "arm $arm end rc=$rc rows=$(done_rows $O/$arm.jsonl)"
  fi
  [ $hot -eq 1 ] && heat_off
  [ $rc -eq 0 ] || { say "arm $arm failed; stop (reported, not rerun)"; exit 1; }
done
say "ST-1a2 done"

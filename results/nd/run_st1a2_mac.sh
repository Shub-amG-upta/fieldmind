#!/bin/zsh
# ST-1a2 (Amendment ST-1a2 + runner notes): the Apple Neural Engine at maximum stress on G's 24 GB Mac. No board.
# Registered arms (S's design), order fixed, >= 10 min idle with no load between arms:
#   C_a  3B cool   20 x 15, cap 60          H   3B hot  20 x 30, cap 60
#   P    3B hot    two processes at once, 20 x 15 each, prompt lists offset by 10 (P_1, P_2)
#   L    3B hot    20 x 75 = 1,500, cap 60  A   3B hot  20 x 15, cap 209 (= min(400, 1024 - 815); all prompts fit)
#   H1   1B hot    20 x 30, cap 60          C_b 3B cool 20 x 15, cap 60
# G's additions (runner note 7), only after all seven:
#   X3   hot, three processes at once: 3B offset 0, 3B offset 10, 1B offset 5; 20 x 15 each (X3_1, X3_2, X3_3)
#   X8   3B hot 20 x 15, GPU load from Llama 3.1 8B Q4_0 instead of Qwen-3B
#   XB   3B 20 x 15, bursty load: CPU + GPU on 30 s / off 30 s through the arm
#   XM   3B hot 20 x 15 while a process holds 8 GB of memory
# Heat: `yes` on every core + host llama.cpp Metal (-ngl 99) generating 512-token answers non-stop; 10 min warm-up before a hot
# arm, stopped at its end. Thermal: `pmset -g therm` from the runner every 12 calls (no root). Resumes: an arm whose file(s) hold
# the full row count is skipped; a partial file stops the driver (no silent rerun).
#   nohup caffeinate -dimsu zsh results/nd/run_st1a2_mac.sh > results/nd/st1a2_mac.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
V=~/fieldmind-build/venv-coreml313/bin/python
M3=~/fieldmind-build/anemll_models/llama32_3b_ctx1024_0.2.0
M1=~/fieldmind-build/anemll_models/llama32_1b_ctx1024_0.3.4
O=results/nd/st1a2_mac; P=$O/prompt_ids.json; LOG=$O/run.log; mkdir -p $O
LS=~/fieldmind-build/llama.cpp/build-host/bin/llama-server
GQ=~/fieldmind-build/gguf/Qwen2.5-3B-Instruct-Q4_0-pure-embq8.gguf
G8=~/fieldmind-build/gguf/Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
grep -q "ST-1a2 runner notes" reports/nd/m9_cause_prereg.md || { say "ST-1a2 runner notes not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $P | cut -d' ' -f1)" = ed19944413419acbc5c1f59f814187cde534a0b15c346e16964d9796d4cdbce1 ] || { say "prompt_ids.json changed; stop"; exit 1; }
run_arm() {   # model session reps cap out offset
  PYTHONPATH=. $V bench/nd_ane_llm.py run $1 $P --session $2 --reps $3 --cap $4 --out $5 --offset $6 >> $LOG 2>&1
}
bg=()                                   # every background load process (killed by loads_off)
gpu_server() {                          # $1 = gguf
  $LS -m $1 --host 127.0.0.1 --port 8099 -c 4096 -np 1 -ngl 99 --cache-ram 0 > $O/gpu_server.log 2>&1 & bg+=($!)
  for _ in $(seq 1 90); do curl -s -o /dev/null http://127.0.0.1:8099/health && return 0; sleep 2; done
  say "GPU server did not come up"; return 1
}
gpu_client() {                          # one generating loop, its pid appended to bg
  ( while true; do curl -s -o /dev/null -X POST http://127.0.0.1:8099/completion -H 'Content-Type: application/json' \
      -d '{"prompt":"Write a long, detailed technical essay about steam boilers, drum level control and combustion.","n_predict":512,"cache_prompt":false,"temperature":0}'; \
      echo x >> $O/gpu_calls.txt; done ) & bg+=($!)
}
cpu_load() { for i in $(seq 1 $(sysctl -n hw.ncpu)); do yes > /dev/null & bg+=($!); done; }
loads_on() {                            # $1 = mode: steady | bursty ; $2 = gguf ; $3 = memhog GB (0 = none)
  gpu_server $2
  if [[ $1 == steady ]]; then cpu_load; gpu_client
  else
    ( while true; do pids=(); for i in $(seq 1 $(sysctl -n hw.ncpu)); do yes > /dev/null & pids+=($!); done
        ( while true; do curl -s -o /dev/null -X POST http://127.0.0.1:8099/completion -H 'Content-Type: application/json' \
            -d '{"prompt":"Write about boilers.","n_predict":512,"cache_prompt":false,"temperature":0}'; done ) & pids+=($!)
        sleep 30; for p in $pids; do pkill -P $p 2>/dev/null; kill $p 2>/dev/null; done; sleep 30; done ) & bg+=($!)
  fi
  if [ ${3:-0} -gt 0 ]; then
    $V -c "import time; b=bytearray($3*1024**3); [b.__setitem__(i,1) for i in range(0,len(b),4096)]; time.sleep(10**7)" & bg+=($!)
  fi
  say "loads on ($1, GPU ${2:t}, memhog ${3:-0} GB): ${#bg} processes; warming 10 min"
  sleep 600
}
loads_off() {
  for p in $bg; do pkill -P $p 2>/dev/null; kill $p 2>/dev/null; done; wait $bg 2>/dev/null; bg=()
  pkill -f "llama-server -m .*gguf --host 127.0.0.1 --port 8099" 2>/dev/null; pkill -x yes 2>/dev/null
  say "loads off; GPU completions so far: $(wc -l < $O/gpu_calls.txt 2>/dev/null | tr -d ' ' || echo 0)"
}
trap 'loads_off; exit 1' INT TERM
rows() { [ -s $1 ] && wc -l < $1 | tr -d ' ' || echo 0; }
say "ST-1a2 driver start"
first=1
# arm | parts (session:model:offset, comma-separated) | reps | cap | load (none|steady|bursty) | gpu (q|8) | memhog GB
SPECS=(
  "C_a|C_a:3:0|15|60|none|q|0"
  "H|H:3:0|30|60|steady|q|0"
  "P|P_1:3:0,P_2:3:10|15|60|steady|q|0"
  "L|L:3:0|75|60|steady|q|0"
  "A|A:3:0|15|209|steady|q|0"
  "H1|H1:1:0|30|60|steady|q|0"
  "C_b|C_b:3:0|15|60|none|q|0"
  "X3|X3_1:3:0,X3_2:3:10,X3_3:1:5|15|60|steady|q|0"
  "X8|X8:3:0|15|60|steady|8|0"
  "XB|XB:3:0|15|60|bursty|q|0"
  "XM|XM:3:0|15|60|steady|q|8"
)
for spec in $SPECS; do
  IFS='|' read -r arm parts reps cap load gpu mem <<< "$spec"
  want=$((reps * 20)); parts_a=(${(s:,:)parts})
  full=1; any=0
  for pt in $parts_a; do s=${pt%%:*}; n=$(rows $O/$s.jsonl); [ $n -ge $want ] || full=0; [ $n -gt 0 ] && any=1; done
  [ $full -eq 1 ] && { say "arm $arm done before, skipped"; continue; }
  [ $any -eq 1 ] && { say "arm $arm has a partial file; stop (no silent rerun)"; exit 1; }
  [ $first -eq 0 ] && { say "idle 10 min (no load)"; sleep 600; }
  first=0
  [[ $gpu == 8 ]] && GG=$G8 || GG=$GQ
  [[ $load != none ]] && loads_on $load $GG $mem
  say "arm $arm start: parts $parts reps $reps cap $cap load $load"
  pids=()
  for pt in $parts_a; do
    s=${pt%%:*}; rest=${pt#*:}; mdl=${rest%%:*}; off=${rest#*:}; [[ $mdl == 3 ]] && M=$M3 || M=$M1
    run_arm $M $s $reps $cap $O/$s.jsonl $off & pids+=($!)
  done
  rc=0; for p in $pids; do wait $p || rc=1; done
  say "arm $arm end rc=$rc rows=$(for pt in $parts_a; do echo -n "$(rows $O/${pt%%:*}.jsonl) "; done)"
  [[ $load != none ]] && loads_off
  [ $rc -eq 0 ] || { say "arm $arm failed; stop (reported, not rerun)"; exit 1; }
done
say "ST-1a2 done"

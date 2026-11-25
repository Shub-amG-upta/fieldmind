#!/bin/zsh
# Amendment M9-G4 (reports/nd/m9_cause_prereg.md; design and run G, Gagan: "queue all of those"): five untried levers on the Apple Neural Engine.
# Arms (order fixed; >= 10 min idle without load between arms; ST-1a2 / M9-G2 models, prompts, loads and Mac-safety watchdog, swap limit 8 GB):
#   A_c  3B, Core ML compute units ALL (Core ML chooses ANE / GPU / CPU), cool, 20 x 15      A_h  the same, hot (CPU + GPU load), 20 x 30
#   MX   hot, 8 ANE users at once: MX_1 3B off 0, MX_2 3B off 10, MX_3 1B off 5, MX_4 1B off 15 (20 x 30 each) + 4 of M9-52's programs
#        looping on the ANE (matmul_n512, ffn_n512, layer_n512, layer_n64; bench/nd_ane_load.py, not scored)
#   PS   no CPU / GPU load; PS (3B, 20 x 30) is paused and resumed (SIGSTOP / SIGCONT; schedule seed 0: run 1-4 s, stop 0.2-2 s) while
#        PS_c (1B, 20 x 30) keeps the ANE busy
#   SL   hot, 3B on long (630-815) and short (130-142 tokens) prompts interleaved, 40 x 15 (mixed_ids.json)
#   C_b  3B, CPU_AND_NE, cool, 20 x 15
#   LP   3B, CPU_AND_NE, cool, Low Power Mode ON (Gagan switches it on in System Settings, "Always"); the driver waits up to 12 h for it,
#        else LP is "not run"
# Mac safety as M9-G2 (AC power, memory >= 10 %, swap growth <= 8 GB, disk >= 10 GB, no macOS thermal / performance warning). Deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_g4_mac.sh > results/nd/m9_g4_mac.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
V=~/fieldmind-build/venv-coreml313/bin/python
M3=~/fieldmind-build/anemll_models/llama32_3b_ctx1024_0.2.0
M1=~/fieldmind-build/anemll_models/llama32_1b_ctx1024_0.3.4
O=results/nd/m9_g4_mac; P=results/nd/st1a2_mac/prompt_ids.json; PM=$O/mixed_ids.json; LOG=$O/run.log; mkdir -p $O
LS=~/fieldmind-build/llama.cpp/build-host/bin/llama-server
GQ=~/fieldmind-build/gguf/Qwen2.5-3B-Instruct-Q4_0-pure-embq8.gguf
AP=results/nd/m9_ane_mac
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
on_ac() { pmset -g batt | grep -q "'AC Power'"; }
mem_free() { memory_pressure | awk -F': ' '/free percentage/{gsub("%","",$2); print int($2)}'; }
swap_mb() { sysctl -n vm.swapusage | awk '{for(i=1;i<=NF;i++) if($i=="used") {v=$(i+2); sub("M","",v); print int(v)}}'; }
disk_gb() { df -g ~ | awk 'NR==2{print $4}'; }
therm_warn() { pmset -g therm | grep -vqE "No (thermal|performance) warning level|No CPU power status|^$|Note: No"; }

grep -q '^## Amendment M9-G4' reports/nd/m9_cause_prereg.md || { say "M9-G4 not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $P | cut -d' ' -f1)" = ed19944413419acbc5c1f59f814187cde534a0b15c346e16964d9796d4cdbce1 ] || { say "prompt_ids.json changed; stop"; exit 1; }
on_ac || { say "SAFETY: not on AC power; plug the charger in. Not started."; exit 1; }
[ $(disk_gb) -ge 20 ] || { say "SAFETY: disk free $(disk_gb) GB < 20; not started"; exit 1; }
[ $(mem_free) -ge 25 ] || { say "SAFETY: memory free $(mem_free) % < 25; not started"; exit 1; }
SWAP0=$(swap_mb)
say "M9-G4 driver start: AC power, disk $(disk_gb) GB free, memory $(mem_free) % free, swap ${SWAP0} MB"

bg=(); arm_pids=()
gpu_server() { nice -n 10 $LS -m $1 --host 127.0.0.1 --port 8099 -c 4096 -np 1 -ngl 99 --cache-ram 0 > $O/gpu_server.log 2>&1 & bg+=($!)
  for _ in $(seq 1 90); do curl -s -o /dev/null http://127.0.0.1:8099/health && return 0; sleep 2; done; say "GPU server did not come up"; return 1; }
gpu_client() { ( while true; do curl -s -o /dev/null -X POST http://127.0.0.1:8099/completion -H 'Content-Type: application/json' \
      -d '{"prompt":"Write a long, detailed technical essay about steam boilers, drum level control and combustion.","n_predict":512,"cache_prompt":false,"temperature":0}'; \
      echo x >> $O/gpu_calls.txt; done ) & bg+=($!); }
cpu_load() { for i in $(seq 1 $(sysctl -n hw.ncpu)); do nice -n 10 yes > /dev/null & bg+=($!); done; }
loads_on() { gpu_server $GQ || return 1; cpu_load; gpu_client; say "loads on (nice 10): ${#bg} processes; warming 10 min"; sleep 600; }
loads_off() { for p in $bg; do pkill -P $p 2>/dev/null; kill $p 2>/dev/null; done; wait $bg 2>/dev/null; bg=()
  pkill -f "llama-server -m .*gguf --host 127.0.0.1 --port 8099" 2>/dev/null; pkill -x yes 2>/dev/null; say "loads off"; }
stop_all() { loads_off; for p in $arm_pids; do kill $p 2>/dev/null; done; pkill -f "bench/nd_ane_llm.py run .*--out $O/" 2>/dev/null; pkill -f "bench/nd_ane_load.py" 2>/dev/null; pkill -CONT -f "bench/nd_ane_llm.py run .*--out $O/" 2>/dev/null; }
watchdog() { while true; do sleep 30; why=""
    on_ac || why="on battery"; [ $(mem_free) -lt 10 ] && why="memory free $(mem_free) %"
    [ $(( $(swap_mb) - SWAP0 )) -gt 8192 ] && why="swap grew $(( $(swap_mb) - SWAP0 )) MB"; [ $(disk_gb) -lt 10 ] && why="disk free $(disk_gb) GB"
    therm_warn && why="macOS thermal / performance warning: $(pmset -g therm | tr '\n' ' ')"
    if [[ -n $why ]]; then echo "$(date '+%F %T') $why" > $O/SAFETY_STOP; say "SAFETY STOP: $why"; kill -USR1 $$; return; fi; done; }
trap 'say "safety stop received"; stop_all; exit 2' USR1
trap 'stop_all; exit 1' INT TERM
watchdog & WD=$!
rows() { [ -s $1 ] && wc -l < $1 | tr -d ' ' || echo 0; }

[ "$(shasum -a 256 $PM | cut -c1-16)" = 10e53bf2d54327f6 ] || { say "mixed_ids.json changed; stop"; exit 1; }
run_part() {   # model session reps prompts offset compute-units
  PYTHONPATH=. $V bench/nd_ane_llm.py run $1 $4 --session $2 --reps $3 --cap 60 --out $O/$2.jsonl --offset $5 --compute-units $6 >> $LOG 2>&1; }
ane_loads() { for prog in matmul_n512 ffn_n512 layer_n512 layer_n64; do PYTHONPATH=. $V bench/nd_ane_load.py $AP/$prog.mlpackage $O/aneload_$prog.txt >> $LOG 2>&1 & bg+=($!); done; say "4 ANE load programs on"; }
pauser() {   # SIGSTOP / SIGCONT the PS runner on a fixed schedule (seed 0) until it exits
  local sched=$O/pause_schedule.txt
  $V -c "import random; r=random.Random(0); print('\n'.join(f'{r.uniform(1,4):.2f} {r.uniform(0.2,2):.2f}' for _ in range(20000)))" > $sched
  local n=0; while read -r run stop; do sleep $run; pgrep -f -- "--session PS --" > /dev/null || break
    pkill -STOP -f -- "--session PS --"; sleep $stop; pkill -CONT -f -- "--session PS --"; (( n++ )); done < $sched
  say "pauser: $n pauses"; }
lowpower() { pmset -g | awk '/lowpowermode/{print $2}'; }
SPECS=( "A_c|A_c:3:0:P:ALL|15|none" "A_h|A_h:3:0:P:ALL|30|steady" "MX|MX_1:3:0:P:CPU_AND_NE,MX_2:3:10:P:CPU_AND_NE,MX_3:1:5:P:CPU_AND_NE,MX_4:1:15:P:CPU_AND_NE|30|mixed"
        "PS|PS:3:0:P:CPU_AND_NE,PS_c:1:0:P:CPU_AND_NE|30|pause" "SL|SL:3:0:PM:CPU_AND_NE|15|steady" "C_b|C_b:3:0:P:CPU_AND_NE|15|none" "LP|LP:3:0:P:CPU_AND_NE|15|lowpower" )
first=1
for spec in $SPECS; do
  IFS='|' read -r arm parts reps load <<< "$spec"; parts_a=(${(s:,:)parts})
  want=$((reps * 20)); [[ $arm == SL ]] && want=$((reps * 40))
  done_=1; for pt in $parts_a; do [ $(rows $O/${pt%%:*}.jsonl) -ge $want ] || done_=0; done
  [ $done_ -eq 1 ] && { say "arm $arm done before, skipped"; continue; }
  for pt in $parts_a; do f=$O/${pt%%:*}.jsonl; [ -s $f ] && { mv $f ${f:r}.partial.$(date +%H%M).jsonl; say "arm $arm: partial ${f:t} renamed .partial"; }; done
  if [[ $load == lowpower ]]; then
    say "arm LP: waiting up to 12 h for Low Power Mode (System Settings > Battery > Low Power Mode: Always); now $(lowpower)"
    w=0; while [[ $(lowpower) != 1 ]] && (( w < 720 )); do sleep 60; (( w++ )); done
    [[ $(lowpower) == 1 ]] || { say "arm LP: Low Power Mode never on; not run"; continue; }
    say "arm LP: Low Power Mode on after $w min"
  fi
  [ $first -eq 0 ] && { say "idle 10 min (no load)"; sleep 600; }; first=0
  [[ $load == steady || $load == mixed ]] && { loads_on || { say "arm $arm: load did not start; stop"; stop_all; kill $WD; exit 1; }; }
  [[ $load == mixed ]] && ane_loads
  say "arm $arm start: $parts reps $reps load $load; memory $(mem_free) % free, swap $(swap_mb) MB, lowpowermode $(lowpower)"
  arm_pids=()
  for pt in $parts_a; do IFS=':' read -r s mdl off pf cu <<< "$pt"; [[ $mdl == 3 ]] && M=$M3 || M=$M1; [[ $pf == PM ]] && PF=$PM || PF=$P
    run_part $M $s $reps $PF $off $cu & arm_pids+=($!); done
  [[ $load == pause ]] && { sleep 20; pauser & PZ=$!; }
  rc=0; for p in $arm_pids; do wait $p || rc=1; done; arm_pids=()
  [[ $load == pause ]] && { kill $PZ 2>/dev/null; pkill -CONT -f -- "--session PS --" 2>/dev/null; }
  say "arm $arm end rc=$rc rows=$(for pt in $parts_a; do echo -n "$(rows $O/${pt%%:*}.jsonl) "; done)"
  [[ $load == steady || $load == mixed ]] && loads_off
done
kill $WD 2>/dev/null
env -u PYTHONPATH .venv/bin/python -m bench.nd_g4 read $O > $O/reading.json 2>&1
say "M9-G4 done: $(.venv/bin/python -c "import json; r=json.load(open('$O/reading.json')); print(r.get('validity'), r.get('verdicts'), r.get('between'), r.get('reading'))" 2>&1)"

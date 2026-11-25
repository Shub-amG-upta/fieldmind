#!/bin/zsh
# Amendment M9-G2 (reports/nd/m9_cause_prereg.md; design and run G, Gagan's approval): the Apple Neural Engine harder than ST-1a2, on G's Mac.
# Arms (order fixed; >= 10 min idle with no load between arms; ST-1a2's models, prompt file and loads):
#   C_a  3B cool, 20 x 15, cap 60
#   X4   hot, four ANE processes at once: X4_1 3B offset 0, X4_2 3B offset 10, X4_3 1B offset 5, X4_4 1B offset 15; 20 x 30 each, cap 60
#   LL   3B hot, one process, 20 x 150 = 3,000 calls, cap 60
#   C_b  3B cool, 20 x 15, cap 60
# Hot = ST-1a2's steady load (`yes` on every core + a host llama.cpp Metal server generating 512-token answers non-stop), 10 min warm-up,
# but at nice 10 so the SM8750 queue's clients on this Mac keep their CPU (a recorded difference from ST-1a2).
# MAC SAFETY (Gagan: "make sure my mac will be safe"): refuses to start unless on AC power, >= 20 GB disk free and >= 25 % memory free;
# a watchdog (every 30 s, during the whole run) stops every load and arm process, writes SAFETY_STOP and ends the driver if the Mac goes on
# battery, memory free < 10 %, swap grows > 8 GB over its value at start (was 4 GB until 17:1x on 25 Nov), disk free < 10 GB, or macOS records any thermal / performance warning.
# Optional temperature: if results/nd/m9_g2_mac/powermetrics.txt is being written (Gagan runs sudo powermetrics himself), it is kept; else none.
# Deletes nothing; an arm whose files hold the full row count is skipped; a partial file is renamed .partial.<HHMM> and the arm is rerun.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_g2_mac.sh > results/nd/m9_g2_mac.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
V=~/fieldmind-build/venv-coreml313/bin/python
M3=~/fieldmind-build/anemll_models/llama32_3b_ctx1024_0.2.0
M1=~/fieldmind-build/anemll_models/llama32_1b_ctx1024_0.3.4
O=results/nd/m9_g2_mac; P=results/nd/st1a2_mac/prompt_ids.json; LOG=$O/run.log; mkdir -p $O
LS=~/fieldmind-build/llama.cpp/build-host/bin/llama-server
GQ=~/fieldmind-build/gguf/Qwen2.5-3B-Instruct-Q4_0-pure-embq8.gguf
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
on_ac() { pmset -g batt | grep -q "'AC Power'"; }
mem_free() { memory_pressure | awk -F': ' '/free percentage/{gsub("%","",$2); print int($2)}'; }
swap_mb() { sysctl -n vm.swapusage | awk '{for(i=1;i<=NF;i++) if($i=="used") {v=$(i+2); sub("M","",v); print int(v)}}'; }
disk_gb() { df -g ~ | awk 'NR==2{print $4}'; }
therm_warn() { pmset -g therm | grep -vqE "No (thermal|performance) warning level|No CPU power status|^$|Note: No"; }

grep -q '^## Amendment M9-G2' reports/nd/m9_cause_prereg.md || { say "M9-G2 not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $P | cut -d' ' -f1)" = ed19944413419acbc5c1f59f814187cde534a0b15c346e16964d9796d4cdbce1 ] || { say "prompt_ids.json changed; stop"; exit 1; }
on_ac || { say "SAFETY: not on AC power; plug the charger in. Not started."; exit 1; }
[ $(disk_gb) -ge 20 ] || { say "SAFETY: disk free $(disk_gb) GB < 20; not started"; exit 1; }
[ $(mem_free) -ge 25 ] || { say "SAFETY: memory free $(mem_free) % < 25; not started"; exit 1; }
SWAP0=$(swap_mb)
say "M9-G2 driver start: AC power, disk $(disk_gb) GB free, memory $(mem_free) % free, swap ${SWAP0} MB"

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
stop_all() { loads_off; for p in $arm_pids; do kill $p 2>/dev/null; done; pkill -f "bench/nd_ane_llm.py run .*--out $O/" 2>/dev/null; }
watchdog() { while true; do sleep 30; why=""
    on_ac || why="on battery"; [ $(mem_free) -lt 10 ] && why="memory free $(mem_free) %"
    [ $(( $(swap_mb) - SWAP0 )) -gt 8192 ] && why="swap grew $(( $(swap_mb) - SWAP0 )) MB"; [ $(disk_gb) -lt 10 ] && why="disk free $(disk_gb) GB"
    therm_warn && why="macOS thermal / performance warning: $(pmset -g therm | tr '\n' ' ')"
    if [[ -n $why ]]; then echo "$(date '+%F %T') $why" > $O/SAFETY_STOP; say "SAFETY STOP: $why"; kill -USR1 $$; return; fi; done; }
trap 'say "safety stop received"; stop_all; exit 2' USR1
trap 'stop_all; exit 1' INT TERM
watchdog & WD=$!
rows() { [ -s $1 ] && wc -l < $1 | tr -d ' ' || echo 0; }
run_part() { PYTHONPATH=. $V bench/nd_ane_llm.py run $1 $P --session $2 --reps $3 --cap 60 --out $O/$2.jsonl --offset $4 >> $LOG 2>&1; }
SPECS=( "C_a|C_a:3:0|15|none" "X4|X4_1:3:0,X4_2:3:10,X4_3:1:5,X4_4:1:15|30|steady" "LL|LL:3:0|150|steady" "C_b|C_b:3:0|15|none" )
first=1
for spec in $SPECS; do
  IFS='|' read -r arm parts reps load <<< "$spec"; want=$((reps * 20)); parts_a=(${(s:,:)parts})
  done_=1; for pt in $parts_a; do [ $(rows $O/${pt%%:*}.jsonl) -ge $want ] || done_=0; done
  [ $done_ -eq 1 ] && { say "arm $arm done before, skipped"; continue; }
  for pt in $parts_a; do f=$O/${pt%%:*}.jsonl; [ -s $f ] && { mv $f ${f:r}.partial.$(date +%H%M).jsonl; say "arm $arm: partial ${f:t} renamed .partial"; }; done
  [ $first -eq 0 ] && { say "idle 10 min (no load)"; sleep 600; }; first=0
  [[ $load != none ]] && { loads_on || { say "arm $arm: load did not start; stop"; stop_all; kill $WD; exit 1; }; }
  say "arm $arm start: $parts reps $reps load $load; memory $(mem_free) % free, swap $(swap_mb) MB"
  arm_pids=()
  for pt in $parts_a; do s=${pt%%:*}; rest=${pt#*:}; mdl=${rest%%:*}; off=${rest#*:}; [[ $mdl == 3 ]] && M=$M3 || M=$M1
    run_part $M $s $reps $off & arm_pids+=($!); done
  rc=0; for p in $arm_pids; do wait $p || rc=1; done; arm_pids=()
  say "arm $arm end rc=$rc rows=$(for pt in $parts_a; do echo -n "$(rows $O/${pt%%:*}.jsonl) "; done)"
  [[ $load != none ]] && loads_off
done
kill $WD 2>/dev/null
env -u PYTHONPATH .venv/bin/python -m bench.nd_g2 read $O > $O/reading.json 2>&1
say "M9-G2 done: $(.venv/bin/python -c "import json; r=json.load(open('$O/reading.json')); print(r.get('validity'), r.get('counted_calls'), r.get('upper_95_per_call'), r.get('reading'))" 2>&1)"

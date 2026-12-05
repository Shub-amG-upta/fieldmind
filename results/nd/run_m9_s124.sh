#!/bin/zsh
# Amendment M9-S124 (reports/nd/m9_cause_prereg.md): two llama.cpp NPU processes at once. Llama 3.2 3B, ST-1's 12 prompts
# (nd_stress_ids.json, token ids), 300 calls per client back to back, each arm a cool start:
#   D1 default, one server (8080) | D2 default, two servers (8080, 8084), two clients at once (2nd list rotated by 6)
#   F2 the thread fix (SM8650 NHVX=1, SM8750 NHVX=3), two servers, two clients
# M9-S118 note 1's hang guard per client (3 failed calls in a row -> restart THAT server, resume; <= 2 restarts; never after
# a watchdog stop). Deletes nothing except its own client files before rewriting them. Run from a FULL nd-paper checkout.
#   SM8650: nohup caffeinate -dimsu zsh results/nd/run_m9_s124.sh sm8650 > results/nd/m9_s124_sm8650.out 2>&1 < /dev/null &
#   SM8750: WATCHDOG_C=105.0 ANDROID_SERIAL=<serial> WAIT_FOR="<your drivers>" nohup caffeinate -dimsu zsh results/nd/run_m9_s124.sh sm8750 ...
set -u
WD_C=${WATCHDOG_C:-95.0}
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}
case $CHIP in
  sm8650) export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592}; SOC=SM8650; COOL_C=35.1; DEF=4; FIX="GGML_HEXAGON_NHVX=1"; FIXT=1
          WAIT_FOR=${WAIT_FOR:-"run_m9_s122.sh"};;
  sm8750) [[ -n ${ANDROID_SERIAL:-} ]] || { echo "set ANDROID_SERIAL to the SM8750's serial"; exit 1; }
          SOC=SM8750; COOL_C=36.0; DEF=6; FIX="GGML_HEXAGON_NHVX=3"; FIXT=3; WAIT_FOR=${WAIT_FOR:-"run_m9_s118.sh"};;
  *) echo "chip must be sm8650 or sm8750"; exit 1;;
esac
OUT=results/nd/m9_s124_$CHIP; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); IDS=reports/data/nd_stress_ids.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; REPS=25
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
templog() { while true; do c=$(temp); echo "$(date '+%F %T') $c" >> $OUT/$1.temps.txt
    if [[ $c != None ]] && awk "BEGIN{exit !($c >= $WD_C)}"; then say "WATCHDOG: cpu_max_c $c >= $WD_C C, stopping the servers"; touch $OUT/$1.watchdog; adb shell pkill llama-server < /dev/null; fi
    sleep 30; done; }
start_k() {   # k envs tag: start server k (1 = bench.board NPU lane on 8080, 2 = bench.nd_twoproc on 8084), check it
  local k=$1 envs=$2 tag=$3 url log ok=0
  if [[ $k == 1 ]]; then ND_LANE_ENV="$envs" "${PY[@]}" -m bench.board start npu $MODEL < /dev/null > $OUT/$tag.start$k.txt 2>&1; url=http://127.0.0.1:8080
  else ND_LANE_ENV="$envs" "${PY[@]}" -m bench.nd_twoproc start $MODEL < /dev/null > $OUT/$tag.start$k.txt 2>&1; url=http://127.0.0.1:8084; fi
  for i in {1..150}; do curl -s -m 2 $url/health | grep -q ok && { ok=1; break; }; sleep 2; done
  if [[ $k == 1 ]]; then "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$tag.lane$k.log 2>&1; else "${PY[@]}" -m bench.nd_twoproc log < /dev/null > $OUT/$tag.lane$k.log 2>&1; fi
  local hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$tag.lane$k.log | head -1) off=$(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/$tag.lane$k.log | head -1)
  local a=${${off#offloaded }%%/*} b=${${off#*/}%% *} want=$DEF; [[ -n $envs ]] && want=$FIXT
  say "$tag server $k: health $ok; $hw; $off"
  [[ $ok == 1 && $hw == "hwinfo: threads $want" && -n $a && $a == $b ]]; }
client() {    # arm k ids envs: one client with the hang guard; restarts only its own server
  local arm=$1 k=$2 ids=$3 envs=$4 port=$([[ $2 == 1 ]] && echo 8080 || echo 8084) done_n=0 restarts=0 rc
  while true; do
    "${PY[@]}" -m bench.nd_stress run $ids --url http://127.0.0.1:$port --session ${arm}_$k --reps $REPS --out $OUT/${arm}_$k.jsonl \
      --lane npu --skip $done_n --stop-after-fails 3 < /dev/null >> $OUT/${arm}_$k.client.txt 2>&1; rc=$?
    [ $rc -eq 3 ] || break
    [ -e $OUT/$arm.watchdog ] && { say "$arm client $k: failing after the watchdog stop; no restart"; break; }
    done_n=$(wc -l < $OUT/${arm}_$k.jsonl | tr -d ' '); restarts=$((restarts + 1))
    say "$arm client $k: server hung after $done_n planned calls (cpu_max_c=$(temp)); restart $restarts"
    [ $restarts -le 2 ] || { say "$arm client $k: hung a third time; stopped"; break; }
    adb shell "pkill -f -- '--port $port'" < /dev/null; sleep 3; start_k $k "$envs" ${arm}_r$restarts || { say "$arm client $k: restart failed"; break; }
  done; }
say "M9-S124 driver start ($CHIP, $SOC); watchdog $WD_C C; waiting for: $WAIT_FOR"
grep -q '^## Amendments M9-S124' reports/nd/m9_cause_prereg.md || { say "M9-S124 not in the pre-registration; stop"; exit 1; }
[[ $WD_C == 95.0 ]] || grep -q "^\*\*M9-S117 note 1" reports/nd/m9_cause_prereg.md || { say "watchdog $WD_C C needs M9-S117 note 1; stop"; exit 1; }
[ "$(shasum -a 256 $IDS | cut -c1-16)" = a3fc2c5309dcc5a5 ] || { say "$IDS differs from the registered one; stop"; exit 1; }
.venv/bin/python -c "import json,sys; d=json.load(open(sys.argv[1])); d['requests']=d['requests'][6:]+d['requests'][:6]; json.dump(d,open(sys.argv[2],'w'))" $IDS $OUT/ids_rot6.json
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc, not $SOC; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-perplexity genie-t2t-run app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 60; done
last=$(( $(date +%s) - 600 ))
for spec in "D1 1 def" "D2 2 def" "F2 2 fix"; do
  read -r ARM NS MODE <<< "$spec"; envs=""; [[ $MODE == fix ]] && envs=$FIX
  [ -s $OUT/$ARM.done ] && { say "$ARM done before, skipped"; continue; }
  cool $last
  rm -f $OUT/${ARM}_1.jsonl $OUT/${ARM}_2.jsonl $OUT/${ARM}_1.temps.jsonl $OUT/${ARM}_2.temps.jsonl $OUT/$ARM.watchdog
  start_k 1 "$envs" $ARM || { say "$ARM: server 1 not valid; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
  if [[ $NS == 2 ]]; then
    start_k 2 "$envs" $ARM || { say "$ARM: second NPU process refused (no reading for $ARM)"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; echo refused > $OUT/$ARM.done; last=$(date +%s); continue; }
  fi
  say "$ARM start ($NS server(s), env '$envs') cpu_max_c=$(temp)"
  templog $ARM & tl=$!
  client $ARM 1 $IDS "$envs" & c1=$!
  if [[ $NS == 2 ]]; then sleep 5; client $ARM 2 $OUT/ids_rot6.json "$envs" & c2=$!; wait $c1 $c2; else wait $c1; fi
  kill $tl 2>/dev/null; wait $tl 2>/dev/null
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; last=$(date +%s); echo done > $OUT/$ARM.done
  say "$ARM end: rows $(cat $OUT/${ARM}_*.jsonl 2>/dev/null | wc -l | tr -d ' '); cpu_max_c=$(temp); hottest $(sort -k3 -n $OUT/$ARM.temps.txt 2>/dev/null | tail -1 | awk '{print $3}') C"
done
"${PY[@]}" -m bench.nd_s124 score D1=$OUT/D1_1.jsonl D2=$OUT/D2_1.jsonl,$OUT/D2_2.jsonl F2=$OUT/F2_1.jsonl,$OUT/F2_2.jsonl > $OUT/score.json 2>&1
say "M9-S124 done ($CHIP): $(.venv/bin/python -c "import json; d=json.load(open('$OUT/score.json')); print({k: v.get('reading') for k, v in d.items() if k != 'files'})" 2>&1)"

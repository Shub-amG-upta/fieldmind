#!/bin/zsh
# Amendment M9-S129 (reports/nd/m9_cause_prereg.md): restart on garbage, SM8750 (G runs). Default 6 threads, Llama 3.2 3B,
# ST-1's 12 prompts, 300 planned calls per arm, each a cool start: N no action (hang guard only); R restart the server after
# any garbage or failed call (bench.nd_s125_129 run129). Reading: R's garbage share lower than N's (Fisher one-sided).
#   WATCHDOG_C=105.0 ANDROID_SERIAL=<serial> WAIT_FOR="<your drivers>" nohup caffeinate -dimsu zsh results/nd/run_m9_s129.sh sm8750 \
#     > results/nd/m9_s129_sm8750.out 2>&1 < /dev/null &
set -u
WD_C=${WATCHDOG_C:-95.0}
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}
[[ $CHIP == sm8750 && -n ${ANDROID_SERIAL:-} ]] || { echo "usage: ANDROID_SERIAL=<SM8750 serial> ... sm8750 (this test is registered for the SM8750)"; exit 1; }
SOC=SM8750; COOL_C=36.0; DEF=6; FIX=""; FIXT=6; WAIT_FOR=${WAIT_FOR:-"run_m9_s125.sh"}
OUT=results/nd/m9_s129_$CHIP; mkdir -p $OUT; LOG=$OUT/run.log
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
say "M9-S129 driver start ($CHIP); watchdog $WD_C C; waiting for: $WAIT_FOR"
grep -q '^## Amendments M9-S124' reports/nd/m9_cause_prereg.md && grep -q "M9-S129 — restart on garbage" reports/nd/m9_cause_prereg.md || { say "M9-S129 not in the pre-registration; stop"; exit 1; }
[[ $WD_C == 95.0 ]] || grep -q "^\*\*M9-S117 note 1" reports/nd/m9_cause_prereg.md || { say "watchdog $WD_C C needs M9-S117 note 1; stop"; exit 1; }
[ "$(shasum -a 256 $IDS | cut -c1-16)" = a3fc2c5309dcc5a5 ] || { say "$IDS differs from the registered one; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc, not $SOC; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-perplexity genie-t2t-run app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 60; done
last=$(( $(date +%s) - 600 ))
for ARM in N R; do
  [ -s $OUT/$ARM.done ] && { say "$ARM done before, skipped"; continue; }
  cool $last
  start_k 1 "" $ARM || { say "$ARM: server not valid; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
  rm -f $OUT/$ARM.jsonl $OUT/$ARM.temps.jsonl $OUT/$ARM.restarts.txt $OUT/$ARM.watchdog
  say "$ARM start cpu_max_c=$(temp)"; templog $ARM & tl=$!
  if [[ $ARM == N ]]; then client N 1 $IDS ""; mv $OUT/N_1.jsonl $OUT/N.jsonl 2>/dev/null
  else "${PY[@]}" -m bench.nd_s125_129 run129 $IDS --url http://127.0.0.1:8080 --session R --reps 25 --out $OUT/R.jsonl --model $MODEL < /dev/null >> $OUT/R.client.txt 2>&1; fi
  kill $tl 2>/dev/null; wait $tl 2>/dev/null
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; last=$(date +%s); echo done > $OUT/$ARM.done
  say "$ARM end: rows $(wc -l < $OUT/$ARM.jsonl | tr -d ' '); restarts $(cat $OUT/$ARM.restarts.txt 2>/dev/null | wc -l | tr -d ' '); hottest $(sort -k3 -n $OUT/$ARM.temps.txt 2>/dev/null | tail -1 | awk '{print $3}') C"
done
"${PY[@]}" -m bench.nd_s125_129 score129 N=$OUT/N.jsonl R=$OUT/R.jsonl > $OUT/score.json 2>&1
say "M9-S129 done: $(.venv/bin/python -c "import json; d=json.load(open('$OUT/score.json')); print(d.get('reading'), {k: (v['share'], v['mean_burst']) for k, v in d.items() if isinstance(v, dict)})" 2>&1)"

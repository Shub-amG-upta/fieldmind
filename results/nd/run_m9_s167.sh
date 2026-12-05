#!/bin/zsh
# Amendment M9-S167 (reports/nd/m9_cause_prereg.md, weakness #6): a POWERED randomised heat run on the SM8650. M9-S150's design
# (copy of run_m9_s150.sh) with 80 blocks of 12 calls (40 C + 40 H, order from bench.nd_s167 plan, seed 167) instead of 30.
# Default 4 threads, Llama 3.2 3B, ST-1's 12 prompts; ONE server for the whole run; C = wait until cpu <= 45 C before the block,
# H = start at once. Block start temperatures in blocks.tsv. Hang guard per block. Deletes nothing on the board; no trap.
#   WAIT_FOR=<pattern> nohup caffeinate -dimsu zsh results/nd/run_m9_s167.sh sm8650 > results/nd/m9_s167_sm8650.out 2>&1 < /dev/null &
set -u
WD_C=${WATCHDOG_C:-95.0}
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}
[[ $CHIP == sm8650 ]] || { echo "usage: run_m9_s167.sh sm8650 (this test is registered for the SM8650)"; exit 1; }
export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592}; SOC=SM8650; COOL_C=35.1; DEF=4; FIX=""; FIXT=4; WAIT_FOR=${WAIT_FOR:-"none-xyz"}
OUT=results/nd/m9_s167_$CHIP; mkdir -p $OUT; LOG=$OUT/run.log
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
C_HOLD=45.0   # DESIGN (M9-S130, kept): a C block starts only at cpu_max_c <= 45 C
say "M9-S167 driver start ($CHIP); watchdog $WD_C C; waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S167' reports/nd/m9_cause_prereg.md || { say "M9-S167 not in the pre-registration; stop"; exit 1; }
[[ $WD_C == 95.0 ]] || grep -q "^\*\*M9-S117 note 1" reports/nd/m9_cause_prereg.md || { say "watchdog $WD_C C needs M9-S117 note 1; stop"; exit 1; }
[ "$(shasum -a 256 $IDS | cut -c1-16)" = a3fc2c5309dcc5a5 ] || { say "$IDS differs from the registered one; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc, not $SOC; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-perplexity genie-t2t-run app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 60; done
PLAN=($("${PY[@]}" -m bench.nd_s167 plan)); [[ ${#PLAN} == 80 ]] || { say "plan not 80 blocks; stop"; exit 1; }
say "plan: $PLAN"
last=$(( $(date +%s) - 600 )); cool $last
start_k 1 "" S167 || { say "server not valid; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
rm -f $OUT/S167.jsonl $OUT/S167.temps.jsonl $OUT/blocks.tsv $OUT/S167.watchdog
templog S167 & tl=$!
for b in {1..80}; do
  kind=$PLAN[$b]
  [ -e $OUT/S167.watchdog ] && { say "watchdog tripped: stop at block $b"; break; }
  if [[ $kind == C ]]; then while true; do c=$(temp); [[ $c != None ]] && awk "BEGIN{exit !($c <= $C_HOLD)}" && break; sleep 15; done; fi
  t0=$(temp); echo "$((b - 1)) $kind $t0 $(date '+%F_%T')" >> $OUT/blocks.tsv
  before=$(cat $OUT/S167.jsonl 2>/dev/null | wc -l | tr -d ' '); skip=0; restarts=0
  while true; do
    "${PY[@]}" -m bench.nd_stress run $IDS --url http://127.0.0.1:8080 --session S167 --reps 1 --out $OUT/S167.jsonl --lane npu \
      --skip $skip --stop-after-fails 3 < /dev/null >> $OUT/S167.client.txt 2>&1; rc=$?
    [ $rc -eq 3 ] || break
    skip=$(( $(wc -l < $OUT/S167.jsonl | tr -d ' ') - before )); restarts=$((restarts + 1)); say "block $b: server hung; restart $restarts"
    [ $restarts -le 2 ] || break
    "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; start_k 1 "" S167_r${b}_${restarts} || break
  done
  say "block $b ($kind) start ${t0} C; rows $(wc -l < $OUT/S167.jsonl | tr -d ' ')"
done
kill $tl 2>/dev/null; wait $tl 2>/dev/null
"${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1
"${PY[@]}" -m bench.nd_s167 score $OUT/S167.jsonl $OUT/blocks.tsv > $OUT/score.json 2>&1
say "M9-S167 done: $(.venv/bin/python -c "import json; d=json.load(open('$OUT/score.json')); print(d['reading'], 'H', d['H'], 'C', d['C'], 'p', d['p_one_sided'], 'complete', d['complete'])" 2>&1)"

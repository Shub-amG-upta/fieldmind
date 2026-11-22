#!/bin/zsh
# Amendment M9-S127 (reports/nd/m9_cause_prereg.md): does the thread fix hold under stress for two more models? SM8750 (G's copy: runner note 1).
# Models Qwen3-1.7B and Llama-3.2-1B (on the board, sha256 in bench.board.CANDIDATES). Prompts: M9-S116's 16 boiler-agent
# sources, tokenized by each model's own server (bench.nd_length_sweep prepare) and cut at 1,400 / 2,500 tokens
# (bench.nd_stress prepare): 32 prompts. Per model: D (default 6 threads) then T (GGML_HEXAGON_NHVX=3, the v79 fix), each 10 reps
# (320 calls) back to back from a cool start; M9-S118 note 1's hang guard. Deletes nothing except its own files on a rerun.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s127_sm8750.sh > results/nd/m9_s127_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40; SOC=SM8750; COOL_C=36.0; DEF=6; FIXT=3; WD_C=105.0
WAIT_FOR=${WAIT_FOR:-"none-xyz"}
OUT=results/nd/m9_s127_sm8750; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); SRC=reports/data/nd_s116_sources.json; REPS=10; URL=http://127.0.0.1:8080
SRC_SHA=b95796cfbc1e6d6ce852bb8f11209bd1644bd4025f5c91d9e9d2cba88c961bb0
MODELS=(Qwen3-1.7B-Q4_0-pure-embq8.gguf Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
templog() { while true; do c=$(temp); echo "$(date '+%F %T') $c" >> $OUT/$1.temps.txt
    if [[ $c != None ]] && awk "BEGIN{exit !($c >= $WD_C)}"; then say "WATCHDOG: cpu_max_c $c >= $WD_C C, stopping the lane"; touch $OUT/$1.watchdog; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; fi
    sleep 30; done; }
start_lane() {   # model envs tag: start, check health, default/fix threads and full offload
  local model=$1 envs=$2 tag=$3 ok=0 want=$DEF; [[ -n $envs ]] && want=$FIXT
  ND_LANE_ENV="$envs" "${PY[@]}" -m bench.board start npu $model < /dev/null > $OUT/$tag.start.txt 2>&1 || return 1
  for i in {1..150}; do curl -s -m 2 $URL/health | grep -q ok && { ok=1; break; }; sleep 2; done
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$tag.lane.log 2>&1
  local hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$tag.lane.log | head -1) off=$(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/$tag.lane.log | head -1)
  local a=${${off#offloaded }%%/*} b=${${off#*/}%% *}
  say "$tag lane: health $ok; $hw; $off"
  [[ $ok == 1 && $hw == "hwinfo: threads $want" && -n $a && $a == $b ]]; }
say "M9-S127 driver start ($SOC); waiting for: $WAIT_FOR"
grep -q '^## Amendments M9-S124' reports/nd/m9_cause_prereg.md && grep -q 'M9-S127 — does the fix hold under stress' reports/nd/m9_cause_prereg.md && grep -q '^\*\*M9-S127 runner note 1' reports/nd/m9_cause_prereg.md || { say "M9-S127 not in the pre-registration; stop"; exit 1; }
[[ "$(shasum -a 256 $SRC | cut -c1-64)" == $SRC_SHA ]] || { say "$SRC differs from the registered one; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc, not $SOC; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-perplexity genie-t2t-run app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 60; done
last=$(( $(date +%s) - 600 )); specs=()
for model in $MODELS; do
  m=${model%%-Q4_0*}
  for arm in D T; do
    tag=${m}_$arm; envs=""; [[ $arm == T ]] && envs="GGML_HEXAGON_NHVX=3"
    specs+=("$m:$OUT/${m}_D.jsonl:$OUT/${m}_T.jsonl")
    [ -s $OUT/$tag.done ] && { say "$tag done before, skipped"; continue; }
    cool $last
    start_lane $model "$envs" $tag || { say "$tag: lane not valid; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
    if [ ! -s $OUT/${m}_prompts.json ]; then
      "${PY[@]}" -m bench.nd_length_sweep prepare $SRC --url $URL --out $OUT/${m}_ids.json < /dev/null >> $LOG 2>&1 || { say "$m: prepare failed; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
      "${PY[@]}" -m bench.nd_stress prepare $OUT/${m}_ids.json --out $OUT/${m}_prompts.json < /dev/null >> $LOG 2>&1 || { say "$m: cut failed; stop"; exit 1; }
    fi
    rm -f $OUT/$tag.jsonl $OUT/$tag.temps.jsonl $OUT/$tag.watchdog
    say "$tag start ($m, env '$envs', $REPS reps) cpu_max_c=$(temp)"
    templog $tag & tl=$!
    done_n=0; restarts=0
    while true; do
      "${PY[@]}" -m bench.nd_stress run $OUT/${m}_prompts.json --url $URL --session $tag --reps $REPS --out $OUT/$tag.jsonl --lane npu \
        --skip $done_n --stop-after-fails 3 < /dev/null >> $OUT/$tag.client.txt 2>&1; rc=$?
      [ $rc -eq 3 ] || break
      [ -e $OUT/$tag.watchdog ] && { say "$tag: failing after the watchdog stop; no restart"; break; }
      done_n=$(wc -l < $OUT/$tag.jsonl | tr -d ' '); restarts=$((restarts + 1))
      say "$tag: lane hung after $done_n planned calls (cpu_max_c=$(temp)); restart $restarts"
      [ $restarts -le 2 ] || { say "$tag: hung a third time; stopped"; break; }
      "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; start_lane $model "$envs" ${tag}_r$restarts || break
    done
    kill $tl 2>/dev/null; wait $tl 2>/dev/null
    "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; last=$(date +%s); echo done > $OUT/$tag.done
    say "$tag end: rows $(wc -l < $OUT/$tag.jsonl | tr -d ' '); cpu_max_c=$(temp); hottest $(sort -k3 -n $OUT/$tag.temps.txt 2>/dev/null | tail -1 | awk '{print $3}') C"
  done
done
"${PY[@]}" -m bench.nd_s127 read ${(u)specs} > $OUT/result.json 2>&1
say "M9-S127 done: $(.venv/bin/python -c "import json; d=json.load(open('$OUT/result.json')); print({k: v['reading'] for k, v in d.items()})" 2>&1)"
